"""The agent loop and the spawning tree.

Each agent is a manual tool-use loop over the Messages API. An agent whose depth
is below the condition's max depth also gets `spawn_agents`. A spawned agent sees
only the instructions its parent wrote, never the parent's conversation; that
split of design context is the mechanism the study tests. The +sib flag adds the
parent's task and the siblings' assignments to each brief; +log adds a shared
design log.

After every change (and every merge) the harness tests the changed copy until one passes the
round's required tests (`check`), and logs that moment. Only the +stop flag acts on it.

Agent quota: the root may create max_agents - 1 descendants. A spawning agent with
L levels below it and quota q may start k = min(max_children, q // L) children
(at least 1), and splits its leftover quota evenly among them. So in forced mode
every multi-agent condition builds a tree of exactly max_agents agents: C1/C2 1+6,
C3 1+3+3, C4 1+2+2+2, whatever order parallel children happen to run in.
"""

from __future__ import annotations

import contextlib
import json
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from .config import RunSettings
from .design_log import LOG_RULES, LOG_TOOLS, DesignLog
from .llm import LLM, Budget, block_to_dict
from .sandbox import Sandbox
from .workspace import Workspace

BASE_TOOLS = [
    {
        "name": "bash",
        "description": "Run a bash command in the repository root (your working copy). Use it to "
                       "explore, grep and run tests. Output is truncated to about 12k characters.",
        "input_schema": {"type": "object", "properties": {"command": {"type": "string"}},
                         "required": ["command"]},
    },
    {
        "name": "read_file",
        "description": "Read a text file relative to the repository root, optionally a 1-based line range.",
        "input_schema": {"type": "object", "properties": {
            "path": {"type": "string"},
            "start_line": {"type": "integer"},
            "end_line": {"type": "integer"}}, "required": ["path"]},
    },
    {
        "name": "write_file",
        "description": "Create or overwrite a file relative to the repository root.",
        "input_schema": {"type": "object", "properties": {
            "path": {"type": "string"}, "content": {"type": "string"}},
            "required": ["path", "content"]},
    },
    {
        "name": "edit_file",
        "description": "Replace one exact, unique occurrence of old_str with new_str in a file.",
        "input_schema": {"type": "object", "properties": {
            "path": {"type": "string"}, "old_str": {"type": "string"}, "new_str": {"type": "string"}},
            "required": ["path", "old_str", "new_str"]},
    },
]

SPAWN_TOOL = {
    "name": "spawn_agents",
    "description": "Delegate subtasks to new sub-agents that run in parallel. Each sub-agent gets only "
                   "the instructions you write here (not this conversation), works in its own copy of "
                   "the repository, and its changes are merged back into yours when it finishes. "
                   "Returns each sub-agent's final report and the merge result.",
    "input_schema": {"type": "object", "properties": {
        "subtasks": {"type": "array", "items": {"type": "object", "properties": {
            "title": {"type": "string"},
            "instructions": {"type": "string"}}, "required": ["title", "instructions"]}}},
        "required": ["subtasks"]},
}

SYSTEM_TEMPLATE = """You are a software engineering agent maintaining a Python repository.
Your agent id: AGENT_ID={agent_id}
Repository root (your working copy): {cwd}
Run tests with: PYTHONPATH=src:. python -m pytest tests -q
Rules:
- Do not modify anything under tests/. Changes there are reverted automatically.
- Make focused, high-quality changes that keep the code easy to change later.
- When you are done, reply with a short report of what you changed and why. Do not call tools in that final reply.
{delegation}"""

DELEGATION_NATURAL = """Delegation: you may use spawn_agents to hand subtasks to sub-agents when that helps.
{sub_note} You can start at most {k} sub-agent(s), in one spawn_agents call."""

DELEGATION_FORCED = """Delegation is required for this run: before editing code yourself, split the work into
{k} subtask(s) and hand them out with one spawn_agents call. {sub_note}
After they report back, check the merged result and fix what is left."""

