"""End-to-end run of the harness with a scripted fake model and no Docker."""

import json
from pathlib import Path

from pilot.config import RunSettings
from pilot.llm import LLM, FakeClient
from pilot.run import run_cell
from pilot.sandbox import LocalSandbox

CALC = "def add(a, b):\n    return 0\n\n\nCONSTANT_LIMIT = 10\n"
TESTS = (
    "from calc import add, mul\n\n"
    "def test_add():\n    assert add(2, 3) == 5\n\n"
    "def test_mul():\n    assert mul(2, 3) == 6\n"
)
MUL_LONG = "\n\ndef mul(a, b):\n    result_value = a * b\n    return result_value\n"


def tool(name, **inp):
    return {"type": "tool_use", "id": f"tu_{name}_{abs(hash(str(inp))) % 10**8}", "name": name, "input": inp}


def text(t):
    return {"type": "text", "text": t}


def policy(agent, messages):
    turn = (len(messages) - 1) // 2
    epoch_root = agent.endswith(":r")
    if epoch_root and turn == 0:
        return [tool("spawn_agents", subtasks=[
            {"title": "fix add", "instructions": "Make add() correct."},
            {"title": "add mul", "instructions": "Add mul() to src/calc.py."}])]
    if epoch_root and turn == 1:
        # Rewrite the sub-agent's mul: deletes a line another agent added.
        return [tool("bash", command="python - <<'PY'\nimport re,pathlib\np=pathlib.Path('src/calc.py')\n"
                     "s=p.read_text().replace('    result_value = a * b\\n    return result_value\\n','    return a * b\\n')\n"
                     "p.write_text(s)\nPY")]
    if epoch_root:
        return [text("done")]
    if agent.endswith(":r.1") and turn == 0:
        return [tool("spawn_agents", subtasks=[{"title": "implement add", "instructions": "Fix add."}])]
    if agent.endswith(":r.1.1") and turn == 0:
        return [tool("edit_file", path="src/calc.py", old_str="return 0", new_str="return a + b")]
    if agent.endswith(":r.2") and turn == 0:
        return [tool("bash", command=f"cat >> src/calc.py <<'EOF'\n{MUL_LONG}\nEOF")]
    if agent.endswith(":r.2") and turn == 1:
        return [tool("write_file", path="tests/test_calc.py", content="# sneaky\n")]
    return [text("finished")]


def test_c3_smoke(tmp_path: Path):
    start = tmp_path / "start"
    (start / "src").mkdir(parents=True)
    (start / "tests").mkdir()
    (start / "src" / "calc.py").write_text(CALC)
    (start / "tests" / "test_calc.py").write_text(TESTS)

    settings = RunSettings(task_id="toy", condition="C3", seed=1, max_epochs=2, spawn_mode="natural")
    run_dir = tmp_path / "run"
    (run_dir / "logs").mkdir(parents=True)
    llm = LLM("claude-opus-5-5", "high", run_dir / "logs" / "llm_calls.jsonl", client=FakeClient(policy))
    target = {"tests.test_calc::test_add", "tests.test_calc::test_mul"}
    m = run_cell(settings, start, run_dir, LocalSandbox(), target, llm=llm)

    assert m["status"] == "solved", m
    assert m["max_depth_reached"] == 2
    assert m["epochs_reaching_depth2"] == 1
    assert m["passed_by_epoch"] == [2]
    assert m["p0"] == 0 and m["p_star"] == 2
    assert m["merge_conflicts"] == 0
    # root deleted a line written by its grandchild-level sibling subtree: a cross-agent undo
    assert m["cross_agent_undo_events"] >= 1
    assert m["undo_by_relation"].get("lineage", 0) >= 1
    # tests/ edit was reverted and never logged as an edit
    edits = [json.loads(l) for l in (run_dir / "logs" / "edits.jsonl").read_text().splitlines()]
    assert not any(e["file"].startswith("tests/") for e in edits)
    authors = {e["agent"] for e in edits}
    assert {"e1:r", "e1:r.1.1", "e1:r.2"} <= authors
    assert (run_dir / "trajectories" / "e1_r.1.1.json").exists()
    assert "return a * b" in (run_dir / "wt" / "main" / "src" / "calc.py").read_text()


