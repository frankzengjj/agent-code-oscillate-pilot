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
    conds = ", ".join(sorted({m["condition"] or "?" for m in runs})) if runs else ""
    lines = [f"# Pilot report: {conds}", ""]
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

    lines += ["", "## Check 1: do agents really nest to the condition's depth?", ""]
    # a +pick tree chooses its own depth, so there is no target to reach
    multi = [m for m in runs if not (m["condition"] or "").startswith("C0") and "+pick" not in (m["condition"] or "")]
    if multi:
        ok = [m for m in multi if m["max_depth_reached"] >= _depth(m["condition"])]
        lines += [f"- Multi-agent runs that reached their condition's depth: **{len(ok)} / {len(multi)}**"]
        for cond in sorted({m["condition"] for m in multi}):
            g = [m for m in multi if m["condition"] == cond]
            ep = sum(m["epochs_run"] for m in g)
            lines.append(f"  - {cond}: target depth {_depth(cond)}, reached in "
                         f"{sum(1 for m in g if m['max_depth_reached'] >= _depth(cond))}/{len(g)} runs; "
                         f"mean agents per epoch {sum(m['agents_total'] for m in g) / max(1, ep):.1f}")
        lines.append(f"- Verdict: **{'PASS' if len(ok) == len(multi) else 'FAIL'}**")
    else:
        lines.append("- No multi-agent runs.")

    timed = [m for m in runs if m.get("rounds_with_first_pass")]
    if timed:
        lines += ["", "## Spend after the code first passed", "",
                  "Solved rounds only. \"After\" is what the round spent once some agent's copy passed every "
                  "required test and broke none that passed before.", "",
                  "| task | cond | seed | rounds solved | with a known first pass | passed, then lost | "
                  "$ after, per round | share after | agents per round | $ per solved stage |", "|" + "---|" * 10]
        for m in sorted(timed, key=lambda r: (r["task_id"] or "", r["condition"] or "", r["seed"] or 0)):
            lines.append("| " + " | ".join(str(v) for v in [
                m["task_id"], m["condition"], m["seed"], m["rounds_solved"], m["rounds_with_first_pass"],
                m["rounds_passed_then_lost"], fmt(m["usd_after_pass_per_solved_round"], 4),
                fmt(m["share_after_pass"]), fmt(m["agents_per_round"], 1),
                fmt(m.get("spend_per_solved_stage"), 4)]) + " |")

    lines += ["", f"## Check 2: are cross-agent undos frequent enough to measure (>= {threshold} per run)?", ""]
    for cond in sorted({m["condition"] for m in runs}):
        g = [m for m in runs if m["condition"] == cond]
        vals = [m["cross_agent_undo_events"] for m in g]
        within = [m["cross_agent_undo_within_epoch"] for m in g]
        lines.append(f"- {cond}: median {statistics.median(vals)} (range {min(vals)}-{max(vals)}) per run; "
                     f"within one epoch median {statistics.median(within)}")
    if multi:
        med = statistics.median(m["cross_agent_undo_events"] for m in multi)
        lines.append(f"- Verdict: **{'PASS' if med >= threshold else 'UNDERPOWERED'}**" +
                     ("" if med >= threshold else
                      " - consider more epochs per run, larger test gaps, or pooling events across repos."))

    lines += ["", "## Spend matching", "",
              "Mean model spend per epoch, each run's total spend relative to the C0 run of the same "
              "task and seed (1.00 = matched), and spend per solved stage (the share of it wasted on "
              "unneeded rework comes from the test replay).", ""]
    c0 = {(m["task_id"], m["seed"]): m for m in runs if m["condition"] == "C0"}
    lines += ["| condition | budget mode | runs | mean epochs | $ per epoch | turns per epoch | "
              "spend vs C0 (median) | per-epoch spend vs C0 (median) | $ per solved stage (median) |",
              "|" + "---|" * 9]
    for cond in sorted({m["condition"] for m in runs}):
        g = [m for m in runs if m["condition"] == cond]
        ratios, ep_ratios = [], []
        for m in g:
            base = c0.get((m["task_id"], m["seed"]))
            if base and base.get("cost_usd"):
                ratios.append((m["cost_usd"] or 0) / base["cost_usd"])
                if base.get("cost_per_epoch") and m.get("cost_per_epoch") is not None:
                    ep_ratios.append(m["cost_per_epoch"] / base["cost_per_epoch"])
        lines.append("| " + " | ".join([
            cond, ",".join(sorted({m.get("budget_mode", "cap") for m in g})), str(len(g)),
            f"{statistics.mean(m['epochs_run'] for m in g):.1f}",
            fmt(_mean(m.get("cost_per_epoch") for m in g), 3), fmt(_mean(m.get("turns_per_epoch") for m in g), 0),
            fmt(statistics.median(ratios)) if ratios else "–",
            fmt(statistics.median(ep_ratios)) if ep_ratios else "–",
            _median_fmt([m.get("spend_per_solved_stage") for m in g], 3)]) + " |")

    if any("chain_collected_start" in m for m in runs):
        lines += ["", "## Chain health", "",
                  "Do each stage's tests still apply to the code the agents wrote? `collected` = share of a "
                  "stage's tests that pytest could even collect when the stage began; `unrunnable at end` = "
                  "share still not collected or erroring when it ended; broken stages = stages where that "
                  "share was 20% or more; carried-over broken = tests that passed at the end of one stage and "
                  "failed once the next stage's version of the tests arrived.", "",
                  "| task | cond | seed | collected at start | unrunnable at end | broken stages | "
                  "carried-over broken |", "|" + "---|" * 7]
        for m in sorted(runs, key=lambda r: (r["task_id"] or "", r["condition"] or "", r["seed"] or 0)):
            if "chain_collected_start" in m:
                lines.append("| " + " | ".join(str(v) for v in [
                    m["task_id"], m["condition"], m["seed"], fmt(m["chain_collected_start"]),
                    fmt(m["chain_unrunnable_end"]), m["chain_broken_stages"], m["chain_carried_broken"]]) + " |")

    total = sum(m["cost_usd"] or 0 for m in runs)
    lines += ["", "## Cost", "",
              f"- Total model spend: **${total:.2f}** over {len(runs)} runs "
              f"(mean ${total / len(runs):.2f} per run)"]
    for cond in sorted({m['condition'] for m in runs}):
        g = [m for m in runs if m["condition"] == cond]
        lines.append(f"- {cond}: mean ${statistics.mean(m['cost_usd'] or 0 for m in g):.2f} per run, "
                     f"mean {statistics.mean(m['epochs_run'] for m in g):.1f} epochs")
    rel = ("self", "sibling", "lineage", "cousin", "cross_epoch")
    lines += ["", "Undo relations by condition:"]
    for cond in sorted({m['condition'] for m in multi}):
        g = [m for m in multi if m["condition"] == cond]
        lines.append(f"- {cond}: " + json.dumps({k: sum(m["undo_by_relation"].get(k, 0) for m in g) for k in rel}))
    return "\n".join(lines) + "\n"


def _depth(cond: str | None) -> int:
    from .config import parse_condition
    try:
        return parse_condition(cond or "C0")[0].max_depth
    except ValueError:
        return 0


def _median_fmt(vals, nd=2) -> str:
    vals = [v for v in vals if v is not None]
    return fmt(statistics.median(vals), nd) if vals else "–"


def _mean(vals):
    vals = [v for v in vals if v is not None]
    return statistics.mean(vals) if vals else None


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
