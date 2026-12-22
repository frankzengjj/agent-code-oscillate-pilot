"""Oscillation and nesting metrics, computed from a run's logs.

Undo events (line level, content based, processed in edit order):
  * delete-undo: an edit removes a line that an earlier in-run edit added.
  * readd-undo:  an edit adds back a line that an earlier in-run edit removed.
Trivial lines (blank, comments, brackets, `pass`, `else:` and the like) are ignored.
One event = one (edit, earlier edit) pair, with the number of lines involved. An
event is cross-agent when the two edits were made by different agent instances.

Strict mode (the default) counts only changes to what the code says. These are
not undos:
  * moves and reorders: a line removed and added again in the same edit, in the
    same file or another one (its original author keeps it), or removed by one
    agent and put back by the same agent in the same epoch (a move done in two steps);
  * reindents, spacing, quote style and trailing-comma changes: lines are compared
    by their tokens, without whitespace;
  * rewrapping: up to 6 lines replaced by up to 6 lines with the same text once whitespace,
    quote style and dangling commas are ignored (bracket-only lines included);
  * extending a line: a line replaced by one that keeps all its tokens and adds
    some (`f(a)` -> `f(a, retries=3)`). Shrinking it back removes the other agent's
    tokens, so that does count.
  * adding new lines or functions anywhere, including inside an existing block.
Pass the run's git repository as `repo` to have the history, not matching text, decide who
wrote a removed line, and to ignore edits the acting agent's working copy did not hold
(see history.py). Without it, two agents writing the same text in separate copies, or a
line that also exists in the original code, can look like an overwrite.
strict=False is the first pilot detector (whitespace-stripped line text, every
removed line counted), kept to compare old and new counts.

The main study should still validate the detector against hand-labelled events.
"""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

from .history import BASE, History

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


_TOKEN = re.compile(r"[A-Za-z_]\w*|\d[\w.]*|\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'|\S")
REWRAP_MAX = 6                                  # lines on each side, bracket-only lines included
_DANGLING_COMMA = re.compile(r",(?=[)\]}])|,$")


def _quote_norm(toks: list[str]) -> list[str]:
    return [('"' + t[1:-1] + '"') if t[:1] == "'" and len(t) > 1 else t for t in toks]


def tokens(line: str) -> list[str] | None:
    """Tokens of a nontrivial line, with quote style and a trailing comma normalized away."""
    s = norm(line)
    if s is None:
        return None
    toks = _quote_norm(_TOKEN.findall(s))
    if toks and toks[-1] == ",":
        toks = toks[:-1]
    return toks or None


def wrap_key(line: str) -> str | None:
    """Whitespace-free text of any non-blank, non-comment line, used to spot rewraps. Unlike
    tokens() it keeps bracket-only lines and commas, which a rewrap moves between lines."""
    s = line.strip()
    if not s or s.startswith("#"):
        return None
    return "".join(_quote_norm(_TOKEN.findall(s)))


def _events(grouped: Counter, meta: dict) -> list[UndoEvent]:
    events = []
    for gk, n in grouped.items():
        if n <= 0:
            continue
        by, of = meta[gk]["by"], meta[gk]["of"]
        events.append(UndoEvent(kind=gk[0], file=gk[1], by_agent=by["agent"], by_seq=by["seq"],
                                by_epoch=by["epoch"], of_agent=of["agent"], of_seq=of["seq"],
                                of_epoch=of["epoch"], n_lines=n))
    return sorted(events, key=lambda ev: ev.by_seq)


@dataclass
class _Line:
    edit: dict
    file: str
    key: str
    toks: list[str]
    wrap: str = ""
    no: int | None = None       # line number before (removed) or after (added) the edit
    trivial: bool = False       # bracket-only and other trivial lines take part in rewraps only
    done: bool = False


@dataclass
class _Removal:
    edit: dict
    owner: dict | None          # in-run edit that had added the line, if any
    event: tuple | None         # the delete event this removal produced, if any
    used: bool = False


def _commit_groups(edits: list[dict]) -> list[list[dict]]:
    """Edit records of one capture (one commit) form one edit; older logs without a commit
    field fall back to one record per edit."""
    groups: list[list[dict]] = []
    last = object()
    for e in sorted(edits, key=lambda r: r["seq"]):
        c = e.get("commit") or ("seq", e["seq"])
        if groups and c == last:
            groups[-1].append(e)
        else:
            groups.append([e])
        last = c
    return groups


