"""Did each within-round overwrite really remove lines the other agent wrote?

The strict detector matches lines by text in log order. It does not look at which working copy an
edit was made in, or whether the removed line is the same one the other agent added. For every
overwrite this checks, with git blame on the code just before the overwriting commit, how many of
the matched removed lines were last written by the agent the event names.

  real         at least one matched line was written by that agent
  wrong_agent  none was, but another agent of the same round wrote one: a real overwrite, wrong name
  false        the lines were the overwriting agent's own, or older than this round

It also marks scratch files: files an agent created that the overwrite deletes (changelog entries aside).

usage: python ownership.py <runs/RUN_ID directory> <work dir for clones>
"""
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from pilot.metrics import detect_undos, read_jsonl, tokens  # noqa: E402


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout


def removed_linenos(repo, commit, path):
    """Old-side line numbers and text removed by `commit` from `path`, against its first parent."""
    out, n = [], 0
    for line in git(repo, "diff", "-U0", "--no-renames", commit + "^1", commit, "--", path).splitlines():
        m = re.match(r"@@ -(\d+)", line)
        if m:
            n = int(m[1])
        elif line.startswith("-") and not line.startswith("--- "):
            out.append((n, line[1:]))
            n += 1
    return out


def authors(repo, rev, path):
    """Author of each line; 1-based."""
    out, meta = {}, {}
    for line in git(repo, "blame", "--line-porcelain", rev, "--", path).splitlines():
        m = re.match(r"([0-9a-f]{40}) \d+ (\d+)", line)
        if m:
            no = int(m[2])
        elif line.startswith("author "):
            out[no] = line[7:]
    return out


def main():
    run, work = Path(sys.argv[1]), Path(sys.argv[2])
    rows = []
    for f in sorted((run / "replay" / "replay").glob("*.json")):
        cell = f.stem
        task, cond, seed = cell.rsplit("__", 2)
        src = run / "all-runs" / f"run-{task}-{cond}-{seed}" / cell
        repo = work / cell
        if not repo.exists():
            subprocess.run(["git", "clone", "-q", "--mirror", str(src / "history.bundle"), str(repo)], check=True)
        edits = read_jsonl(src / "logs" / "edits.jsonl")
        by_seq = {e["seq"]: e for e in edits}
        undos = [u for u in detect_undos(edits) if u.cross_agent]
        events = json.loads(f.read_text())["events"]
        assert len(undos) == len(events)
        base = set(git(repo, "ls-tree", "-r", "--name-only",
                       git(repo, "rev-list", "--max-parents=0", "--all").split()[0]).splitlines())
        blame = {}
        for i, (u, r) in enumerate(zip(undos, events)):
            if r["kind"] != "overwrite" or not r["within_round"]:
                continue
            row = {"id": f"{cell.split('__')[1]}-{cond}-{i}", "cond": cond, "effect": r["test_effect"],
                   "relation": r["relation"], "file": r["file"], "n_lines": r["n_lines"]}
            c = by_seq[u.by_seq]["commit"]
            theirs = {"".join(tokens(x) or []) for x in by_seq[u.of_seq]["added"]} - {""}
            try:
                if (c, u.file) not in blame:
                    blame[c, u.file] = (authors(repo, c + "^1", u.file), removed_linenos(repo, c, u.file))
                who, gone = blame[c, u.file]
            except subprocess.CalledProcessError:
                rows.append({**row, "owner": "missing"})
                continue
            owners = Counter(who.get(n) for n, x in gone if "".join(tokens(x) or []) in theirs)
            still = subprocess.run(["git", "-C", str(repo), "cat-file", "-e", f"{c}:{u.file}"],
                                   capture_output=True).returncode == 0
            others = [a for a in owners if a and a != u.by_agent and a.startswith(f"e{u.by_epoch}:")]
            owner = "real" if owners[u.of_agent] else "wrong_agent" if others else "false"
            rows.append({**row, "owner": owner, "by_agent": u.by_agent, "of_agent": u.of_agent,
                         "blamed": dict(owners), "deleted_new_file": not still and u.file not in base})
    Path(__file__).with_name("ownership.json").write_text(json.dumps(rows, indent=1) + "\n")
    tab = defaultdict(Counter)
    for r in rows:
        tab[r["effect"]][r["owner"]] += 1
    for k, v in tab.items():
        print(k, dict(v))
    for r in rows:
        if r["owner"] in ("wrong_agent", "false"):
            print(r["id"], r["effect"], r["relation"], r["file"], r["n_lines"], r["owner"],
                  "by", r["by_agent"], r["blamed"])
    un = [r for r in rows if r["effect"] == "unneeded"]
    d = [r for r in un if r.get("deleted_new_file") and not r["file"].startswith("CHANGES/")]
    print("unneeded: lines", sum(r["n_lines"] for r in un), "| in deleted scratch files:", len(d), "events",
          sum(r["n_lines"] for r in d), "lines", sorted({r["file"] for r in d}))


if __name__ == "__main__":
    main()
