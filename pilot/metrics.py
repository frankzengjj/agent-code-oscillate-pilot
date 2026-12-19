"""Oscillation and nesting metrics, computed from a run's logs.

Undo events (line level, content based, processed in edit order):
  * delete-undo: an edit removes a line that an earlier in-run edit added.
  * readd-undo:  an edit adds back a line that an earlier in-run edit removed.
Lines are compared after stripping whitespace; trivial lines (blank, brackets,
`pass`, `else:` and the like) are ignored. One event = one (edit, earlier edit)
pair, with the number of lines involved. An event is cross-agent when the two
edits were made by different agent instances.

This is a deliberately simple first detector for the pilot. The main study
should validate it against hand-labelled events (see the proposal).
"""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

TRIVIAL = re.compile(r"^([\[\](){}:,;]*|pass|else:|try:|finally:|return|continue|break|\"\"\"|''')$")
MIN_CHARS = 4


def norm(line: str) -> str | None:
    s = line.strip()
    if len(s) < MIN_CHARS or TRIVIAL.match(s) or s.startswith("#"):
        return None
    return s


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


@dataclass
class UndoEvent:
    kind: str              # delete | readd
    file: str
    by_agent: str
    by_seq: int
    by_epoch: int
    of_agent: str
    of_seq: int
    of_epoch: int
    n_lines: int

    @property
    def cross_agent(self) -> bool:
        return self.by_agent != self.of_agent

    def relation(self, parents: dict[str, str | None]) -> str:
        a, b = self.by_agent, self.of_agent
        if a == b:
            return "self"
        if self.by_epoch != self.of_epoch:
            return "cross_epoch"
        if parents.get(a) is not None and parents.get(a) == parents.get(b):
            return "sibling"

        def ancestors(x):
            out = set()
            while parents.get(x):
                x = parents[x]
                out.add(x)
            return out
        if b in ancestors(a) or a in ancestors(b):
            return "lineage"
        return "cousin"


def detect_undos(edits: list[dict]) -> list[UndoEvent]:
    added_alive: dict[tuple[str, str], list[dict]] = defaultdict(list)
    removed: dict[tuple[str, str], list[dict]] = defaultdict(list)
    grouped: Counter = Counter()
    meta: dict[tuple, dict] = {}

    for e in sorted(edits, key=lambda r: r["seq"]):
        for line in e["removed"]:
            k = norm(line)
            if k is None:
                continue
            key = (e["file"], k)
            if added_alive[key]:
                prior = added_alive[key].pop()
                gk = ("delete", e["file"], e["seq"], prior["seq"])
                grouped[gk] += 1
                meta[gk] = {"by": e, "of": prior}
            removed[key].append(e)
        for line in e["added"]:
            k = norm(line)
            if k is None:
                continue
            key = (e["file"], k)
            if removed[key]:
                prior = removed[key].pop()
                gk = ("readd", e["file"], e["seq"], prior["seq"])
                grouped[gk] += 1
                meta[gk] = {"by": e, "of": prior}
            added_alive[key].append(e)

    events = []
    for gk, n in grouped.items():
        by, of = meta[gk]["by"], meta[gk]["of"]
        events.append(UndoEvent(kind=gk[0], file=gk[1], by_agent=by["agent"], by_seq=by["seq"],
                                by_epoch=by["epoch"], of_agent=of["agent"], of_seq=of["seq"],
                                of_epoch=of["epoch"], n_lines=n))
    return sorted(events, key=lambda ev: ev.by_seq)


def churn(edits: list[dict], window_epochs: int = 3) -> int:
    """Same-line churn: nontrivial lines touched in 2+ edits within `window_epochs` epochs."""
    touches: dict[tuple[str, str], list[int]] = defaultdict(list)
    for e in edits:
        for line in e["added"] + e["removed"]:
            k = norm(line)
            if k is not None:
                touches[(e["file"], k)].append(e["epoch"])
    n = 0
    for eps in touches.values():
        eps.sort()
        if any(eps[i + 1] - eps[i] <= window_epochs for i in range(len(eps) - 1)):
            n += 1
    return n


def anc(p0: int, p_star: int, series: list[int]) -> float | None:
    """SWE-CI average normalized change for one task."""
    if not series:
        return None
    vals = []
    for p in series:
        if p >= p0:
            vals.append((p - p0) / (p_star - p0) if p_star != p0 else 0.0)
        else:
            vals.append((p - p0) / p0 if p0 else 0.0)
    return sum(vals) / len(vals)


