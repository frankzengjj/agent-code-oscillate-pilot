"""Undo detection backed by the git history: the cases text matching gets wrong."""

import subprocess

from pilot.metrics import detect_undos
from pilot.workspace import Workspace


class Run:
    def __init__(self, tmp_path, **files):
        src = tmp_path / "src_dir"
        src.mkdir()
        for name, text in files.items():
            (src / f"{name}.py").write_text(text)
        self.ws = Workspace.create(tmp_path / "run", src)

    def edit(self, wt, agent, epoch=1, **files):
        for name, text in files.items():
            (wt / f"{name}.py").write_text(text)
        self.ws.capture(wt, agent, epoch, "edit_file")

    def undos(self, history=True):
        import json
        edits = [json.loads(x) for x in self.ws.edits_path.read_text().splitlines()]
        found = detect_undos(edits, repo=self.ws.store if history else None)
        return [(u.kind, u.by_agent, u.of_agent, u.n_lines) for u in found if u.cross_agent]


BASE = "first_value = 1\nlast_value = 9\n"


def test_same_text_in_separate_copies_is_not_an_overwrite(tmp_path):
    run = Run(tmp_path, m=BASE)
    a, b = (run.ws.fork(run.ws.main, f"e1:r.{i}", 1) for i in (1, 2))
    run.edit(a, "e1:r.1", m=BASE + "stub_value = 5\n")
    run.edit(b, "e1:r.2", m=BASE + "stub_value = 5\n")
    run.edit(a, "e1:r.1", m=BASE)                       # removes its own stub
    assert run.undos(history=False) == [("delete", "e1:r.1", "e1:r.2", 1)]
    assert run.undos() == []


def test_removing_the_original_twin_of_a_line_is_not_an_overwrite(tmp_path):
    run = Run(tmp_path, m="check(value)\n" + BASE)
    run.edit(run.ws.main, "e1:r.1", m="check(value)\n" + BASE + "check(value)\n")
    run.edit(run.ws.main, "e1:r", m=BASE + "check(value)\n")
    assert run.undos(history=False) == [("delete", "e1:r", "e1:r.1", 1)]
    assert run.undos() == []


def test_real_overwrite_after_a_merge_names_the_right_agent(tmp_path):
    run = Run(tmp_path, m=BASE, n=BASE)
    a, b = (run.ws.fork(run.ws.main, f"e1:r.{i}", 1) for i in (1, 2))
    run.edit(a, "e1:r.1", m="call(x)\n" + BASE)
    run.edit(b, "e1:r.2", m=BASE + "call(x)\n")
    for wt in (a, b):
        assert run.ws.merge(run.ws.main, wt, "e1:r")["ok"]
    run.edit(run.ws.main, "e1:r", m="other(y)\n" + BASE + "call(x)\n")
    assert run.undos() == [("delete", "e1:r", "e1:r.1", 1)]


def test_moved_and_reindented_lines_keep_their_author(tmp_path):
    run = Run(tmp_path, m=BASE, n=BASE)
    main = run.ws.main
    run.edit(main, "e1:r.1", m=BASE + "child_value = 3\n")
    run.edit(main, "e1:r.2", m=BASE, n=BASE + "if True:\n    child_value = 3\n")   # move + reindent
    run.edit(main, "e1:r", n=BASE + "if True:\n    child_value = 4\n")
    assert run.undos() == [("delete", "e1:r", "e1:r.1", 1)]


def test_revert_needs_the_removal_in_its_own_copy(tmp_path):
    run = Run(tmp_path, m=BASE + "old_value = 2\n", n=BASE)
    a, b = (run.ws.fork(run.ws.main, f"e1:r.{i}", 1) for i in (1, 2))
    run.edit(a, "e1:r.1", m=BASE)
    run.edit(b, "e1:r.2", m="old_value = 2\n" + BASE + "old_value = 2\n")   # never saw the removal
    assert run.undos(history=False) == [("readd", "e1:r.2", "e1:r.1", 1)]
    assert run.undos() == []
    assert run.ws.merge(run.ws.main, a, "e1:r")["ok"]
    run.edit(run.ws.main, "e1:r", m=BASE + "old_value = 2\n")
    assert run.undos() == [("readd", "e1:r", "e1:r.1", 1)]


def test_edit_missing_from_the_history_falls_back_to_text(tmp_path):
    run = Run(tmp_path, m=BASE)
    run.edit(run.ws.main, "e1:r.1", m=BASE + "child_value = 3\n")
    run.edit(run.ws.main, "e1:r", m=BASE + "child_value = 4\n")
    log = run.ws.edits_path.read_text().splitlines()
    sha = subprocess.run(["git", "-C", str(run.ws.main), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    run.ws.edits_path.write_text("\n".join(log).replace(sha, "0" * 40) + "\n")
    assert run.undos() == [("delete", "e1:r", "e1:r.1", 1)]
