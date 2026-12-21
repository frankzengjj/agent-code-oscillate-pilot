"""The full set of conditions: matched agent counts, sibling context, design log, yoked budgets."""

import json
from pathlib import Path

import pytest

from pilot.config import RunSettings, parse_condition
from pilot.llm import LLM, FakeClient
from pilot.run import run_cell, yoked_budgets
from pilot.sandbox import LocalSandbox

CALC = "def add(a, b):\n    return 0\n"
TESTS = (
    "from calc import add, mul\n\n"
    "def test_add():\n    assert add(2, 3) == 5\n\n"
    "def test_mul():\n    assert mul(2, 3) == 6\n"
)
TARGET = {"tests.test_calc::test_add", "tests.test_calc::test_mul"}


def tool(name, **inp):
    return {"type": "tool_use", "id": f"tu_{name}_{abs(hash(str(inp))) % 10**8}", "name": name, "input": inp}


def text(t):
    return {"type": "text", "text": t}


def first_text(messages) -> str:
    c = messages[0]["content"]
    return c if isinstance(c, str) else c[0]["text"]


def make_start(tmp_path: Path) -> Path:
    start = tmp_path / "start"
    (start / "src").mkdir(parents=True)
    (start / "tests").mkdir()
    (start / "src" / "calc.py").write_text(CALC)
    (start / "tests" / "test_calc.py").write_text(TESTS)
    return start


def run(tmp_path: Path, condition: str, policy, **kw) -> tuple[dict, Path]:
    settings = RunSettings(task_id="toy", condition=condition, seed=1,
                           max_epochs=kw.pop("max_epochs", 1), spawn_mode=kw.pop("spawn_mode", "forced"), **kw)
    run_dir = tmp_path / "run"
    (run_dir / "logs").mkdir(parents=True)
    llm = LLM("claude-opus-5-5", "high", run_dir / "logs" / "llm_calls.jsonl", client=FakeClient(policy))
    return run_cell(settings, make_start(tmp_path), run_dir, LocalSandbox(), TARGET, llm=llm), run_dir


def test_condition_flags_parse():
    cond, flags = parse_condition("C3+sib+log")
    assert cond.max_depth == 2 and flags == {"sib", "log"}
    with pytest.raises(ValueError):
        parse_condition("C3+bogus")
    with pytest.raises(ValueError):
        parse_condition("C0+sib")


@pytest.mark.parametrize("condition,depth", [("C1", 1), ("C2", 1), ("C3", 2), ("C4", 3), ("C6", 2)])
def test_every_multi_agent_condition_builds_a_seven_agent_tree(tmp_path: Path, condition, depth):
    """Greedy agents ask for 6 sub-agents each; the quota rule trims every tree to 7 agents
    at the condition's full depth, so depth is not confounded with agent count."""
    def greedy(agent, messages):
        if len(messages) == 1:
            return [tool("spawn_agents", subtasks=[{"title": f"t{i}", "instructions": "look around"}
                                                   for i in range(6)])]
        return [text("done")]

    m, run_dir = run(tmp_path, condition, greedy)
    assert m["agents_total"] == 7, m
    assert m["max_depth_reached"] == depth


def test_sibling_context_is_shown_only_with_the_flag(tmp_path: Path):
    briefs = {}

    def policy(agent, messages):
        if len(messages) == 1:
            briefs[agent] = first_text(messages)
            if agent.endswith(":r"):
                return [tool("spawn_agents", subtasks=[
                    {"title": "parser", "instructions": "Refactor the PARSER module."},
                    {"title": "cache", "instructions": "Add a CACHE layer."}])]
        return [text(f"report from {agent}")]

    run(tmp_path / "shown", "C1+sib", policy, spawn_mode="natural")
    first, second = briefs["e1:r.1"], briefs["e1:r.2"]
    assert "Add a CACHE layer." in first and "[you] parser" in first
    assert "expected to pass" in first          # the parent's own task
    assert "report from e1:r.1" in second        # shared workspace: earlier sibling's report
    briefs.clear()
    run(tmp_path / "hidden", "C1", policy, spawn_mode="natural")
    assert briefs["e1:r.1"] == "Refactor the PARSER module."


