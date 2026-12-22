"""Isolated copies, first-pass logging, the stop rule (+stop) and trees that pick their size (+pick)."""

import json
import subprocess
from pathlib import Path

import pytest

from pilot.config import parse_condition
from pilot.metrics import read_jsonl

from test_conditions import run, text, tool

SOLVE = "sed -i 's/return 0/return a + b/' src/calc.py; printf '\\n\\ndef mul(a, b):\\n    return a * b\\n' >> src/calc.py"


def spawn(*titles):
    return tool("spawn_agents", subtasks=[{"title": t, "instructions": t} for t in titles])


def rounds(run_dir: Path) -> list[dict]:
    return read_jsonl(run_dir / "logs" / "epochs.jsonl")


def outputs(run_dir: Path, agent: str) -> str:
    t = json.loads((run_dir / "trajectories" / f"{agent.replace(':', '_')}.json").read_text())
    return "\n".join(b["content"] for m in t["messages"] if m["role"] == "user" and isinstance(m["content"], list)
                     for b in m["content"] if b["type"] == "tool_result")


def test_flags():
    assert parse_condition("C3+stop")[1] == {"stop"}
    with pytest.raises(ValueError):
        parse_condition("C0+pick")


def test_agents_cannot_see_each_others_commits(tmp_path: Path):
    import threading
    wrote = threading.Event()

    def policy(agent, messages):
        turn = (len(messages) - 1) // 2
        if agent == "e1:r":
            return [spawn("a", "b")] if turn == 0 else [text("done")]
        if agent == "e1:r.1":
            if turn == 0:
                return [tool("bash", command="echo 'SECRET_LINE = 1' >> src/calc.py")]
            wrote.set()
            return [text("done")]
        if turn == 0:
            wrote.wait(10)
            return [tool("bash", command="git log --all --format=%an; git branch -a; git remote; git worktree list; "
                                         "git fsck --lost-found; cat .git/FETCH_HEAD; grep -c SECRET src/calc.py")]
        return [text("done")]

    m, run_dir = run(tmp_path, "C2", policy, spawn_mode="natural")
    seen = outputs(run_dir, "e1:r.2")
    assert "base" in seen and "r.1" not in seen and "e1_r.1" not in seen and "dangling" not in seen
    # but the harness's store has every agent's work, under the same refs as before, and the merge
    store = run_dir / "store.git"
    refs = subprocess.run(["git", "-C", str(store), "for-each-ref", "--format=%(refname)"], capture_output=True,
                          text=True).stdout
    assert "refs/heads/agents/e1_r.1" in refs and "refs/heads/main" in refs
    [edit] = read_jsonl(run_dir / "logs" / "edits.jsonl")
    assert f"refs/edits/{edit['commit']}" in refs
    assert "SECRET_LINE" in (run_dir / "wt" / "main" / "src" / "calc.py").read_text()
    # and the parent's copy keeps no branch of the child
    out = subprocess.run(["git", "-C", str(run_dir / "wt" / "main"), "branch", "-a"], capture_output=True, text=True)
    assert out.stdout.split() == ["*", "main"]


def late_worker(calls):
    """A leaf solves the task at once; its sibling and the root would keep going."""
    def policy(agent, messages):
        turn = (len(messages) - 1) // 2
        calls.append(agent)
        if agent == "e1:r":
            return [spawn("a", "b")] if turn == 0 else [tool("bash", command="echo more")] if turn < 4 else [text("done")]
        if agent in ("e1:r.1", "e1:r.2"):
            return [spawn("x")] if turn == 0 else [text("done")]
        if agent == "e1:r.1.1":
            return [tool("bash", command=SOLVE)] if turn == 0 else [text("done")]
        return [tool("bash", command="echo '# note' >> src/calc.py; sleep 0.3")] if turn < 12 else [text("done")]
    return policy


def test_first_pass_is_logged_but_not_acted_on_without_the_stop_rule(tmp_path: Path):
    calls = []
    m, run_dir = run(tmp_path, "C3", late_worker(calls))
    [ep] = rounds(run_dir)
    assert m["status"] == "solved" and not ep["stopped"]
    fp = ep["first_pass"]
    assert fp["agent"] == "e1:r.1.1"
    assert ep["usd_after_pass"] == pytest.approx(ep["cost_usd"] - fp["usd"], abs=1e-3)
    assert calls.count("e1:r.2.1") == 13 and calls.count("e1:r") == 5
    assert m["rounds_with_first_pass"] == 1 and 0 < m["share_after_pass"] < 1


def test_stop_rule_ends_the_tree_and_keeps_the_passing_copy(tmp_path: Path):
    calls = []
    m, run_dir = run(tmp_path, "C3+stop", late_worker(calls))
    [ep] = rounds(run_dir)
    assert m["status"] == "solved" and ep["stopped"]
    assert calls.count("e1:r.2.1") < 13 and calls.count("e1:r") == 1
    code = (run_dir / "wt" / "main" / "src" / "calc.py").read_text()
    assert "return a + b" in code and "# note" not in code
    ends = {e["agent"]: e["end_reason"] for e in read_jsonl(run_dir / "logs" / "events.jsonl") if e["type"] == "agent_end"}
    assert set(ends.values()) == {"stopped"}
    assert ep["merges"] == 0


