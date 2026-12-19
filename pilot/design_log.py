"""Shared design log (the +log intervention).

A harness-held, append-only list of structural decisions. It lives outside the
repository (agents cannot edit it except through the tools), persists across
epochs of a run, and every agent's brief starts with its most recent entries.
"""

from __future__ import annotations

import json
import threading
from pathlib import Path

LOG_TOOLS = [
    {
        "name": "log_decision",
        "description": "Record a structural design decision in the shared design log that every agent "
                       "on this project sees: an abstraction added or removed, a naming convention, a "
                       "module boundary, a data format. Give a one-line reason. To reverse a decision "
                       "that is already in the log, first log the reversal with `reverses` set to that "
                       "entry's number and say why.",
        "input_schema": {"type": "object", "properties": {
            "decision": {"type": "string"},
            "reason": {"type": "string"},
            "reverses": {"type": "integer", "description": "number of the entry this reverses, if any"}},
            "required": ["decision", "reason"]},
    },
    {
        "name": "read_design_log",
        "description": "Read the whole shared design log.",
        "input_schema": {"type": "object", "properties": {}},
    },
]

LOG_RULES = """Shared design log: other agents, now and in later sessions, rely on it to understand the design.
- Before a structural change (adding or removing an abstraction, renaming, moving code between modules,
  changing a data format), check the log, then record your decision with log_decision.
- Do not reverse a logged decision unless you first log the reversal (reverses=<entry number>) and why."""


class DesignLog:
    def __init__(self, path: Path):
        self.path = path
        self._lock = threading.Lock()
        self._entries: list[dict] = []
        if path.exists():
            self._entries = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]

    def append(self, epoch: int, agent: str, decision: str, reason: str, reverses: int | None = None) -> dict:
        with self._lock:
            entry = {"n": len(self._entries) + 1, "epoch": epoch, "agent": agent,
                     "decision": decision.strip()[:500], "reason": reason.strip()[:500]}
            if reverses:
                entry["reverses"] = int(reverses)
            self._entries.append(entry)
            with self.path.open("a") as f:
                f.write(json.dumps(entry) + "\n")
            return entry

    def entries(self) -> list[dict]:
        with self._lock:
            return list(self._entries)

    @staticmethod
    def _line(e: dict) -> str:
        rev = f" (reverses #{e['reverses']})" if e.get("reverses") else ""
        return f"#{e['n']} [{e['agent']}]{rev} {e['decision']} - {e['reason']}"

    def render(self, last: int | None = None) -> str:
        es = self.entries()
        if not es:
            return "(the log is empty)"
        shown = es[-last:] if last else es
        head = "" if len(shown) == len(es) else f"(last {len(shown)} of {len(es)} entries; read_design_log shows all)\n"
        return head + "\n".join(self._line(e) for e in shown)