def _strict_pass(edits: list[dict], repo: Path | None = None) -> tuple[list[UndoEvent], list[tuple[str, str, int]]]:
    """Returns the undo events and the lines each edit really changed (for churn)."""
    alive: dict[tuple[str, str], list[dict]] = defaultdict(list)       # (file, key) -> owners
    removed: dict[tuple[str, str], list[_Removal]] = defaultdict(list)
    removed_by_agent: dict[tuple[str, str], list[tuple[str, _Removal]]] = defaultdict(list)
    grouped: Counter = Counter()
    meta: dict[tuple, dict] = {}
    touches: list[tuple[str, str, int]] = []
    history = History(repo, edits) if repo else None

    def take_owner(x: _Line) -> dict | None:
        """The in-run edit that wrote the removed line `x`, if any."""
        by_text = alive[(x.file, x.key)].pop() if alive[(x.file, x.key)] else None
        if history and history.has(x.edit):
            found = history.owner(x.edit, x.no)
            if found is not None:
                return None if found is BASE else found
        return by_text

    def keep_owner(a: _Line, owner: dict | None) -> None:
        """The added line `a` still belongs to `owner` (None: the original code)."""
        if owner:
            alive[(a.file, a.key)].append(owner)
        if history:
            history.keep_owner(a.edit, a.no, owner or BASE)

    def event(kind: str, file: str, by: dict, of: dict) -> tuple:
        gk = (kind, file, by["seq"], of["seq"])
        grouped[gk] += 1
        meta[gk] = {"by": by, "of": of}
        return gk

    for group in _commit_groups(edits):
        rem_all, add_all = [], []
        for e in group:
            for side, out in (("removed", rem_all), ("added", add_all)):
                numbers = history.line_numbers(e, side) if history else [None] * len(e[side])
                for line, no in zip(e[side], numbers):
                    w = wrap_key(line)
                    if w is None:
                        continue
                    t = tokens(line)
                    out.append(_Line(e, e["file"], "".join(t) if t else "", t or [], w, no, trivial=not t))
        rem = [x for x in rem_all if not x.trivial]
        add = [x for x in add_all if not x.trivial]
        agent, epoch = group[0]["agent"], group[0]["epoch"]

        # 1. moves, reorders, reindents, reformatting: same tokens removed and added in this edit
        for same_file in (True, False):
            for r in rem:
                if r.done:
                    continue
                for a in add:
                    if not a.done and a.key == r.key and (a.file == r.file) == same_file:
                        r.done = a.done = True
                        keep_owner(a, take_owner(r))
                        break

        # 2. rewrapping: a few lines replaced by a few lines with the same text once whitespace,
        #    quote style and dangling commas are ignored (bracket-only lines count here)
        def joined(lines: list[_Line]) -> str:
            return _DANGLING_COMMA.sub("", "".join(x.wrap for x in lines))

        for f in {x.file for x in rem}:
            R = [x for x in rem_all if x.file == f and not x.done]
            A = [x for x in add_all if x.file == f and not x.done]
            for lr in range(1, REWRAP_MAX + 1):
                for la in range(1, REWRAP_MAX + 1):
                    if lr == la == 1:
                        continue
                    for i in range(len(R) - lr + 1):
                        rw = R[i:i + lr]
                        if any(x.done for x in rw) or all(x.trivial for x in rw):
                            continue
                        key = joined(rw)
                        for j in range(len(A) - la + 1):
                            aw = A[j:j + la]
                            if not any(x.done for x in aw) and joined(aw) == key:
                                owners = [o for o in (take_owner(x) for x in rw if not x.trivial) if o]
                                for x in rw + aw:
                                    x.done = True
                                for x in aw:
                                    if not x.trivial:
                                        keep_owner(x, owners[0] if owners else None)
                                break

        # 3. lines put back: by the agent that removed them in the same epoch (a move done in
        #    two steps), or later or by someone else (an undo)
        for a in add:
            if a.done:
                continue
            own = [(f, r) for f, r in removed_by_agent[(agent, a.key)]
                   if not r.used and r.edit["epoch"] == epoch]
            if own:
                f, r = own[-1]
                r.used = a.done = True
                if r.event:
                    grouped[r.event] -= 1
                keep_owner(a, r.owner)
                continue
            earlier = [r for r in removed[(a.file, a.key)]
                       if not r.used and (history is None or history.sees(a.edit, r.edit))]
            if earlier:
                r = earlier[-1]
                r.used = True
                event("readd", a.file, a.edit, r.edit)
                a.done = True
                alive[(a.file, a.key)].append(a.edit)
                touches.append((a.file, a.key, epoch))

        # 4. extensions: a line replaced by one that keeps all its tokens and adds some
        for r in rem:
            if r.done:
                continue
            need = Counter(r.toks)
            for a in add:
                if not a.done and a.file == r.file and len(a.toks) > len(r.toks) and not (need - Counter(a.toks)):
                    r.done = a.done = True
                    if alive[(r.file, r.key)]:
                        alive[(r.file, r.key)].pop()
                    alive[(a.file, a.key)].append(a.edit)
                    touches += [(r.file, r.key, epoch), (a.file, a.key, epoch)]
                    break

        # 5. what is left really changed
        for r in rem:
            if r.done:
                continue
            owner = take_owner(r)
            gk = event("delete", r.file, r.edit, owner) if owner else None
            rec = _Removal(r.edit, owner, gk)
            removed[(r.file, r.key)].append(rec)
            removed_by_agent[(agent, r.key)].append((r.file, rec))
            touches.append((r.file, r.key, epoch))
        for a in add:
            if not a.done:
                alive[(a.file, a.key)].append(a.edit)
                touches.append((a.file, a.key, epoch))
    return _events(grouped, meta), touches


