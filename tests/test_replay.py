"""Tests-only replay on a hand-built history (no Docker, no model)."""

import json
import os
import subprocess
from pathlib import Path

from pilot.replay import classify, replay_cell, stable_outcomes
from pilot.sandbox import LocalSandbox

TESTS = ("from calc import add, mul\n\n"
         "def test_add():\n    assert add(2, 3) == 5\n\n"
         "def test_mul():\n    assert mul(2, 3) == 6\n")


def _commit(repo, agent, files):
    for name, text in files.items():
        p = repo / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    env = {**os.environ, "GIT_AUTHOR_NAME": agent, "GIT_AUTHOR_EMAIL": "a@pilot",
           "GIT_COMMITTER_NAME": agent, "GIT_COMMITTER_EMAIL": "a@pilot"}
    subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-qm", agent], check=True, env=env)
    return subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], check=True,
                          capture_output=True, text=True).stdout.strip()


def calc(mul_body, extra=""):
    return f"def add(a, b):\n    return a + b\n\n\ndef mul(a, b):\n{mul_body}\n{extra}"


def build_cell(tmp: Path) -> Path:
    repo = tmp / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
    _commit(repo, "base", {"src/calc.py": calc("    return 0"), "tests/test_calc.py": TESTS})
    fix = "    result_value = a * b\n    return result_value"
    steps = [  # (agent, epoch, mul body, extra, added, removed)
        ("e1:r.1", 1, fix, "", fix.split("\n"), ["    return 0"]),
        ("e1:r.2", 1, fix, "LIMIT_VALUE = 10\n", ["LIMIT_VALUE = 10"], []),
        ("e1:r", 1, "    return a - b", "LIMIT_VALUE = 10\n", ["    return a - b"], fix.split("\n")),
        ("e1:r", 1, "    return a - b", "LIMIT_VALUE = 10\nNOTE_TEXT = 'x'\n", ["NOTE_TEXT = 'x'"], []),
        ("e2:r", 2, "    return a - b", "LIMIT_VALUE = 20\nNOTE_TEXT = 'x'\n",
         ["LIMIT_VALUE = 20"], ["LIMIT_VALUE = 10"]),
        ("e2:r", 2, "    return a * b", "LIMIT_VALUE = 20\nNOTE_TEXT = 'x'\n",
         ["    return a * b"], ["    return a - b"]),
    ]
    edits = []
    for seq, (agent, epoch, body, extra, added, removed) in enumerate(steps, 1):
        c = _commit(repo, agent, {"src/calc.py": calc(body, extra)})
        edits.append({"seq": seq, "epoch": epoch, "agent": agent, "file": "src/calc.py", "tool": "edit_file",
                      "commit": c, "added": added, "removed": removed})
    cell = tmp / "cell"
    (cell / "logs").mkdir(parents=True)
    subprocess.run(["git", "-C", str(repo), "bundle", "create", "-q", str(cell / "history.bundle"), "--all"],
                   check=True, capture_output=True)
    (cell / "logs" / "edits.jsonl").write_text("".join(json.dumps(e) + "\n" for e in edits))
    agents = [("e1:r", None), ("e1:r.1", "e1:r"), ("e1:r.2", "e1:r"), ("e2:r", None)]
    (cell / "logs" / "events.jsonl").write_text("".join(
        json.dumps({"type": "agent_start", "agent": a, "parent": p}) + "\n" for a, p in agents))
    return cell


