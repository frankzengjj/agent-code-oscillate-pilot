"""Recount undos in saved runs with the history-backed detector, next to the old counts.

No model calls and no test runs: test effects are taken from the saved replay, which labels
each overwriting commit. An overwrite in a commit the replay never tested is "unlabelled".

usage: python recount.py <runs directory> <work dir for clones> <run id>...
Writes recount.json next to this file.
"""
import json
import subprocess
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from pilot import metrics  # noqa: E402
from pilot.metrics import detect_undos, read_jsonl  # noqa: E402
from pilot.replay import wasted_spend  # noqa: E402


def count(events, parents, by_seq, label):
    out = {s: Counter() for s in ("within", "cross")}
    rows = []
    for u in events:
        scope = "within" if u.by_epoch == u.of_epoch else "cross"
        c = out[scope]
        if u.kind == "readd":
            c["reverts"] += 1
            effect = None
        else:
            effect = label.get(by_seq[u.by_seq]["commit"], "unlabelled")
            c["overwrites"] += 1
            c[effect] += 1
        c["rel_" + u.relation(parents)] += 1
        rows.append({"kind": "overwrite" if effect else "revert", "within_round": scope == "within",
                     "file": u.file, "by_agent": u.by_agent, "of_agent": u.of_agent, "n_lines": u.n_lines,
                     "by_seq": u.by_seq, "of_seq": u.of_seq, "test_effect": effect})
    return out, rows


def cell(args):
    src, replay, work = args
    repo = work / src.parents[2].name / src.name
    if not repo.exists():
        repo.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "clone", "-q", "--mirror", str(src / "history.bundle"), str(repo)], check=True)
    edits = read_jsonl(src / "logs" / "edits.jsonl")
    log = read_jsonl(src / "logs" / "events.jsonl")
    parents = {e["agent"]: e["parent"] for e in log if e["type"] == "agent_start"}
    costs = {e["agent"]: e.get("cost_usd", 0.0) for e in log if e["type"] == "agent_end"}
    by_seq = {e["seq"]: e for e in edits}
    label = {}
    if replay.exists():
        label = {r["commit"]: r["test_effect"] for r in json.loads(replay.read_text())["events"] if r.get("commit")}
    made = []

    class Traced(metrics.History):
        def __init__(self, *a):
            super().__init__(*a)
            made.append(self)
    metrics.History = Traced
    res = {"run": src.parents[2].name, "cell": src.name, "repo": src.name.split("__")[1],
           "cond": src.name.rsplit("__", 2)[1], "replayed": replay.exists()}
    for name, kw in (("old", {}), ("new", {"repo": repo})):
        ev = [u for u in detect_undos(edits, **kw) if u.cross_agent]
        c, rows = count(ev, parents, by_seq, label)
        sp = wasted_spend(rows, edits, costs, None)
        res[name] = {"within": c["within"], "cross": c["cross"], "wasted_usd_within": sp["wasted_usd_within_round"],
                     "wasted_usd_all": sp["wasted_usd_all"], "events": rows}
    res["usd"] = round(sum(costs.values()), 4)
    res["lines"] = dict(made[0].stats)
    res["missing_commits"] = len({e["commit"] for e in edits if not made[0].has(e)})
    return res


def main():
    runs, work = Path(sys.argv[1]), Path(sys.argv[2])
    jobs = [(p, runs / rid / "replay" / "replay" / f"{p.name}.json", work) for rid in sys.argv[3:]
            for p in sorted((runs / rid / "all-runs").glob("*/*")) if (p / "logs" / "edits.jsonl").exists()]
    with ProcessPoolExecutor() as pool:
        rows = list(pool.map(cell, jobs))
    slim = [{**r, **{v: {k: x for k, x in r[v].items() if k != "events"} for v in ("old", "new")}} for r in rows]
    Path(__file__).with_name("recount.json").write_text(json.dumps(slim, indent=1) + "\n")
    keys = ["overwrites", "unneeded", "needed", "breaking", "unknown", "unlabelled", "reverts"]
    for rid in sys.argv[3:]:
        sel = [r for r in rows if r["run"] == rid]
        print(f"\n== {rid}: {len(sel)} cells, {sum(not r['replayed'] for r in sel)} not replayed; missing commits "
              f"{sum(r['missing_commits'] for r in sel)}; lines", dict(sum((Counter(r["lines"]) for r in sel), Counter())))
        for scope in ("within", "cross"):
            for k in keys + ["rel_lineage", "rel_sibling", "rel_cousin"]:
                a, b = (sum(r[v][scope].get(k, 0) for r in sel) for v in ("old", "new"))
                if a or b:
                    print(f"{scope:7}{k:12}{a:5} -> {b}")
        for k in ("wasted_usd_within", "wasted_usd_all"):
            print(k, *(round(sum(r[v][k] for r in sel), 3) for v in ("old", "new")), "of", round(sum(r["usd"] for r in sel), 2))


if __name__ == "__main__":
    main()