def detect_undos(edits: list[dict], strict: bool = True, repo: Path | None = None) -> list[UndoEvent]:
    return _strict_pass(edits, repo)[0] if strict else _detect_undos_legacy(edits)


def _detect_undos_legacy(edits: list[dict]) -> list[UndoEvent]:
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

    return _events(grouped, meta)


def churn(edits: list[dict], window_epochs: int = 3, strict: bool = True) -> int:
    """Same-line churn: nontrivial lines touched in 2+ edits within `window_epochs` epochs.
    In strict mode moves, reindents and reformatting do not count as touches."""
    touches: dict[tuple[str, str], list[int]] = defaultdict(list)
    if strict:
        for f, k, ep in _strict_pass(edits)[1]:
            touches[(f, k)].append(ep)
    else:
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


def after_pass(epochs: list[dict]) -> dict:
    """Spend after the first copy passed the round's required tests, over solved rounds where
    that moment is known (runs from before the harness logged it have none)."""
    solved = [ep for ep in epochs if ep.get("gap_after") == 0]
    known = [ep for ep in solved if ep.get("first_pass")]
    if not known:
        return {}
    usd, after = sum(ep["cost_usd"] for ep in known), sum(ep["usd_after_pass"] for ep in known)
    return {
        "rounds_solved": len(solved), "rounds_with_first_pass": len(known),
        "rounds_passed_then_lost": sum(1 for ep in epochs if ep.get("first_pass") and ep.get("gap_after")),
        "usd_after_pass_per_solved_round": round(after / len(known), 5),
        "share_after_pass": round(after / usd, 3) if usd else None,
        "agents_per_round": round(sum(ep["n_agents"] for ep in epochs) / len(epochs), 2),
    }


def _run_repo(run_dir: Path, tmp: Path) -> Path | None:
    """The run's git repository: the live one, or a clone of the saved bundle."""
    if (run_dir / "store.git").exists():
        return run_dir / "store.git"
    if (run_dir / "wt" / "main" / ".git").exists():
        return run_dir / "wt" / "main"
    if (run_dir / "history.bundle").exists():
        p = subprocess.run(["git", "clone", "-q", "--mirror", str(run_dir / "history.bundle"), str(tmp / "h.git")],
                           capture_output=True)
        return tmp / "h.git" if p.returncode == 0 else None
    return None


def compute_run_metrics(run_dir: Path, min_lines: int = 1) -> dict:
    logs = run_dir / "logs"
    edits = read_jsonl(logs / "edits.jsonl")
    events_log = read_jsonl(logs / "events.jsonl")
    epochs = read_jsonl(logs / "epochs.jsonl")
    calls = read_jsonl(logs / "llm_calls.jsonl")
    meta = json.loads((run_dir / "run.json").read_text()) if (run_dir / "run.json").exists() else {}

    parents = {e["agent"]: e["parent"] for e in events_log if e["type"] == "agent_start"}
    depths = {e["agent"]: e["depth"] for e in events_log if e["type"] == "agent_start"}
    with tempfile.TemporaryDirectory() as tmp:
        repo = _run_repo(run_dir, Path(tmp))
        undos = [u for u in detect_undos(edits, repo=repo) if u.n_lines >= min_lines]
    cross = [u for u in undos if u.cross_agent]
    rel = Counter(u.relation(parents) for u in undos)

    usage = Counter()
    for c in calls:
        for k, v in c.get("usage", {}).items():
            if k != "cost":
                usage[k] += v
    test_series = [ep["n_passed_after"] for ep in epochs if ep.get("n_passed_after") is not None]
    cost = sum(c.get("cost_usd", 0) for c in calls)
    solved = (sum(1 for st in meta["stages"] if st.get("solved")) if meta.get("stages")
              else int(bool(epochs) and epochs[-1].get("gap_after") == 0))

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
        "undo_detector": "strict+history" if repo else "strict",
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
        "cost_usd": round(cost, 3),
        "spend_per_solved_stage": round(cost / solved, 4) if solved else None,
        **after_pass(epochs),
        "llm_calls": len(calls),
        "tokens": dict(usage),
    }
