"""Experimental conditions and run settings.

Only the topology changes between base conditions C0-C4 and C6. Model, effort, prompts,
tools, per-epoch budget and agent count are shared, so depth is not confounded
with compute or agent count: every multi-agent condition builds a tree of exactly
`max_agents` agents in forced mode (see EpochTree's quota rule).

A condition id may carry flags, e.g. "C3+sib+log":
  +sib  sibling context shown: a sub-agent's brief also holds its parent's task and
        its siblings' assignments (and the reports of siblings that already finished).
  +log  shared design log: agents record structural decisions with a reason, every
        brief includes the log, and reversing a logged decision must be logged first.
  +stop stop rule: the harness stops the whole tree as soon as one agent's copy passes the
        round's required tests and breaks none that passed before, and keeps that copy.
  +pick tree picks its size: the root must delegate but chooses how many sub-agents to
        start; they may delegate or not, up to the condition's agent and depth limits.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass(frozen=True)
class Condition:
    id: str
    description: str
    max_depth: int          # 0 = the root agent cannot spawn
    max_agents: int         # total agents per epoch, root included
    max_children: int       # children per spawn_agents call
    isolated_worktrees: bool  # children work in their own git worktree and are merged back
    concurrent: bool = False  # shared workspace only: siblings run at the same time in one copy


CONDITIONS: dict[str, Condition] = {
    "C0": Condition("C0", "Single agent", max_depth=0, max_agents=1, max_children=0,
                    isolated_worktrees=False),
    # depth 1: one call may hand out all 6 workers, so the tree has 7 agents like C3/C4
    "C1": Condition("C1", "Orchestrator-worker, shared workspace", max_depth=1, max_agents=7,
                    max_children=6, isolated_worktrees=False),
    "C2": Condition("C2", "Orchestrator-worker, worktree per agent + merge", max_depth=1,
                    max_agents=7, max_children=6, isolated_worktrees=True),
    "C3": Condition("C3", "Nested depth 2, worktree per agent + merge", max_depth=2,
                    max_agents=7, max_children=3, isolated_worktrees=True),
    "C4": Condition("C4", "Nested depth 3, worktree per agent + merge", max_depth=3,
                    max_agents=7, max_children=3, isolated_worktrees=True),
    # C3's tree, but every agent edits one shared working copy and siblings run at the same
    # time, as in C3: the C3 vs C6 contrast changes only the workspace.
    "C6": Condition("C6", "Nested depth 2, one shared working copy, siblings at the same time",
                    max_depth=2, max_agents=7, max_children=3, isolated_worktrees=False,
                    concurrent=True),
}

FLAGS = {"sib": "sibling context shown", "log": "shared design log",
         "stop": "stop at the first passing copy", "pick": "agents choose the team size"}


def parse_condition(cid: str) -> tuple[Condition, frozenset[str]]:
    base, *flags = cid.split("+")
    if base not in CONDITIONS:
        raise ValueError(f"unknown condition {base!r}; known: {sorted(CONDITIONS)}")
    unknown = set(flags) - set(FLAGS)
    if unknown:
        raise ValueError(f"unknown condition flag(s) {sorted(unknown)}; known: {sorted(FLAGS)}")
    if "sib" in flags and CONDITIONS[base].max_depth == 0:
        raise ValueError("+sib needs a condition with sub-agents")
    if "pick" in flags and CONDITIONS[base].max_depth == 0:
        raise ValueError("+pick needs a condition with sub-agents")
    return CONDITIONS[base], frozenset(flags)


# USD per million tokens: input, output, cache read, cache write (5 min).
PRICES: dict[str, tuple[float, float, float, float]] = {
    "claude-opus-5-6": (4.0, 20.0, 0.20, 5.0),
    "claude-opus-5-5": (4.0, 20.0, 0.20, 5.0),
    "claude-sonnet-5-6": (2.0, 10.0, 0.10, 2.5),
    "claude-sonnet-5-5": (2.0, 10.0, 0.10, 2.5),
    "claude-haiku-5-5": (0.10, 0.50, 0.01, 0.125),
    "claude-fable-5-2": (8.0, 40.0, 0.20, 10.0),
    # Fallbacks only: on OpenRouter the cost it reports per call is used instead.
    "deepseek-v4.1-flash": (0.05, 0.48, 0.03, 0.05),
    "deepseek-v4.1-flash-1214": (0.034, 0.75, 0.03, 0.034),
}


@dataclass
class RunSettings:
    task_id: str
    condition: str
    seed: int
    model: str = "claude-opus-5-5"
    provider: str = "anthropic"        # anthropic | openrouter (same Messages API, different endpoint)
    effort: str = "high"
    max_epochs: int = 6
    epoch_budget_usd: float = 1.00     # matched across conditions, shared by all agents in an epoch
    cell_budget_usd: float = 0.0       # hard cap for the whole run, 0 = none (safety, not a condition)
    max_turns_per_epoch: int = 150    # shared by every agent in the epoch, like the USD budget
    max_turns_per_agent: int = 150     # safety cap only; the shared limits are what bind
    spawn_mode: str = "natural"        # natural | forced (scripted fallback if agents never nest)
    bash_timeout_s: int = 180
    test_timeout_s: int = 1200
    deadline_min: float = 320.0        # stop starting new epochs after this (GitHub job cap is 360)
    # Spend matching. "cap": every condition gets epoch_budget_usd / max_turns_per_epoch.
    # "yoked": per-stage budgets copied from the C0 run of the same task and seed
    # (stage_budgets, {stage number: [usd, turns]}), so trees spend what the single agent spent.
    budget_mode: str = "cap"
    stage_budgets: dict = field(default_factory=dict)
    extra: dict = field(default_factory=dict)

    @property
    def cond(self) -> Condition:
        return parse_condition(self.condition)[0]

    @property
    def flags(self) -> frozenset[str]:
        return parse_condition(self.condition)[1]

    @property
    def sibling_context(self) -> bool:
        return "sib" in self.flags

    @property
    def design_log(self) -> bool:
        return "log" in self.flags

    @property
    def stop_rule(self) -> bool:
        return "stop" in self.flags

    @property
    def pick_size(self) -> bool:
        return "pick" in self.flags

    def budget_for(self, stage: int) -> tuple[float, int]:
        """(USD, turns) for one epoch of the given 1-based stage."""
        if self.budget_mode == "yoked" and self.stage_budgets:
            b = self.stage_budgets.get(str(stage)) or self.stage_budgets.get("default")
            if b:
                return float(b[0]), int(b[1])
        return self.epoch_budget_usd, self.max_turns_per_epoch

    def to_dict(self) -> dict:
        d = asdict(self)
        d["condition_spec"] = asdict(self.cond)
        return d