def test_design_log_carries_decisions_across_epochs(tmp_path: Path):
    seen = {}

    def policy(agent, messages):
        turn = (len(messages) - 1) // 2
        if agent == "e1:r":
            if turn == 0:
                return [tool("log_decision", decision="Keep arithmetic in calc.py", reason="one module is enough")]
            if turn == 1:
                return [tool("edit_file", path="src/calc.py", old_str="return 0", new_str="return a + b")]
            return [text("fixed add")]
        if agent == "e2:r":
            if turn == 0:
                seen["brief"] = first_text(messages)
                return [tool("bash", command="printf '\\n\\ndef mul(a, b):\\n    return a * b\\n' >> src/calc.py")]
            return [text("added mul")]
        return [text("done")]

    m, run_dir = run(tmp_path, "C0+log", policy, max_epochs=2, spawn_mode="natural")
    assert m["status"] == "solved"
    assert "#1 [e1:r] Keep arithmetic in calc.py - one module is enough" in seen["brief"]
    assert m["design_log_entries"] == 1
    log = [json.loads(l) for l in (run_dir / "logs" / "design_log.jsonl").read_text().splitlines()]
    assert log[0]["agent"] == "e1:r"


def test_yoked_budgets_copy_c0_spend_per_stage():
    c0 = [{"stage": 1, "cost_usd": 0.02, "turns": 40}, {"stage": 1, "cost_usd": 0.04, "turns": 60},
          {"stage": 3, "cost_usd": 0.001, "turns": 4}]
    b = yoked_budgets(c0)
    assert b["1"] == [0.03, 50]
    assert b["3"] == [0.005, 10]                     # floors
    assert b["default"][1] == round((40 + 60 + 4) / 3)
    s = RunSettings(task_id="t", condition="C3", seed=1, budget_mode="yoked", stage_budgets=b)
    assert s.budget_for(1) == (0.03, 50)
    assert s.budget_for(2) == (b["default"][0], b["default"][1])


def test_tree_stops_at_the_yoked_turn_budget(tmp_path: Path):
    def chatty(agent, messages):
        if agent.endswith(":r") and len(messages) == 1:
            return [tool("spawn_agents", subtasks=[{"title": "a", "instructions": "x"},
                                                   {"title": "b", "instructions": "y"}])]
        return [tool("bash", command="true")]       # never finishes on its own

    m, run_dir = run(tmp_path, "C2", chatty, spawn_mode="natural", budget_mode="yoked",
                     stage_budgets={"1": [5.0, 9]})
    ep = json.loads((run_dir / "logs" / "epochs.jsonl").read_text().splitlines()[0])
    assert ep["budget_turns"] == 9 and ep["budget_exhausted"]
    assert 9 <= ep["turns"] <= 9 + 2                 # parallel agents may overshoot by one call each


def test_c6_siblings_share_one_copy_at_the_same_time(tmp_path: Path):
    """C6: siblings run concurrently in one working copy, see each other's edits right away
    (no merge), and every edit stays attributed to the agent that made it."""
    import threading
    import time

    from pilot.metrics import detect_undos, read_jsonl

    both_running = threading.Barrier(2, timeout=10)  # fails if siblings ran one after another
    calc = tmp_path / "run" / "wt" / "main" / "src" / "calc.py"

    def policy(agent, messages):
        turn = (len(messages) - 1) // 2
        if agent == "e1:r":
            if turn == 0:
                return [tool("spawn_agents", subtasks=[{"title": "a", "instructions": "add a limit"},
                                                       {"title": "b", "instructions": "tune the limit"}])]
            return [text("done")]
        if turn == 0:
            both_running.wait()
            if agent == "e1:r.1":
                return [tool("edit_file", path="src/calc.py", old_str="    return 0\n",
                             new_str="    return 0\n\n\nLIMIT_VALUE = 10\n")]
            for _ in range(100):  # the sibling's edit shows up in the shared copy, unmerged
                if "LIMIT_VALUE = 10" in calc.read_text():
                    break
                time.sleep(0.05)
            return [tool("edit_file", path="src/calc.py", old_str="LIMIT_VALUE = 10", new_str="LIMIT_VALUE = 20")]
        return [text("done")]

    m, run_dir = run(tmp_path, "C6", policy, spawn_mode="natural")
    assert m["agents_total"] == 3 and m["merge_conflicts"] == 0
    events = read_jsonl(run_dir / "logs" / "events.jsonl")
    assert not [e for e in events if e["type"] == "merge"]
    edits = read_jsonl(run_dir / "logs" / "edits.jsonl")
    assert {(e["agent"], tuple(e["added"])) for e in edits} >= {("e1:r.1", ("", "", "LIMIT_VALUE = 10")),
                                                                ("e1:r.2", ("LIMIT_VALUE = 20",))}
    parents = {e["agent"]: e["parent"] for e in events if e["type"] == "agent_start"}
    [u] = [u for u in detect_undos(edits) if u.cross_agent]
    assert (u.by_agent, u.of_agent, u.relation(parents)) == ("e1:r.2", "e1:r.1", "sibling")
