"""Experimental conditions and run settings for the pilot.

Only the topology changes between conditions. Model, effort, prompts, tools,
per-epoch budget and agent cap are shared, so depth is not confounded with
compute or agent count.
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


CONDITIONS: dict[str, Condition] = {
    "C0": Condition("C0", "Single agent", max_depth=0, max_agents=1, max_children=0,
                    isolated_worktrees=False),
    "C1": Condition("C1", "Orchestrator-worker, shared workspace", max_depth=1, max_agents=7,
                    max_children=3, isolated_worktrees=False),
    "C2": Condition("C2", "Orchestrator-worker, worktree per agent + merge", max_depth=1,
                    max_agents=7, max_children=3, isolated_worktrees=True),
    "C3": Condition("C3", "Nested depth 2, worktree per agent + merge", max_depth=2,
                    max_agents=7, max_children=3, isolated_worktrees=True),
    "C4": Condition("C4", "Nested depth 3, worktree per agent + merge", max_depth=3,
                    max_agents=7, max_children=3, isolated_worktrees=True),
}

# USD per million tokens: input, output, cache read, cache write (5 min).
PRICES: dict[str, tuple[float, float, float, float]] = {
    "claude-opus-5-5": (4.0, 20.0, 0.20, 5.0),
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
    max_turns_per_epoch: int = 150    # shared by every agent in the epoch, like the USD budget
    max_turns_per_agent: int = 150     # safety cap only; the shared limits are what bind
    spawn_mode: str = "natural"        # natural | forced (scripted fallback if agents never nest)
    bash_timeout_s: int = 180
    test_timeout_s: int = 1200
    deadline_min: float = 320.0        # stop starting new epochs after this (GitHub job cap is 360)
    extra: dict = field(default_factory=dict)

    @property
    def cond(self) -> Condition:
        return CONDITIONS[self.condition]

    def to_dict(self) -> dict:
        d = asdict(self)
        d["condition_spec"] = asdict(self.cond)
        return d
