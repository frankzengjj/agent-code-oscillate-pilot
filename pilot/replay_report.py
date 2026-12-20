"""Table of a test replay (pilot.replay outputs): undo tiers per run and medians per condition."""

from __future__ import annotations

import argparse
import json
import statistics
from collections import defaultdict
from pathlib import Path

TIERS = [("reverts", "reverts (1)"), ("overwrite_breaking", "breaking (2)"),
         ("overwrite_needed", "needed"), ("overwrite_unneeded", "unneeded (3)"),
         ("overwrite_unknown", "unknown"), ("overwrites", "all overwrites (4)"),
         ("edit_level_breaking", "breaking, edit-level")]


def load(dir_: Path) -> list[dict]:
    rows = []
    for p in sorted(dir_.glob("*.json")):
        task, cond, seed = p.stem.rsplit("__", 2)
        rows.append({"repo": task.split("__")[1], "cond": cond, "seed": seed,
                     **json.loads(p.read_text())})
    return rows


def render(rows: list[dict]) -> str:
    out = ["# Undo tiers from the test replay", "",
           "Strict detector (moves, reformatting, rewraps and extensions excluded). Overwrites are split "
           "by the tests: B = code before the edit, A = the overwriting agent's finished code for the round; "
           "breaking = a test passing at B fails at A, needed = none broke and some were fixed, "
           "unneeded = no test changed. Edit-level uses the code right after the edit instead of A.", ""]
    for scope in ("within_round", "cross_round"):
        out += [f"## {scope.replace('_', '-')}", "",
                "| repo | cond | seed | " + " | ".join(t[1] for t in TIERS) + " |",
                "|---|---|---|" + "---|" * len(TIERS)]
        by_cond = defaultdict(lambda: defaultdict(list))
        for r in rows:
            s = r["summary"][scope]
            out.append(f"| {r['repo']} | {r['cond']} | {r['seed']} | " +
                       " | ".join(str(s.get(k, 0)) for k, _ in TIERS) + " |")
            for k, _ in TIERS:
                by_cond[r["cond"]][k].append(s.get(k, 0))
        for cond, vals in sorted(by_cond.items()):
            out.append(f"| **median** | **{cond}** | | " +
                       " | ".join(f"{statistics.median(vals[k]):g}" for k, _ in TIERS) + " |")
        out.append("")
    return "\n".join(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--out", default="replay_report.md")
    args = ap.parse_args()
    rows = load(Path(args.dir))
    text = render(rows)
    Path(args.out).write_text(text)
    Path(args.out).with_suffix(".json").write_text(json.dumps(
        [{k: r[k] for k in ("repo", "cond", "seed", "summary")} for r in rows], indent=1))
    print(text)


if __name__ == "__main__":
    main()
