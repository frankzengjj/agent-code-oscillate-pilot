from pilot.metrics import anc, churn, detect_undos, norm
from pilot.workspace import parse_u0_diff


def edit(seq, agent, epoch, added=(), removed=(), file="src/app.py", commit=None):
    return {"seq": seq, "agent": agent, "epoch": epoch, "file": file, "commit": commit,
            "added": list(added), "removed": list(removed)}


BLOCK = ["def load(path):", "    data = read_file(path)", "    return parse(data)"]


def kinds(edits, strict=True):
    return [(e.kind, e.by_agent, e.of_agent, e.n_lines) for e in detect_undos(edits, strict=strict)]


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


# --- strict detector: what does not count -------------------------------------------------

def test_insert_above_and_inside_old_code_is_not_an_undo():
    edits = [edit(1, "a", 1, added=BLOCK),
             edit(2, "b", 1, added=["def helper():", "    return 42", "    validate(path)"])]
    assert kinds(edits) == [] and kinds(edits, strict=False) == []


def test_move_within_a_file_is_not_an_undo():
    edits = [edit(1, "a", 1, added=BLOCK), edit(2, "b", 1, added=BLOCK, removed=BLOCK)]
    assert kinds(edits) == []
    assert ("delete", "b", "a", 3) in kinds(edits, strict=False)


def test_cross_file_move_keeps_the_author():
    edits = [edit(1, "a", 1, added=BLOCK, file="a.py"),
             edit(2, "b", 1, removed=BLOCK, file="a.py", commit="c2"),
             edit(3, "b", 1, added=BLOCK, file="util.py", commit="c2"),
             edit(4, "c", 1, removed=BLOCK, file="util.py")]
    # the move is free; deleting the moved code later is an undo of a's code
    assert kinds(edits) == [("delete", "c", "a", 3)]


def test_two_step_move_by_one_agent_in_one_epoch():
    edits = [edit(1, "a", 1, added=BLOCK),
             edit(2, "b", 1, removed=BLOCK),
             edit(3, "b", 1, added=BLOCK)]
    assert kinds(edits) == []
    # across epochs the same pair is a real delete of a's code and a self re-add
    late = [edit(1, "a", 1, added=BLOCK), edit(2, "b", 1, removed=BLOCK), edit(3, "b", 2, added=BLOCK)]
    assert kinds(late) == [("delete", "b", "a", 3), ("readd", "b", "b", 3)]


def test_reindent_spacing_quotes_and_trailing_comma_are_not_undos():
    edits = [edit(1, "a", 1, added=["x = call(a,b)", "    name = 'tok'", "    retries=3,"]),
             edit(2, "b", 1, removed=["x = call(a,b)", "    name = 'tok'", "    retries=3,"],
                  added=["        x = call( a, b )", 'name = "tok"', "retries = 3"])]
    assert kinds(edits) == []
    assert kinds(edits, strict=False) != []


def test_rewrap_is_not_an_undo():
    edits = [edit(1, "a", 1, added=["result = compute(alpha, beta, gamma)"]),
             edit(2, "b", 1, removed=["result = compute(alpha, beta, gamma)"],
                  added=["result = compute(", "    alpha, beta, gamma)"])]
    assert kinds(edits) == []


def test_extending_a_line_is_not_an_undo_but_shrinking_it_back_is():
    edits = [edit(1, "a", 1, added=["resp = fetch(url)"]),
             edit(2, "b", 1, removed=["resp = fetch(url)"], added=["resp = fetch(url, retries=3)"])]
    assert kinds(edits) == []
    edits.append(edit(3, "a", 1, removed=["resp = fetch(url, retries=3)"], added=["resp = fetch(url)"]))
    assert kinds(edits) == [("delete", "a", "b", 1)]


# --- strict detector: what still counts ---------------------------------------------------

def test_changed_value_is_an_undo():
    edits = [edit(1, "a", 1, added=["timeout = 30"]),
             edit(2, "b", 1, removed=["timeout = 30"], added=["timeout = 60"])]
    assert kinds(edits) == [("delete", "b", "a", 1)]


def test_strict_keeps_pilot_cases():
    edits = [edit(1, "e1:r.1", 1, added=["class Validator:", "    def check(self, req):"]),
             edit(2, "e1:r.2", 1, removed=["class Validator:", "    def check(self, req):"])]
    assert kinds(edits) == [("delete", "e1:r.2", "e1:r.1", 2)]
    edits = [edit(1, "e1:r", 1, removed=["timeout = compute_timeout(cfg)"]),
             edit(2, "e2:r", 2, added=["timeout = compute_timeout(cfg)"])]
    assert kinds(edits) == [("readd", "e2:r", "e1:r", 1)]


def test_strict_churn_ignores_moves():
    edits = [edit(1, "a", 1, added=BLOCK), edit(2, "b", 1, added=BLOCK, removed=BLOCK)]
    assert churn(edits) == 0
    assert churn(edits, strict=False) == 3


def test_rewraps_with_bracket_lines_and_split_commas_are_not_undos():
    # cases the first strict detector missed in pilot run 50488110781
    cases = [
        (["        return self.with_name(", "            name, keep_query=keep_query, keep_fragment=keep_fragment",
          "        )"],
         ["        return self.with_name(name, keep_query=keep_query, keep_fragment=keep_fragment)"]),
        (["        print(f'Checking {base} remote... ', end='', flush=True)"],
         ["        print(f'Checking {base} remote... ',", "              end='', flush=True)"]),
        (["        if style(spec) not in (pr_description.FULL, pr_description.FULL_NO_BRANCHES):"],
         ["        if style(spec) not in (", "                pr_description.FULL,",
          "                pr_description.FULL_NO_BRANCHES):"]),
        (["    return f(", "        alpha,", "        beta,", "    )"], ["    return f(alpha, beta)"]),
    ]
    for old, new in cases:
        edits = [edit(1, "a", 1, added=old), edit(2, "b", 1, removed=old, added=new)]
        assert kinds(edits) == [], old
        # the rewrapped code still belongs to its author
        edits.append(edit(3, "c", 1, removed=new))
        assert [k[:3] for k in kinds(edits)] == [("delete", "c", "a")], old


def test_changed_text_inside_a_rewrap_still_counts():
    old = ["    return f(", "        alpha,", "        beta,", "    )"]
    edits = [edit(1, "a", 1, added=old), edit(2, "b", 1, removed=old, added=["    return f(alpha, gamma)"])]
    assert kinds(edits) != []
