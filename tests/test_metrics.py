from pilot.metrics import anc, churn, detect_undos, norm
from pilot.workspace import parse_u0_diff


def edit(seq, agent, epoch, added=(), removed=(), file="src/app.py"):
    return {"seq": seq, "agent": agent, "epoch": epoch, "file": file,
            "added": list(added), "removed": list(removed)}


def test_norm_skips_trivial_lines():
    assert norm("   ") is None
    assert norm("    pass") is None
    assert norm(")") is None
    assert norm("# comment here") is None
    assert norm("    return validate(x)") == "return validate(x)"


def test_extract_then_inline_is_a_cross_agent_undo():
    edits = [
        edit(1, "e1:r.1", 1, added=["class Validator:", "    def check(self, req):"]),
        edit(2, "e1:r.2", 1, removed=["class Validator:", "    def check(self, req):"]),
    ]
    ev = detect_undos(edits)
    assert len(ev) == 1
    assert ev[0].kind == "delete" and ev[0].n_lines == 2 and ev[0].cross_agent
    assert ev[0].relation({"e1:r.1": "e1:r", "e1:r.2": "e1:r"}) == "sibling"


def test_readd_of_removed_base_line():
    edits = [
        edit(1, "e1:r", 1, removed=["timeout = compute_timeout(cfg)"]),
        edit(2, "e2:r", 2, added=["timeout = compute_timeout(cfg)"]),
    ]
    ev = detect_undos(edits)
    assert [(e.kind, e.relation({})) for e in ev] == [("readd", "cross_epoch")]


def test_own_rewrite_is_self_undo_not_cross():
    edits = [edit(1, "a", 1, added=["x = compute()"]), edit(2, "a", 1, removed=["x = compute()"])]
    ev = detect_undos(edits)
    assert len(ev) == 1 and not ev[0].cross_agent


def test_lines_in_different_files_do_not_match():
    edits = [edit(1, "a", 1, added=["x = compute()"], file="a.py"),
             edit(2, "b", 1, removed=["x = compute()"], file="b.py")]
    assert detect_undos(edits) == []


def test_churn_window():
    edits = [edit(1, "a", 1, added=["value = 1 + 2"]), edit(2, "b", 5, removed=["value = 1 + 2"])]
    assert churn(edits, window_epochs=3) == 0
    assert churn(edits, window_epochs=4) == 1


def test_anc_matches_swe_ci_definition():
    assert anc(10, 20, [15, 20]) == (0.5 + 1.0) / 2
    assert anc(10, 20, [5]) == -0.5


def test_parse_u0_diff():
    diff = """diff --git a/src/a.py b/src/a.py
index 1..2 100644
--- a/src/a.py
+++ b/src/a.py
@@ -1 +1 @@
-old line
+new line
diff --git a/b.py b/b.py
new file mode 100644
--- /dev/null
+++ b/b.py
@@ -0,0 +1 @@
+hello
"""
    assert parse_u0_diff(diff) == {"src/a.py": {"added": ["new line"], "removed": ["old line"]},
                                   "b.py": {"added": ["hello"], "removed": []}}


def test_budget_turns_are_shared():
    from pilot.llm import Budget
    b = Budget(limit_usd=10.0, limit_turns=3)
    for _ in range(3):
        assert not b.exhausted
        b.charge(0.01)
    assert b.exhausted


def test_select_tasks_targets_upper_gaps_and_distinct_repos():
    from pilot.swe_ci import select_tasks
    rows = [{"task_id": f"t{i}", "repo_name": f"r{i % 7}", "test_gap": str(g)}
            for i, g in enumerate([5, 10, 20, 25, 30, 40, 60, 90, 120, 150, 900])]
    picked = select_tasks(rows, n=3, quantile=0.8, max_gap=400)
    gaps = {r["task_id"]: int(r["test_gap"]) for r in rows}
    assert len(picked) == 3 and all(gaps[t] >= 60 for t in picked)
    assert "t10" not in picked  # above max_gap