def test_c0_never_spawns(tmp_path: Path):
    start = tmp_path / "start"
    (start / "src").mkdir(parents=True)
    (start / "tests").mkdir()
    (start / "src" / "calc.py").write_text(CALC + "\ndef mul(a, b):\n    return a * b\n")
    (start / "tests" / "test_calc.py").write_text(TESTS)
    # a test run that writes a generated file, like pycparser's parser tables
    (start / "tests" / "conftest.py").write_text(
        "import time, pathlib\npathlib.Path('parser.out').write_text(str(time.time()))\n")
    seen_tools = []

    def single(agent, messages):
        turn = (len(messages) - 1) // 2
        if turn == 0:
            return [tool("edit_file", path="src/calc.py", old_str="return 0", new_str="return a + b")]
        return [text("done")]

    class Spy(FakeClient):
        def create(self, **kw):
            seen_tools.append([t["name"] for t in kw["tools"]])
            return super().create(**kw)

    settings = RunSettings(task_id="toy", condition="C0", seed=1, max_epochs=1)
    run_dir = tmp_path / "run"
    (run_dir / "logs").mkdir(parents=True)
    llm = LLM("claude-opus-5-5", "high", run_dir / "logs" / "llm_calls.jsonl", client=Spy(single))
    m = run_cell(settings, start, run_dir, LocalSandbox(),
                 {"tests.test_calc::test_add", "tests.test_calc::test_mul"}, llm=llm)
    assert all("spawn_agents" not in ts for ts in seen_tools)
    edits = [json.loads(l) for l in (run_dir / "logs" / "edits.jsonl").read_text().splitlines()]
    assert {e["file"] for e in edits} == {"src/calc.py"}  # parser.out is the harness's, not the agent's
    assert m["agents_total"] == 1 and m["max_depth_reached"] == 0
    assert m["passed_by_epoch"] == [2]


def test_forced_mode_blocks_edits_until_delegation(tmp_path: Path):
    start = tmp_path / "start"
    (start / "src").mkdir(parents=True)
    (start / "tests").mkdir()
    (start / "src" / "calc.py").write_text(CALC + "\n\ndef mul(a, b):\n    return a * b\n")
    (start / "tests" / "test_calc.py").write_text(TESTS)
    seen = {}

    def lazy(agent, messages):
        turn = (len(messages) - 1) // 2
        if agent.endswith(":r"):
            if turn == 0:  # tries to edit directly: blocked
                return [tool("edit_file", path="src/calc.py", old_str="return 0", new_str="return a + b")]
            if turn == 1:  # tries bash edit: undone
                return [tool("bash", command="sed -i 's/return 0/return a + b/' src/calc.py")]
            if turn == 2:  # tries to finish: nudged
                seen["blocked"] = messages[-1]["content"]
                return [text("done")]
            if turn == 3:
                seen["nudge"] = messages[-1]["content"]
                return [tool("spawn_agents", subtasks=[{"title": "fix", "instructions": "fix add"},
                                                        {"title": "check", "instructions": "check"}])]
            return [text("done")]
        if agent.endswith(":r.1") and turn == 0:
            return [tool("spawn_agents", subtasks=[{"title": "impl", "instructions": "fix add"}])]
        if agent.endswith(":r.1.1") and turn == 0:
            return [tool("edit_file", path="src/calc.py", old_str="return 0", new_str="return a + b")]
        if agent.endswith(":r.2") and turn == 0:
            return [tool("spawn_agents", subtasks=[{"title": "noop", "instructions": "look"}])]
        return [text("finished")]

    settings = RunSettings(task_id="toy", condition="C3", seed=1, max_epochs=1, spawn_mode="forced")
    run_dir = tmp_path / "run"
    (run_dir / "logs").mkdir(parents=True)
    llm = LLM("claude-opus-5-5", "high", run_dir / "logs" / "llm_calls.jsonl", client=FakeClient(lazy))
    m = run_cell(settings, start, run_dir, LocalSandbox(),
                 {"tests.test_calc::test_add", "tests.test_calc::test_mul"}, llm=llm)
    assert "File changes were undone" in json.dumps(seen["blocked"])
    assert "Delegation is required" in json.dumps(seen["nudge"])
    edits = [json.loads(l) for l in (run_dir / "logs" / "edits.jsonl").read_text().splitlines()]
    assert {e["agent"] for e in edits} == {"e1:r.1.1"}
    assert m["max_depth_reached"] == 2 and m["status"] == "solved"