DELEGATION_PICK = """Delegation is required for this run: before editing code yourself, hand out subtasks
with one spawn_agents call. You choose how many sub-agents to start, from 1 to {k}. {sub_note}
After they report back, check the merged result and fix what is left."""

SIBLING_CONTEXT = """

--- Team context (shared with every sub-agent in this round) ---
Your parent agent's own task:
{parent_task}

All subtasks handed out in this round:
{assignments}{reports}"""


FORCED_NUDGE = ("[harness] Delegation is required in this run. Call spawn_agents now with 2 or more "
                "subtasks; you cannot edit files or finish until you have delegated.")
PICK_NUDGE = ("[harness] Delegation is required in this run. Call spawn_agents now with 1 or more "
              "subtasks; you cannot edit files or finish until you have delegated.")
FORCED_AFTER_TURNS = 6   # forced mode: start reminding after this many turns without spawning


@dataclass
class AgentNode:
    id: str
    parent: str | None
    depth: int
    epoch: int
    wt: Path
    task_title: str
    turns: int = 0
    tool_calls: int = 0
    edits: int = 0
    spawned: list[str] = field(default_factory=list)
    cost_usd: float = 0.0
    end_reason: str = ""
    final_report: str = ""
    quota: int = 0            # descendants this agent may still create
    task_text: str = ""
    sandbox: Any = None       # this agent's own sandbox, while it runs


