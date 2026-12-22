"""Draw one within-round "unneeded" overwrite per repo x condition cell.

usage: python sample.py <runs/RUN_ID directory from the results branch>
"""
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

SEED = 20261222

cells = defaultdict(list)
for f in sorted((Path(sys.argv[1]) / "replay" / "replay").glob("*.json")):
    _, repo, *_, cond, _ = f.stem.split("__")
    for i, r in enumerate(json.loads(f.read_text())["events"]):
        if r["kind"] == "overwrite" and r["within_round"] and r["test_effect"] == "unneeded":
            cells[repo, cond].append({"id": f"{repo}-{cond}-{i}", "cell": f.stem, "event": i, **{
                k: r[k] for k in ("file", "by_agent", "of_agent", "n_lines", "commit", "before", "agent_final")}})
rng = random.Random(SEED)
out = [{**rng.choice(v), "cell_size": len(v)} for _, v in sorted(cells.items())]
Path(__file__).with_name("sample.json").write_text(json.dumps(out, indent=1) + "\n")
for s in out:
    print(s["id"], s["cell_size"], s["file"], s["by_agent"], "over", s["of_agent"], s["n_lines"])