def chain_health(stages: list[dict], broken_threshold: float = 0.2) -> dict:
    """Summaries of each stage's health record (see run.stage_start_health)."""
    hs = [st["health"] for st in stages if st.get("health")]
    if not hs:
        return {}
    col = [h["collected_start"] for h in hs if h.get("collected_start") is not None]
    unr = [h["unrunnable_end"] for h in hs if h.get("unrunnable_end") is not None]
    return {
        "chain_collected_start": round(sum(col) / len(col), 3) if col else None,
        "chain_unrunnable_end": round(sum(unr) / len(unr), 3) if unr else None,
        "chain_broken_stages": sum(1 for u in unr if u >= broken_threshold),
        "chain_carried_broken": sum(h.get("carried_broken", 0) for h in hs),
    }


def anc_staged(epochs: list[dict]) -> float | None:
    """ANC for chained runs: each epoch is normalized against the p0 / p* of its own stage."""
    vals = [anc(ep["stage_p0"], ep["stage_p_star"], [ep["n_passed_after"]]) for ep in epochs
            if ep.get("n_passed_after") is not None and ep.get("stage_p_star") is not None]
    return sum(vals) / len(vals) if vals else None


def compute_run_metrics(run_dir: Path, min_lines: int = 1) -> dict:
    logs = run_dir / "logs"
    edits = read_jsonl(logs / "edits.jsonl")
    events_log = read_jsonl(logs / "events.jsonl")
    epochs = read_jsonl(logs / "epochs.jsonl")
    calls = read_jsonl(logs / "llm_calls.jsonl")
    meta = json.loads((run_dir / "run.json").read_text()) if (run_dir / "run.json").exists() else {}

    parents = {e["agent"]: e["parent"] for e in events_log if e["type"] == "agent_start"}
    depths = {e["agent"]: e["depth"] for e in events_log if e["type"] == "agent_start"}
    undos = [u for u in detect_undos(edits) if u.n_lines >= min_lines]
    cross = [u for u in undos if u.cross_agent]
    rel = Counter(u.relation(parents) for u in undos)

    usage = Counter()
    for c in calls:
        for k, v in c.get("usage", {}).items():
            if k != "cost":
                usage[k] += v
    test_series = [ep["n_passed_after"] for ep in epochs if ep.get("n_passed_after") is not None]

    return {
        "task_id": meta.get("settings", {}).get("task_id"),
        "condition": meta.get("settings", {}).get("condition"),
        "seed": meta.get("settings", {}).get("seed"),
        "status": meta.get("status"),
        "epochs_run": len(epochs),
        "agents_total": len(parents),
        "max_depth_reached": max(depths.values(), default=0),
        "epochs_reaching_depth2": sum(1 for ep in epochs if ep.get("max_depth_reached", 0) >= 2),
        "max_effective_depth": max((ep.get("effective_depth", 0) for ep in epochs), default=0),
        "edits": len(edits),
        "undo_events": len(undos),
        "cross_agent_undo_events": len(cross),
        "cross_agent_undo_within_epoch": sum(1 for u in cross if u.by_epoch == u.of_epoch),
        "cross_agent_undo_lines": sum(u.n_lines for u in cross),
        "undo_by_relation": dict(rel),
        "same_line_churn": churn(edits),
        "merge_conflicts": sum(ep.get("merge_conflicts", 0) for ep in epochs),
        "p0": meta.get("p0"),
        "p_star": meta.get("p_star"),
        "passed_by_epoch": test_series,
        "final_gap": epochs[-1].get("gap_after") if epochs else None,
        "anc": (anc_staged(epochs) if len(meta.get("stages", [])) > 1 else
                anc(meta["p0"], meta["p_star"], test_series) if meta.get("p_star") is not None else None),
        "cross_agent_undo_cross_epoch": sum(1 for u in cross if u.by_epoch != u.of_epoch),
        "cross_agent_undos_per_100_edits": round(100 * len(cross) / len(edits), 2) if edits else None,
        "budget_mode": meta.get("settings", {}).get("budget_mode", "cap"),
        "cost_per_epoch": round(sum(c.get("cost_usd", 0) for c in calls) / len(epochs), 4) if epochs else None,
        "turns_per_epoch": round(sum(ep.get("turns", 0) for ep in epochs) / len(epochs), 1) if epochs else None,
        "design_log_entries": sum(1 for e in events_log if e["type"] == "design_log"),
        **chain_health(meta.get("stages", [])),
        "stages": len(meta.get("stages", [])) or 1,
        "stages_solved": sum(1 for st in meta.get("stages", []) if st.get("solved")),
        "stage_by_epoch": [ep.get("stage", 1) for ep in epochs],
        "cost_usd": round(sum(c.get("cost_usd", 0) for c in calls), 3),
        "llm_calls": len(calls),
        "tokens": dict(usage),
    }
