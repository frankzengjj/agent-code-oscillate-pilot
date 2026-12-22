"""Who really wrote a removed line, read from a run's git history.

The edit log alone cannot say this: the same text may exist twice in a file, or be written by
two agents in separate working copies. Git can: `git blame` on the code just before an edit
names the commit each removed line came from, and commit ancestry says whether one edit could
see another.
"""

from __future__ import annotations

import re
import subprocess
from collections import Counter
from pathlib import Path

BASE = "base"           # the line came from the original repo or the harness, not from an agent
_AGENT = re.compile(r"e\d+:")


class History:
    def __init__(self, repo: Path, edits: list[dict]):
        self.repo = Path(repo)
        self.by_commit = {(e.get("commit"), e["file"]): e for e in edits}
        self.stats: Counter = Counter()
        # (commit, file, line number after the commit) -> owner, for lines an edit only moved or
        # reformatted: blame names the mover, but the line keeps its author
        self._kept: dict[tuple[str, str, int], dict | str] = {}
        self._diffs: dict[tuple[str, str], dict] = {}
        self._blames: dict[tuple[str, str], dict] = {}
        self._sees: dict[tuple[str, str], bool] = {}
        out = self._git("rev-list", "--all")
        self._commits = set(out.split()) if out else set()

    def _git(self, *args: str) -> str | None:
        p = subprocess.run(["git", "-C", str(self.repo), *args], capture_output=True)
        return p.stdout.decode("utf-8", "replace") if p.returncode == 0 else None

    def has(self, edit: dict) -> bool:
        return edit.get("commit") in self._commits

    def line_numbers(self, edit: dict, side: str) -> list[int | None]:
        """Line number of each logged line: before the edit for "removed", after it for "added"."""
        lines = edit[side]
        if not self.has(edit):
            return [None] * len(lines)
        key = (edit["commit"], edit["file"])
        if key not in self._diffs:
            found: dict[str, list[tuple[int, str]]] = {"removed": [], "added": []}
            diff = self._git("diff", "-U0", "--no-color", "--no-renames", key[0] + "^1", key[0], "--", key[1]) or ""
            old = new = 0
            in_hunk = False
            for line in diff.split("\n"):
                m = re.match(r"@@ -(\d+)(?:,\d+)? \+(\d+)", line)
                if m:
                    old, new, in_hunk = int(m[1]), int(m[2]), True
                elif in_hunk and line.startswith("-"):
                    found["removed"].append((old, line[1:]))
                    old += 1
                elif in_hunk and line.startswith("+"):
                    found["added"].append((new, line[1:]))
                    new += 1
            self._diffs[key] = found
        # the log can lack a few odd lines (e.g. added text starting with "++"), so match in order
        out: list[int | None] = []
        pool = self._diffs[key][side]
        i = 0
        for text in lines:
            j = next((j for j in range(i, len(pool)) if pool[j][1].rstrip("\r") == text.rstrip("\r")), None)
            out.append(None if j is None else pool[j][0])
            i = i if j is None else j + 1
        return out

    def keep_owner(self, edit: dict, line_no: int | None, owner: dict | str) -> None:
        """The line `edit` wrote at `line_no` still belongs to `owner`."""
        if line_no is not None:
            self._kept[edit["commit"], edit["file"], line_no] = owner

    def owner(self, edit: dict, line_no: int | None) -> dict | str | None:
        """The logged edit that wrote the line `edit` removes; BASE if no agent did; None if
        the history cannot tell (commit or line not found, or an agent's commit not in the log)."""
        if line_no is None:
            self.stats["untraced"] += 1
            return None
        rev, file = edit["commit"] + "^1", edit["file"]
        if (rev, file) not in self._blames:
            lines: dict[int, tuple[str, int, str, str]] = {}
            names: dict[str, str] = {}
            authors: dict[str, str] = {}
            sha, orig, final = "", 0, 0
            for line in (self._git("blame", "--porcelain", rev, "--", file) or "").split("\n"):
                m = re.match(r"([0-9a-f]{40}) (\d+) (\d+)", line)
                if m:
                    sha, orig, final = m[1], int(m[2]), int(m[3])
                elif line.startswith("author "):
                    authors[sha] = line[7:]
                elif line.startswith("filename "):
                    names[sha] = line[9:]
                elif line.startswith("\t"):
                    lines[final] = (sha, orig, names.get(sha, file), authors.get(sha, ""))
            self._blames[rev, file] = lines
        src = self._blames[rev, file].get(line_no)
        if src is None:
            self.stats["untraced"] += 1
            return None
        sha, orig, name, author = src
        if (sha, name) not in self.by_commit and _AGENT.match(author):
            self.stats["unlogged"] += 1
            return None
        self.stats["traced"] += 1
        if (sha, name, orig) in self._kept:
            return self._kept[sha, name, orig]
        return self.by_commit.get((sha, name), BASE)

    def sees(self, edit: dict, earlier: dict) -> bool:
        """Was `earlier` in the code that `edit` started from? True when the history cannot tell."""
        if not (self.has(edit) and self.has(earlier)):
            return True
        key = (earlier["commit"], edit["commit"])
        if key not in self._sees:
            self._sees[key] = subprocess.run(
                ["git", "-C", str(self.repo), "merge-base", "--is-ancestor", key[0], key[1] + "^1"],
                capture_output=True).returncode == 0
        return self._sees[key]
