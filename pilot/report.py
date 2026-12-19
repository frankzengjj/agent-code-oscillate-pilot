"""Aggregate every run's metrics.json into a pilot report with the two go/no-go checks."""

from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path

POWER_THRESHOLD = 20  # cross-agent undo events per run


def load(root: Path) -> list[dict]:
    out = []
    for p in sorted(root.rglob("metrics.json")):
        m = json.loads(p.read_text())
        m["_path"] = str(p.parent)
        out.append(m)
    return out


def fmt(x, nd=2):
    if x is None:
        return "–"
    return f"{x:.{nd}f}" if isinstance(x, float) else str(x)


def build(runs: list[dict], threshold: int = POWER_THRESHOLD) -> str:
    lines = ["# Pilot report: C0 (single agent) vs C3 (depth-2 hierarchy)", ""]
    if not runs:
        return "\n".join(lines + ["No runs found."])

    lines += ["| task | cond | seed | status | epochs | agents | max depth | epochs at depth 2 | "
              "edits | undo events | cross-agent undos | of which same epoch | churn lines | "
              "merge conflicts | stages solved | passed by epoch | ANC | cost $ |",
              "|" + "---|" * 18]
    for m in sorted(runs, key=lambda r: (r["task_id"] or "", r["condition"] or "", r["seed"] or 0)):
        lines.append("| " + " | ".join(str(v) for v in [
            m["task_id"], m["condition"], m["seed"], m["status"], m["epochs_run"], m["agents_total"],
            m["max_depth_reached"], m["epochs_reaching_depth2"], m["edits"], m["undo_events"],
            m["cross_agent_undo_events"], m["cross_agent_undo_within_epoch"], m["same_line_churn"],
            m["merge_conflicts"], f"{m.get('stages_solved', '–')}/{m.get('stages', 1)}",
            ",".join(map(str, m["passed_by_epoch"])) or "–",
            fmt(m["anc"]), fmt(m["cost_usd"])]) + " |")

    lines += ["", "## Check 1: do agents really nest to depth 2?", ""]
    c3 = [m for m in runs if m["condition"] == "C3"]
    if c3:
        nested = [m for m in c3 if m["max_depth_reached"] >= 2]
        share_epochs = sum(m["epochs_reaching_depth2"] for m in c3) / max(1, sum(m["epochs_run"] for m in c3))
        ok1 = len(nested) == len(c3)
        lines += [f"- C3 runs that reached depth 2 at least once: **{len(nested)} / {len(c3)}**",
                  f"- Share of C3 epochs that reached depth 2: **{share_epochs:.0%}**",
                  f"- Verdict: **{'PASS' if ok1 else 'FAIL'}**" +
                  ("" if ok1 else " - rerun C3 with spawn_mode=forced (scripted spawning).")]
    else:
        lines.append("- No C3 runs.")

    lines += ["", f"## Check 2: are cross-agent undos frequent enough to measure (>= {threshold} per run)?", ""]
    multi = [m for m in runs if m["condition"] != "C0"]
    for label, group in (("C3", multi), ("C0", [m for m in runs if m["condition"] == "C0"])):
        if group:
            vals = [m["cross_agent_undo_events"] for m in group]
            lines.append(f"- {label}: median {statistics.median(vals)}, range {min(vals)}-{max(vals)} "
                         f"cross-agent undo events per run")
    if multi:
        med = statistics.median(m["cross_agent_undo_events"] for m in multi)
        lines.append(f"- Verdict: **{'PASS' if med >= threshold else 'UNDERPOWERED'}**" +
                     ("" if med >= threshold else
                      " - consider more epochs per run, larger test gaps, or pooling events across repos."))

    total = sum(m["cost_usd"] or 0 for m in runs)
    lines += ["", "## Cost", "",
              f"- Total model spend: **${total:.2f}** over {len(runs)} runs "
              f"(mean ${total / len(runs):.2f} per run)"]
    for cond in sorted({m['condition'] for m in runs}):
        g = [m for m in runs if m["condition"] == cond]
        lines.append(f"- {cond}: mean ${statistics.mean(m['cost_usd'] or 0 for m in g):.2f} per run, "
                     f"mean {statistics.mean(m['epochs_run'] for m in g):.1f} epochs")
    lines += ["", "Undo relations (C3 only): " + json.dumps(
        {k: sum(m["undo_by_relation"].get(k, 0) for m in c3) for k in
         ("self", "sibling", "lineage", "cousin", "cross_epoch")}) if c3 else ""]
    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("root", nargs="?", default="runs")
    ap.add_argument("--out", default="pilot_report.md")
    ap.add_argument("--threshold", type=int, default=POWER_THRESHOLD)
    args = ap.parse_args()
    runs = load(Path(args.root))
    text = build(runs, args.threshold)
    Path(args.out).write_text(text)
    Path(args.out).with_suffix(".json").write_text(json.dumps(runs, indent=1))
    print(text)


if __name__ == "__main__":
    main()