def test_replay_classifies_overwrites_by_test_effect(tmp_path):
    res = replay_cell(build_cell(tmp_path), lambda mount: LocalSandbox(), tmp_path / "work", reps=2, timeout=120)
    ow = {(r["by_agent"], r["of_agent"]): r for r in res["events"] if r["kind"] == "overwrite"}
    assert set(ow) == {("e1:r", "e1:r.1"), ("e2:r", "e1:r.2"), ("e2:r", "e1:r")}
    # root rewrites its child's working mul with a wrong one: test_mul broke
    r = ow[("e1:r", "e1:r.1")]
    assert r["within_round"] and r["relation"] == "lineage"
    assert r["test_effect"] == r["test_effect_edit"] == "breaking"
    assert r["broke"] == ["tests.test_calc::test_mul"]
    # the next round's fix makes test_mul pass again: needed
    assert ow[("e2:r", "e1:r")]["test_effect"] == "needed"
    # changing a constant no test reads: unneeded at the edit, but the agent's finished
    # code also holds its fix, so the agent-level split calls it needed
    r = ow[("e2:r", "e1:r.2")]
    assert r["test_effect_edit"] == "unneeded" and r["test_effect"] == "needed"
    s = res["summary"]
    assert s["within_round"]["overwrite_breaking"] == 1 and s["cross_round"]["overwrites"] == 2


def test_flaky_tests_are_left_out():
    stable, flaky = stable_outcomes([{"t1": "passed", "t2": "passed"}, {"t1": "passed", "t2": "failed"}])
    assert stable == {"t1": "passed"} and flaky == {"t2"}
    assert classify({"t1": "passed", "t2": "passed"}, {"t1": "passed"}, {"t2"})[0] == "unneeded"
    assert classify({}, {"t1": "passed"}, set())[0] == "unknown"


def test_replay_report_table(tmp_path):
    from pilot.replay_report import load, render
    res = replay_cell(build_cell(tmp_path), lambda mount: LocalSandbox(), tmp_path / "work", reps=1, timeout=120)
    out = tmp_path / "out"
    out.mkdir()
    (out / "acme__toy__1__2__C3__s1.json").write_text(json.dumps(res))
    text = render(load(out))
    assert "| toy | C3 | s1 | 0 | 1 | 0 | 0 | 0 | 1 | 1 |" in text
    assert "| **median** | **C3** |" in text


def test_wasted_spend_charges_the_overwritten_agent():
    from pilot.replay import wasted_spend
    edits = [{"agent": "a", "added": ["value_one = 1", "value_two = 2", "value_three = 3", "value_four = 4"]},
             {"agent": "b", "added": ["value_five = 5", "    pass", ""]}]
    rows = [{"kind": "overwrite", "of_agent": "a", "n_lines": 1, "within_round": True, "test_effect": "unneeded"},
            {"kind": "overwrite", "of_agent": "a", "n_lines": 1, "within_round": False, "test_effect": "unneeded"},
            {"kind": "overwrite", "of_agent": "b", "n_lines": 1, "within_round": True, "test_effect": "needed"},
            {"kind": "revert", "of_agent": "b", "n_lines": 1, "within_round": True}]
    sp = wasted_spend(rows, edits, {"a": 2.0, "b": 1.0}, stages_solved=4)
    assert sp["usd_per_solved_stage"] == 0.75
    assert sp["wasted_usd_within_round"] == 0.5 and sp["wasted_usd_all"] == 1.0
    assert sp["wasted_share_all"] == round(1 / 3, 4) and sp["wasted_per_solved_stage_all"] == 0.25


def test_replay_labels_overwrites_with_missing_commits_unknown(tmp_path):
    cell = build_cell(tmp_path)
    edits = [json.loads(line) for line in (cell / "logs" / "edits.jsonl").read_text().splitlines()]
    edits[2]["commit"] = "0" * 40  # root's overwrite of e1:r.1: commit not in the bundle
    (cell / "logs" / "edits.jsonl").write_text("".join(json.dumps(e) + "\n" for e in edits))
    res = replay_cell(cell, lambda mount: LocalSandbox(), tmp_path / "work", reps=1, timeout=120)
    ow = {(r["by_agent"], r["of_agent"]): r for r in res["events"] if r["kind"] == "overwrite"}
    r = ow[("e1:r", "e1:r.1")]
    assert r["test_effect"] == r["test_effect_edit"] == "unknown" and r["missing_commit"]
    assert ow[("e2:r", "e1:r")]["test_effect"] == "needed"