class EpochTree:
    """Runs one epoch: a root agent and everything it spawns."""

    def __init__(self, settings: RunSettings, ws: Workspace, sandbox: Sandbox, llm: LLM, epoch: int,
                 traj_dir: Path, budget: tuple[float, int] | None = None,
                 design_log: DesignLog | None = None,
                 check: Callable[[str], bool] | None = None):
        self.s = settings
        self.cond = settings.cond
        self.ws = ws
        self.sandbox = sandbox
        self.llm = llm
        self.epoch = epoch
        usd, turns = budget or (settings.epoch_budget_usd, settings.max_turns_per_epoch)
        self.budget = Budget(usd, turns)
        self.design_log = design_log if settings.design_log else None
        self.traj_dir = traj_dir
        self.nodes: dict[str, AgentNode] = {}
        self._lock = threading.Lock()
        self._claimed = 1                 # agents started or about to start, root included
        # Agents that share one working copy change it one tool call at a time, and each change
        # is committed under its agent before the next starts, so every edit keeps its author.
        self._wt_lock = threading.RLock() if not self.cond.isolated_worktrees else None
        self.merge_results: list[dict] = []
        self.check = check            # published commit -> does it pass this round's required tests?
        self._check_lock = threading.Lock()
        self._checked: set[str] = set()   # trees already tested this round
        self.first_pass: dict | None = None
        self.stop = threading.Event()     # +stop: set once a copy passes
        if check is not None:
            self._checked.add(ws.tree(ws.publish(ws.main)))   # the round's starting code fails

    # ---------------- public ----------------
    def run(self, root_task: str) -> AgentNode:
        root = self._new_node(f"e{self.epoch}:r", None, 0, self.ws.main, "root")
        root.quota = self.cond.max_agents - 1 if self.cond.max_depth > 0 else 0
        self._run_agent(root, root_task)
        if self.stop.is_set():
            self.ws.adopt(self.first_pass["commit"])
        return root

    def summary(self) -> dict:
        nodes = list(self.nodes.values())
        working = [n for n in nodes if n.edits > 0 or n.spawned]
        return {
            "epoch": self.epoch,
            "n_agents": len(nodes),
            "max_depth_reached": max(n.depth for n in nodes),
            "effective_depth": max((n.depth for n in working), default=0),
            "cost_usd": round(self.budget.spent_usd, 4),
            "turns": self.budget.turns,
            "budget_usd": round(self.budget.limit_usd, 4),
            "budget_turns": self.budget.limit_turns,
            "budget_exhausted": self.budget.exhausted,
            "merges": len(self.merge_results),
            "merge_conflicts": sum(1 for m in self.merge_results if not m["ok"]),
            "states_checked": max(0, len(self._checked) - 1),
            "first_pass": self.first_pass,
            "stopped": self.stop.is_set(),
        }

    # ---------------- internals ----------------
    def _test_state(self, node: AgentNode, wt: Path) -> None:
        """Test the copy's current commit, unless a copy already passed this round."""
        if self.check is None or self.first_pass is not None:
            return
        with self._changing_files():
            sha = self.ws.publish(wt)
        usd, turns = self.budget.spent_usd, self.budget.turns   # what the round had spent by this change
        with self._check_lock:
            tree = self.ws.tree(sha)
            if self.first_pass is not None or tree in self._checked:
                return
            self._checked.add(tree)
            try:
                passed = self.check(sha)
            except Exception as e:   # a failed check must not end the agent
                self.ws.log_event(type="check_error", epoch=self.epoch, commit=sha, error=repr(e)[:300])
                return
            if not passed:
                return
            self.first_pass = {"agent": node.id, "commit": sha, "usd": round(usd, 6), "turns": turns,
                               "usd_when_known": round(self.budget.spent_usd, 6)}
            self.ws.log_event(type="first_pass", epoch=self.epoch, **self.first_pass)
            if self.s.stop_rule:
                self.stop.set()

    def _changing_files(self):
        return self._wt_lock if self._wt_lock is not None else contextlib.nullcontext()

    def _new_node(self, node_id: str, parent: str | None, depth: int, wt: Path, title: str) -> AgentNode:
        node = AgentNode(id=node_id, parent=parent, depth=depth, epoch=self.epoch, wt=wt, task_title=title)
        with self._lock:
            self.nodes[node_id] = node
        self.ws.log_event(type="agent_start", agent=node_id, parent=parent, depth=depth,
                          epoch=self.epoch, title=title)
        return node

    def _allowed_children(self, node: AgentNode) -> int:
        levels_left = self.cond.max_depth - node.depth
        if self.s.pick_size:
            if levels_left <= 0 or node.spawned:
                return 0
            return max(0, min(self.cond.max_agents - 1, self.cond.max_agents - len(self.nodes)))
        if levels_left <= 0 or node.quota <= 0 or node.spawned:
            return 0
        return min(self.cond.max_children, max(1, node.quota // levels_left))

    def _system(self, node: AgentNode) -> str:
        levels_left = self.cond.max_depth - node.depth
        k = self._allowed_children(node)
        delegation = ""
        if k > 0:
            if self.s.pick_size:
                tmpl = DELEGATION_PICK if node.depth == 0 else DELEGATION_NATURAL
            else:
                tmpl = DELEGATION_FORCED if self.s.spawn_mode == "forced" else DELEGATION_NATURAL
            sub = levels_left - 1
            sub_note = (f"Your sub-agents can delegate further, up to {sub} more level(s)." if sub > 0
                        else "Your sub-agents cannot delegate further.")
            delegation = tmpl.format(sub_note=sub_note, k=k)
        if self.design_log is not None:
            delegation += "\n" + LOG_RULES
        return SYSTEM_TEMPLATE.format(agent_id=node.id, cwd=node.sandbox.view(node.wt), delegation=delegation)

    def _tools(self, node: AgentNode) -> list[dict]:
        tools = BASE_TOOLS + ([SPAWN_TOOL] if self._allowed_children(node) > 0 else [])
        return tools + (LOG_TOOLS if self.design_log is not None else [])

    def _brief(self, task: str) -> str:
        if self.design_log is None:
            return task
        return task + "\n\nShared design log:\n" + self.design_log.render(last=40)

    def _run_agent(self, node: AgentNode, task: str) -> None:
        node.task_text = task
        node.sandbox = self.sandbox.for_agent(node.wt)
        system, tools = self._system(node), self._tools(node)
        messages: list[dict] = [{"role": "user", "content": self._brief(task)}]
        nudges = 0
        warned = False
        try:
            while True:
                if self.stop.is_set():
                    node.end_reason = "stopped"
                    break
                if node.turns >= self.s.max_turns_per_agent:
                    node.end_reason = "max_turns"
                    break
                if self.budget.exhausted:
                    node.end_reason = "budget"
                    break
                content, stop, _usage, cost = self.llm.call(
                    system=system, tools=tools, messages=messages, agent_id=node.id,
                    epoch=self.epoch, budget=self.budget)
                node.turns += 1
                node.cost_usd += cost
                messages.append({"role": "assistant", "content": content})
                blocks = [block_to_dict(b) for b in content]
                if stop == "refusal":
                    node.end_reason = "refusal"
                    break
                if self.stop.is_set():      # passed while this call was running: don't act on it
                    node.end_reason = "stopped"
                    break
                tool_uses = [b for b in blocks if b.get("type") == "tool_use"]
                if stop != "tool_use" or not tool_uses:
                    if self._must_spawn(node) and nudges < 2:
                        nudges += 1
                        messages.append({"role": "user", "content": self._nudge})
                        continue
                    node.final_report = "\n".join(b.get("text", "") for b in blocks if b.get("type") == "text")
                    node.end_reason = stop
                    break
                results: list[dict] = [self._exec_tool(node, tu) for tu in tool_uses]
                if self.budget.nearly_exhausted and not warned:
                    warned = True
                    results.append({"type": "text", "text": "[harness] This epoch's budget is almost used up. "
                                                            "Make your changes now and finish with a short report."})
                elif self._must_spawn(node) and node.turns >= FORCED_AFTER_TURNS:
                    results.append({"type": "text", "text": self._nudge})
                messages.append({"role": "user", "content": results})
        except Exception as e:  # keep the run going; record the failure
            node.end_reason = f"error: {e!r}"[:500]
        finally:
            with self._changing_files():
                self.ws.capture(node.wt, node.id, self.epoch, "final")
            self._close_sandbox(node)
            self._save_trajectory(node, system, messages)
            self.ws.log_event(type="agent_end", agent=node.id, epoch=self.epoch, depth=node.depth,
                              turns=node.turns, tool_calls=node.tool_calls, edits=node.edits,
                              spawned=node.spawned, cost_usd=round(node.cost_usd, 5),
                              end_reason=node.end_reason)

    def _close_sandbox(self, node: AgentNode) -> None:
        if node.sandbox is not None and node.sandbox is not self.sandbox:
            node.sandbox.close()

    @property
    def _nudge(self) -> str:
        return PICK_NUDGE if self.s.pick_size else FORCED_NUDGE

    def _save_trajectory(self, node: AgentNode, system: str, messages: list[dict]) -> None:
        def ser(m):
            c = m["content"]
            return {"role": m["role"], "content": c if isinstance(c, str) else [block_to_dict(b) for b in c]}
        path = self.traj_dir / f"{node.id.replace(':', '_')}.json"
        path.write_text(json.dumps({"agent": node.id, "parent": node.parent, "depth": node.depth,
                                    "system": system, "messages": [ser(m) for m in messages]}, indent=1))

    # ---------------- tools ----------------
    def _must_spawn(self, node: AgentNode) -> bool:
        """Forced (scripted) mode: an agent that may delegate must do so before editing or finishing."""
        if self.s.pick_size:
            return node.depth == 0 and self._allowed_children(node) > 0
        if self.s.spawn_mode != "forced":
            return False
        return self._allowed_children(node) > 0

    def _exec_tool(self, node: AgentNode, tu: dict) -> dict:
        node.tool_calls += 1
        name, inp = tu["name"], tu.get("input") or {}
        gated = self._must_spawn(node)
        if gated and name in ("write_file", "edit_file"):
            return {"type": "tool_result", "tool_use_id": tu["id"], "is_error": True,
                    "content": "Error: delegation is required first. Call spawn_agents before editing files."}
        if name in ("bash", "write_file", "edit_file"):
            with self._changing_files():
                result = self._run_tool(node, tu, name, inp, gated)
            if not gated:
                self._test_state(node, node.wt)
            return result
        return self._run_tool(node, tu, name, inp, gated)

    def _run_tool(self, node: AgentNode, tu: dict, name: str, inp: dict, gated: bool) -> dict:
        is_error = False
        try:
            if name == "bash":
                r = node.sandbox.run(inp["command"], node.wt, self.s.bash_timeout_s)
                out = f"[exit {r.returncode}]\n{r.output}"
            elif name == "read_file":
                out = self._read(node, inp)
            elif name == "write_file":
                p = self._path(node, inp["path"])
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(inp["content"])
                out = f"Wrote {inp['path']}"
            elif name == "edit_file":
                p = self._path(node, inp["path"])
                text = p.read_text()
                n = text.count(inp["old_str"])
                if n != 1:
                    raise ValueError(f"old_str found {n} times in {inp['path']}; it must be unique")
                p.write_text(text.replace(inp["old_str"], inp["new_str"], 1))
                out = f"Edited {inp['path']}"
            elif name == "spawn_agents" and node.depth < self.cond.max_depth:
                out = self._spawn(node, inp.get("subtasks") or [])
            elif name == "log_decision" and self.design_log is not None:
                e = self.design_log.append(self.epoch, node.id, str(inp.get("decision", "")),
                                           str(inp.get("reason", "")), inp.get("reverses"))
                self.ws.log_event(type="design_log", **e)
                out = f"Logged as #{e['n']}."
            elif name == "read_design_log" and self.design_log is not None:
                out = self.design_log.render()
            else:
                raise ValueError(f"Unknown tool {name}")
        except Exception as e:
            out, is_error = f"Error: {e}".replace(str(node.wt), node.sandbox.view(node.wt)), True
        if gated and name == "bash":
            discarded = self.ws.discard(node.wt)
            if discarded:
                out += ("\n[harness] File changes were undone: delegate with spawn_agents before editing. "
                        f"({', '.join(discarded[:10])})")
        elif name in ("bash", "write_file", "edit_file"):
            changed, reverted = self.ws.capture(node.wt, node.id, self.epoch, name)
            node.edits += len(changed)
            if reverted:
                out += f"\n[harness] Changes under tests/ were reverted: {', '.join(reverted[:10])}"
        return {"type": "tool_result", "tool_use_id": tu["id"], "content": out, "is_error": is_error}

    def _path(self, node: AgentNode, rel: str) -> Path:
        inside = Path(node.sandbox.view(node.wt))   # agents may also give absolute paths
        if Path(rel).is_relative_to(inside):
            rel = str(Path(rel).relative_to(inside))
        p = (node.wt / rel).resolve()
        if node.wt.resolve() not in (p, *p.parents):
            raise ValueError("path escapes the repository")
        return p

    def _read(self, node: AgentNode, inp: dict) -> str:
        lines = self._path(node, inp["path"]).read_text(errors="replace").splitlines()
        start = max(1, int(inp.get("start_line") or 1))
        end = min(len(lines), int(inp.get("end_line") or len(lines)))
        body = "\n".join(f"{i:>5}  {lines[i - 1]}" for i in range(start, end + 1))
        return body[:20000] + ("\n... [truncated; read a smaller range]" if len(body) > 20000 else "")

    def _team_context(self, node: AgentNode, subtasks: list[dict], me: int,
                      done: list[AgentNode]) -> str:
        def clip(t: str, n: int) -> str:
            return t if len(t) <= n else t[:n] + " ..."
        lines = []
        for j, st in enumerate(subtasks):
            mark = "[you] " if j == me else ""
            lines.append(f"- {mark}{st.get('title', '')}: {clip(st.get('instructions', ''), 600)}")
        reports = ""
        if done:
            reports = "\n\nReports from sub-agents of this round that already finished:\n" + "\n".join(
                f"- {d.task_title}: {clip(d.final_report or '(no report)', 800)}" for d in done)
        return SIBLING_CONTEXT.format(parent_task=clip(node.task_text, 2500),
                                      assignments="\n".join(lines), reports=reports)

    def _spawn(self, node: AgentNode, subtasks: list[dict]) -> str:
        if not subtasks:
            return "No subtasks given."
        with self._lock:   # agents may spawn at the same time: claim places before starting any
            k = min(self._allowed_children(node), self.cond.max_agents - self._claimed)
            self._claimed += max(0, min(k, len(subtasks)))
        if k <= 0:
            return "Agent limit for this epoch reached; do the work yourself."
        dropped = max(0, len(subtasks) - k)
        subtasks = subtasks[:k]
        leftover = max(0, node.quota - len(subtasks))
        node.quota = 0
        with self._changing_files():
            self.ws.capture(node.wt, node.id, self.epoch, "pre_spawn")

        children: list[tuple[AgentNode, str]] = []
        for j, st in enumerate(subtasks):
            child_id = f"{node.id}.{len(node.spawned) + 1}"
            wt = self.ws.fork(node.wt, child_id, self.epoch) if self.cond.isolated_worktrees else node.wt
            child = self._new_node(child_id, node.id, node.depth + 1, wt, st.get("title", "")[:200])
            child.quota = leftover // len(subtasks) + (1 if j < leftover % len(subtasks) else 0)
            node.spawned.append(child_id)
            children.append((child, st.get("instructions", "")))

        def brief(j: int, done: list[AgentNode]) -> str:
            instr = children[j][1]
            return instr + (self._team_context(node, subtasks, j, done) if self.s.sibling_context else "")

        if self.cond.isolated_worktrees or self.cond.concurrent:
            briefs = [brief(j, []) for j in range(len(children))]
            with ThreadPoolExecutor(max_workers=len(children)) as pool:
                list(pool.map(lambda j: self._run_agent(children[j][0], briefs[j]), range(len(children))))
        else:  # shared workspace (C1): run one after another in the parent's tree
            for j, (child, _) in enumerate(children):
                self._run_agent(child, brief(j, [c for c, _ in children[:j]]))

        if self.stop.is_set():
            for child, _ in children:
                if self.cond.isolated_worktrees:
                    self.ws.drop_copy(node.wt, child.wt)
            return "Stopped."
        parts = []
        for child, _ in children:
            part = f"## {child.id}: {child.task_title}\nEnded: {child.end_reason}\nReport:\n{child.final_report or '(none)'}"
            if self.cond.isolated_worktrees:
                m = self.ws.merge(node.wt, child.wt, node.id)
                m.update(parent=node.id, child=child.id, epoch=self.epoch)
                self.merge_results.append(m)
                self.ws.log_event(type="merge", **m)
                if m["ok"] and not self.stop.is_set():
                    self._test_state(node, node.wt)
                if m["ok"]:
                    part += f"\nMerged into your copy:\n{m['stat'] or '(no changes)'}"
                else:
                    part += (f"\nMERGE CONFLICT in {', '.join(m['conflicts'])}; these changes were NOT applied. "
                             f"Their diff:\n{self.ws.branch_diff(node.wt, m['branch'])}")
                self.ws.drop_copy(node.wt, child.wt)
                if self.stop.is_set():
                    break
            parts.append(part)
        if dropped > 0:
            parts.append(f"[harness] {dropped} subtask(s) were not started: you may start {k} sub-agent(s).")
        return "\n\n".join(parts)
