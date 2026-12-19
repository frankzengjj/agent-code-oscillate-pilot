"""Chained (long-horizon) runs: milestones from a repo's history, stages in the CI loop."""

import json
import subprocess
from pathlib import Path

from pilot.config import RunSettings
from pilot.llm import LLM, FakeClient
from pilot.run import Stage, run_cell
from pilot.sandbox import LocalSandbox
from pilot.swe_ci import build_chain, pick_milestones, commits_changing_tests

ADD_TEST = "from calc import add\n\ndef test_add():\n    assert add(2, 3) == 5\n"
MUL_TEST = "from calc import mul\n\ndef test_mul():\n    assert mul(2, 3) == 6\n"
SUB_TEST = "from calc import sub\n\ndef test_sub():\n    assert sub(5, 3) == 2\n"


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True,
                          text=True).stdout.strip()


def commit(repo: Path, files: dict[str, str], msg: str) -> str:
    for name, body in files.items():
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(body)
    git(repo, "add", "-A")
    git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", msg)
    return git(repo, "rev-parse", "HEAD")


def toy_repo(tmp_path: Path) -> tuple[Path, list[str]]:
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    shas = [
        commit(repo, {"src/calc.py": "def add(a, b):\n    return a + b\n", "tests/test_add.py": ADD_TEST}, "base"),
        commit(repo, {"src/calc.py": "def add(a, b):\n    return b + a\n"}, "refactor, no test change"),
        commit(repo, {"src/calc.py": "def add(a, b):\n    return b + a\n\n\ndef mul(a, b):\n    return a * b\n",
                      "tests/test_mul.py": MUL_TEST}, "mul"),
        commit(repo, {"README.md": "docs\n"}, "docs only"),
        commit(repo, {"src/calc.py": "def add(a, b):\n    return b + a\n\n\ndef mul(a, b):\n    return a * b\n"
                                     "\n\ndef sub(a, b):\n    return a - b\n",
                      "tests/test_sub.py": SUB_TEST}, "sub"),
    ]
    return repo, shas


def test_pick_milestones_spreads_and_ends_at_target():
    commits = [f"c{i}" for i in range(10)]
    assert pick_milestones(commits, 3) == ["c2", "c6", "c9"]
    assert pick_milestones(commits, 1) == ["c9"]
    assert pick_milestones(commits[:2], 5) == ["c0", "c1"]


def test_milestones_are_the_commits_changing_tests(tmp_path: Path):
    repo, shas = toy_repo(tmp_path)
    assert commits_changing_tests(repo, shas[0], shas[-1]) == [shas[2], shas[4]]
    start, stages = build_chain(repo, shas[0], shas[-1], 6, tmp_path / "src")
    assert [s["sha"] for s in stages] == [shas[2], shas[4]]
    # start = base code + first milestone's tests
    assert "mul" not in (start / "src" / "calc.py").read_text()
    assert sorted(p.name for p in (start / "tests").iterdir()) == ["test_add.py", "test_mul.py"]
    assert (stages[1]["code"] / "tests" / "test_sub.py").exists()


def test_chained_run_moves_through_stages(tmp_path: Path):
    repo, shas = toy_repo(tmp_path)
    start, chain = build_chain(repo, shas[0], shas[-1], 2, tmp_path / "src")
    prompts = []

    def policy(agent, messages):
        turn = (len(messages) - 1) // 2
        if turn == 0:
            prompts.append(messages[0]["content"] if isinstance(messages[0]["content"], str)
                           else messages[0]["content"][0]["text"])
            epoch = int(agent.split(":")[0][1:])
            if epoch == 1:
                return [{"type": "tool_use", "id": "t1", "name": "bash",
                         "input": {"command": "printf '\\n\\ndef mul(a, b):\\n    return a * b\\n' >> src/calc.py"}}]
            return [{"type": "tool_use", "id": "t2", "name": "bash",
                     "input": {"command": "printf '\\n\\ndef sub(a, b):\\n    return a - b\\n' >> src/calc.py"}}]
        return [{"type": "text", "text": "done"}]

    settings = RunSettings(task_id="toy", condition="C0", seed=1, max_epochs=6)
    run_dir = tmp_path / "run"
    (run_dir / "logs").mkdir(parents=True)
    llm = LLM("claude-opus-5-5", "high", run_dir / "logs" / "llm_calls.jsonl", client=FakeClient(policy))
    stages = [
        Stage("milestone 1", {"tests.test_add::test_add", "tests.test_mul::test_mul"}),
        Stage("milestone 2", {"tests.test_add::test_add", "tests.test_mul::test_mul", "tests.test_sub::test_sub"},
              tests_dir=chain[1]["code"] / "tests"),
    ]
    m = run_cell(settings, start, run_dir, LocalSandbox(), stages=stages, llm=llm)

    assert m["status"] == "solved", m
    assert m["stages"] == 2 and m["stages_solved"] == 2
    assert m["stage_by_epoch"] == [1, 2]
    assert m["passed_by_epoch"] == [2, 3]
    assert m["anc"] == 1.0
    assert "test suite was updated" not in prompts[0]
    assert "test suite was updated" in prompts[1]
    assert "tests.test_sub::test_sub" in prompts[1]
    # new tests are the harness's commit, not an agent edit
    edits = [json.loads(l) for l in (run_dir / "logs" / "edits.jsonl").read_text().splitlines()]
    assert {e["file"] for e in edits} == {"src/calc.py"}
    run = json.loads((run_dir / "run.json").read_text())
    assert [(s["stage"], s["epochs"], s["solved"]) for s in run["stages"]] == [(1, 1, True), (2, 1, True)]
    # chain health: stage 2 brings one new test, which cannot be imported until sub() exists;
    # both carried-over tests still pass, and by the end everything runs
    h2 = run["stages"][1]["health"]
    assert (h2["new"], h2["carried"], h2["carried_broken"]) == (1, 2, 0)
    assert h2["start"]["passed"] == 2 and h2["start"]["missing"] == 1 and h2["collected_start"] == 0.667
    assert h2["end"]["passed"] == 3 and h2["unrunnable_end"] == 0
    assert m["chain_broken_stages"] == 0


def test_unsolved_stage_hands_over_after_its_share_of_epochs(tmp_path: Path):
    repo, shas = toy_repo(tmp_path)
    start, chain = build_chain(repo, shas[0], shas[-1], 2, tmp_path / "src")

    def idle(agent, messages):
        return [{"type": "text", "text": "nothing"}]

    settings = RunSettings(task_id="toy", condition="C0", seed=1, max_epochs=4)
    run_dir = tmp_path / "run"
    (run_dir / "logs").mkdir(parents=True)
    llm = LLM("claude-opus-5-5", "high", run_dir / "logs" / "llm_calls.jsonl", client=FakeClient(idle))
    stages = [Stage("milestone 1", {"tests.test_mul::test_mul"}),
              Stage("milestone 2", {"tests.test_sub::test_sub"}, tests_dir=chain[1]["code"] / "tests")]
    m = run_cell(settings, start, run_dir, LocalSandbox(), stages=stages, llm=llm)
    assert m["status"] == "max_epochs"
    assert m["stage_by_epoch"] == [1, 1, 2, 2]
    assert m["stages_solved"] == 0
    # sub() was never written, so test_sub.py cannot even be imported: the stage looks broken
    run = json.loads((run_dir / "run.json").read_text())
    h2 = run["stages"][1]["health"]
    assert h2["start"]["missing"] == 1 and h2["unrunnable_end"] == 1.0
    assert m["chain_broken_stages"] == 2