def test_stop_rule_ignores_a_copy_that_breaks_a_passing_test(tmp_path: Path):
    """The required tests pass, but one that passed at the start of the round no longer does."""
    from pilot.config import RunSettings
    from pilot.llm import LLM, FakeClient
    from pilot.run import run_cell
    from pilot.sandbox import LocalSandbox
    start = tmp_path / "start"
    (start / "src").mkdir(parents=True)
    (start / "tests").mkdir()
    (start / "src" / "calc.py").write_text("def add(a, b):\n    return 0\n\n\nOLD = 1\n")
    (start / "tests" / "test_calc.py").write_text(
        "import calc\n\ndef test_add():\n    assert calc.add(2, 3) == 5\n\ndef test_old():\n    assert calc.OLD == 1\n")

    def policy(agent, messages):
        turn = (len(messages) - 1) // 2
        if turn == 0:
            return [tool("write_file", path="src/calc.py", content="def add(a, b):\n    return a + b\n\n\nOLD = 2\n")]
        if turn == 1:
            return [tool("edit_file", path="src/calc.py", old_str="OLD = 2", new_str="OLD = 1")]
        return [tool("bash", command="true")]

    run_dir = tmp_path / "run"
    (run_dir / "logs").mkdir(parents=True)
    llm = LLM("claude-opus-5-5", "high", run_dir / "logs" / "llm_calls.jsonl", client=FakeClient(policy))
    run_cell(RunSettings(task_id="toy", condition="C0+stop", seed=1, max_epochs=1), start, run_dir, LocalSandbox(),
             {"tests.test_calc::test_add"}, llm=llm)
    assert [(c["failing"], c["broken"]) for c in read_jsonl(run_dir / "logs" / "events.jsonl")
            if c["type"] == "check"] == [(0, 1), (0, 0)]
    assert rounds(run_dir)[0]["turns"] == 2


@pytest.mark.parametrize("n", [1, 3])
def test_tree_picks_its_size(tmp_path: Path, n):
    tools_seen = {}

    def policy(agent, messages):
        if agent == "e1:r" and len(messages) == 1:
            return [text("I would rather not")]          # must delegate: nudged
        if agent == "e1:r" and len(messages) == 3:
            tools_seen["nudge"] = messages[-1]["content"]
            return [spawn(*"abcdef"[:n])]
        return [text("done")]                            # sub-agents may finish without delegating

    m, _ = run(tmp_path, "C3+pick", policy)
    assert m["agents_total"] == 1 + n
    assert "1 or more" in tools_seen["nudge"]


def test_picked_trees_never_exceed_seven_agents(tmp_path: Path):
    def greedy(agent, messages):
        turn = (len(messages) - 1) // 2
        if turn == 0:
            return [spawn("a", "b", "c") if agent.count(".") == 0 else spawn(*"abcdef")]
        return [text("done")]

    m, _ = run(tmp_path, "C3+pick", greedy)
    assert m["agents_total"] == 7 and m["max_depth_reached"] == 2


def test_ignored_leftovers_do_not_change_the_tests(tmp_path: Path, monkeypatch):
    """An ignored file in the main copy that adds passing tests (like yarl's compiled extension)
    must not count as tests that every later commit breaks."""
    import test_conditions
    monkeypatch.setattr(test_conditions, "TESTS", (
        "from pathlib import Path\nimport pytest\n\n"
        "IMPLS = ['py'] + (['c'] if Path('built.so').exists() else [])\n\n"
        "@pytest.mark.parametrize('impl', IMPLS)\ndef test_impl(impl):\n    pass\n\n"
        "def test_add():\n    import calc\n    assert calc.add(2, 3) == 5\n\n"
        "def test_mul():\n    import calc\n    assert calc.mul(2, 3) == 6\n"))

    def policy(agent, messages):
        turn = (len(messages) - 1) // 2
        if agent == "e1:r" and turn == 0:
            return [tool("bash", command="echo built.so >> .gitignore; touch built.so")]
        if agent == "e2:r" and turn == 0:
            return [tool("bash", command=SOLVE)]
        return [text("done")]

    m, run_dir = run(tmp_path, "C0", policy, max_epochs=2)
    assert (run_dir / "wt" / "main" / "built.so").exists()
    assert m["status"] == "solved" and rounds(run_dir)[1]["first_pass"]["agent"] == "e2:r"


def test_files_made_by_the_harness_test_run_are_ignored_in_every_copy(tmp_path: Path):
    from pilot.workspace import Workspace
    start = tmp_path / "start"
    start.mkdir()
    (start / "a.py").write_text("x = 1\n")
    (tmp_path / "run").mkdir()
    ws = Workspace.create(tmp_path / "run", start)
    assert ws.ignore_generated(["parser.out", "__pycache__/a.pyc"]) == ["parser.out"]
    child = ws.fork(ws.main, "e1:r.1", 1)
    (child / "parser.out").write_text("generated")
    assert ws.capture(child, "e1:r.1", 1, "bash") == ([], [])
