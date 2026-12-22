"""Git workspace with per-agent copies and an edit log with author attribution.

Each isolated agent works in its own clone of its parent's copy, with no remote, so git
inside it shows only the history the agent started from and its own work. The harness
collects every agent's commits in a separate bare repository (store.git) that no agent's
container mounts; history.bundle is made from it.

Every tool call that can change files is followed by `capture()`, which commits
whatever changed under the calling agent's name and appends one record per
changed file to edits.jsonl. Edits made through bash are captured the same way,
so attribution does not depend on which tool the agent used.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tarfile
import io
import threading
from dataclasses import dataclass
from pathlib import Path

GITIGNORE = "__pycache__/\n*.pyc\n.pytest_cache/\n*.egg-info/\n"
PROTECTED_DIRS = ("tests",)


class GitError(RuntimeError):
    pass


def _git(cwd: Path, *args: str, env: dict | None = None, check: bool = True) -> subprocess.CompletedProcess:
    full_env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", **(env or {})}
    p = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, env=full_env)
    if check and p.returncode != 0:
        raise GitError(f"git {' '.join(args)} failed in {cwd}: {p.stderr.strip()}")
    return p


def _author_env(agent_id: str) -> dict:
    return {
        "GIT_AUTHOR_NAME": agent_id, "GIT_AUTHOR_EMAIL": f"{agent_id}@pilot",
        "GIT_COMMITTER_NAME": agent_id, "GIT_COMMITTER_EMAIL": f"{agent_id}@pilot",
    }


_HUNK_FILE = re.compile(r"^diff --git a/(.*?) b/(.*)$")


def parse_u0_diff(diff: str) -> dict[str, dict[str, list[str]]]:
    """Parse `git diff -U0` into {path: {"added": [...], "removed": [...]}}."""
    files: dict[str, dict[str, list[str]]] = {}
    current = None
    for line in diff.splitlines():
        m = _HUNK_FILE.match(line)
        if m:
            current = files.setdefault(m.group(2), {"added": [], "removed": []})
            continue
        if current is None or line.startswith(("+++", "---", "@@", "index ", "new file", "deleted file",
                                                "similarity", "rename ", "Binary files", "old mode", "new mode")):
            continue
        if line.startswith("+"):
            current["added"].append(line[1:])
        elif line.startswith("-"):
            current["removed"].append(line[1:])
    return files


@dataclass
class Workspace:
    root: Path                 # run directory (mounted into the container)
    main: Path                 # main copy
    store: Path                # bare repository with every agent's commits; never shown to agents
    edits_path: Path
    events_path: Path

    def __post_init__(self):
        self._lock = threading.RLock()
        self._seq = 0

    # ---------- setup ----------
    @classmethod
    def create(cls, root: Path, source_dir: Path) -> "Workspace":
        root = root.resolve()
        main = root / "wt" / "main"
        main.parent.mkdir(parents=True, exist_ok=True)
        if main.exists():
            raise FileExistsError(f"{main} already exists; use a fresh run directory")
        subprocess.run(["cp", "-a", f"{source_dir}/.", str(main)], check=True)
        gi = main / ".gitignore"
        gi.write_text((gi.read_text() + "\n" if gi.exists() else "") + GITIGNORE)
        _git(main, "init", "-q", "-b", "main")
        _git(main, "add", "-A")
        _git(main, "commit", "-q", "-m", "base", env=_author_env("base"))
        logs = root / "logs"
        logs.mkdir(exist_ok=True)
        store = root / "store.git"
        _git(root, "init", "-q", "--bare", "-b", "main", str(store))
        ws = cls(root=root, main=main, store=store, edits_path=logs / "edits.jsonl",
                 events_path=logs / "events.jsonl")
        ws.publish(main)
        return ws

    def publish(self, wt: Path) -> str:
        """Copy the commits behind `wt`'s HEAD to the store; returns the HEAD commit."""
        branch = "main" if wt == self.main else f"agents/{wt.name}"
        sha = self.head(wt)
        # a ref per state keeps a commit in the bundle even if the agent later moves its
        # branch away from it (e.g. git reset/checkout in bash); the replay needs it
        _git(wt, "push", "-q", "--no-verify", str(self.store), f"+HEAD:refs/heads/{branch}", f"+HEAD:refs/edits/{sha}")
        return sha

    def tree(self, sha: str) -> str:
        return _git(self.store, "rev-parse", f"{sha}^{{tree}}").stdout.strip()

    def export(self, sha: str, dest: Path) -> Path:
        """Write the files of a published commit to `dest`, without git data."""
        shutil.rmtree(dest, ignore_errors=True)
        dest.mkdir(parents=True)
        data = subprocess.run(["git", "archive", sha], cwd=self.store, check=True, capture_output=True).stdout
        with tarfile.open(fileobj=io.BytesIO(data)) as tar:
            tar.extractall(dest, filter="data")
        return dest

    def after_harness_tests(self, wt: Path) -> list[str]:
        """Called after the harness itself runs the tests, when all agent work is committed.

        Files the test run generated (parser tables, caches...) are not agent edits:
        untracked ones are added to the shared exclude file, tracked ones are restored.
        """
        with self._lock:
            untracked = _git(wt, "ls-files", "--others", "--exclude-standard").stdout.split("\n")
            untracked = [u for u in untracked if u.strip()]
            if untracked:
                common = Path(_git(wt, "rev-parse", "--git-common-dir").stdout.strip())
                if not common.is_absolute():
                    common = wt / common
                exclude = common / "info" / "exclude"
                exclude.parent.mkdir(parents=True, exist_ok=True)
                with exclude.open("a") as f:
                    f.write("\n".join("/" + u for u in untracked) + "\n")
            _git(wt, "checkout", "--", ".", check=False)
            if untracked:
                self.log_event(type="harness_generated_files", files=untracked[:200])
            return untracked

    def replace_tests(self, tests_src: Path, label: str) -> int:
        """Swap in a new tests/ directory (next stage of a chained run).

        Committed as the harness, not logged as an agent edit. Returns the number of
        files that changed.
        """
        with self._lock:
            dst = self.main / "tests"
            subprocess.run(["rm", "-rf", str(dst)], check=True)
            subprocess.run(["cp", "-a", str(tests_src), str(dst)], check=True)
            _git(self.main, "add", "-A", "--", "tests")
            changed = _git(self.main, "diff", "--cached", "--name-only", "HEAD").stdout.split()
            if changed:
                _git(self.main, "commit", "-q", "--no-verify", "-m", f"harness: tests for {label}",
                     env=_author_env("harness"))
                self.publish(self.main)
            self.log_event(type="tests_replaced", label=label, files_changed=len(changed))
            return len(changed)

    def log_event(self, **record) -> None:
        with self._lock:
            with self.events_path.open("a") as f:
                f.write(json.dumps(record) + "\n")

    def head(self, wt: Path) -> str:
        return _git(wt, "rev-parse", "HEAD").stdout.strip()

    # ---------- edits ----------
    def capture(self, wt: Path, agent_id: str, epoch: int, tool: str) -> tuple[list[str], list[str]]:
        """Commit pending changes as `agent_id`. Returns (changed_files, reverted_protected_files)."""
        with self._lock:
            reverted = self._revert_protected(wt)
            _git(wt, "add", "-A")
            diff = _git(wt, "diff", "--cached", "-U0", "--no-color", "--no-renames", "HEAD").stdout
            if not diff.strip():
                return [], reverted
            files = parse_u0_diff(diff)
            _git(wt, "commit", "-q", "--no-verify", "-m", f"{agent_id}: {tool}", env=_author_env(agent_id))
            sha = self.publish(wt)
            with self.edits_path.open("a") as f:
                for path, ch in files.items():
                    self._seq += 1
                    f.write(json.dumps({
                        "seq": self._seq, "epoch": epoch, "agent": agent_id, "file": path,
                        "tool": tool, "commit": sha, "added": ch["added"], "removed": ch["removed"],
                    }) + "\n")
            return list(files), reverted

    def discard(self, wt: Path) -> list[str]:
        """Throw away uncommitted changes (forced mode, before an agent has delegated)."""
        with self._lock:
            status = _git(wt, "status", "--porcelain").stdout
            touched = [line[3:] for line in status.splitlines() if line.strip()]
            if touched:
                _git(wt, "checkout", "--", ".", check=False)
                _git(wt, "clean", "-fdq", check=False)
            return touched

    def _revert_protected(self, wt: Path) -> list[str]:
        status = _git(wt, "status", "--porcelain", "--", *PROTECTED_DIRS).stdout
        touched = [line[3:] for line in status.splitlines() if line.strip()]
        if touched:
            _git(wt, "checkout", "HEAD", "--", *PROTECTED_DIRS, check=False)
            _git(wt, "clean", "-fdq", "--", *PROTECTED_DIRS, check=False)
        return touched

    # ---------- copies ----------
    def fork(self, parent_wt: Path, child_id: str, epoch: int) -> Path:
        """A separate repository holding the parent's current code and its history, nothing else.

        Fetching HEAD copies only the commits reachable from it (a plain local clone would also
        copy unreachable objects, which `git fsck` can list), and leaves no remote behind.
        """
        with self._lock:
            safe = re.sub(r"[^A-Za-z0-9._-]", "_", child_id)
            path = self.root / "wt" / safe
            path.mkdir(parents=True)
            _git(path, "init", "-q", "-b", "main")
            _git(path, "fetch", "-q", "--no-tags", str(parent_wt), "HEAD")
            _git(path, "reset", "-q", "--hard", "FETCH_HEAD")
            (path / ".git" / "FETCH_HEAD").unlink(missing_ok=True)
            # files the harness's test runs generate are ignored in every copy
            exclude = parent_wt / ".git" / "info" / "exclude"
            if exclude.exists():
                (path / ".git" / "info").mkdir(exist_ok=True)
                shutil.copyfile(exclude, path / ".git" / "info" / "exclude")
            return path

    def merge(self, parent_wt: Path, child_wt: Path, parent_id: str) -> dict:
        """Merge a child's work into the parent's copy. Aborts on conflict.

        The child's branch stays in the parent's copy until `drop_copy`, for `branch_diff`.
        """
        with self._lock:
            branch = f"agents/{child_wt.name}"
            _git(parent_wt, "fetch", "-q", "--no-tags", str(child_wt), f"+HEAD:refs/heads/{branch}")
            (parent_wt / ".git" / "FETCH_HEAD").unlink(missing_ok=True)
            before = self.head(parent_wt)
            stat = _git(parent_wt, "diff", "--stat", f"{before}...{branch}").stdout.strip()
            p = _git(parent_wt, "merge", "--no-ff", "--no-edit", "-m", f"merge {branch}", branch,
                     env=_author_env(parent_id), check=False)
            if p.returncode != 0:
                conflicts = _git(parent_wt, "diff", "--name-only", "--diff-filter=U").stdout.split()
                _git(parent_wt, "merge", "--abort", check=False)
                return {"ok": False, "branch": branch, "conflicts": conflicts, "stat": stat}
            return {"ok": True, "branch": branch, "conflicts": [], "stat": stat,
                    "commit": self.publish(parent_wt)}

    def adopt(self, sha: str) -> bool:
        """Make a published commit the main copy's code (stop rule: the copy that passed first)."""
        with self._lock:
            _git(self.main, "fetch", "-q", "--no-tags", str(self.store), f"refs/edits/{sha}")
            (self.main / ".git" / "FETCH_HEAD").unlink(missing_ok=True)
            p = _git(self.main, "merge", "-q", "--ff-only", sha, check=False)
            if p.returncode != 0:
                p = _git(self.main, "merge", "-q", "--no-edit", "-m", f"adopt {sha[:12]}", sha,
                         env=_author_env("harness"), check=False)
                if p.returncode != 0:
                    _git(self.main, "merge", "--abort", check=False)
            ok = p.returncode == 0
            if ok:
                self.publish(self.main)
            self.log_event(type="adopt", commit=sha, ok=ok)
            return ok

    def drop_copy(self, parent_wt: Path, child_wt: Path) -> None:
        with self._lock:
            _git(parent_wt, "branch", "-q", "-D", f"agents/{child_wt.name}", check=False)
            shutil.rmtree(child_wt, ignore_errors=True)

    def branch_diff(self, parent_wt: Path, branch: str, limit: int = 6000) -> str:
        d = _git(parent_wt, "diff", f"HEAD...{branch}", check=False).stdout
        return d if len(d) <= limit else d[:limit] + "\n... [diff truncated]"
