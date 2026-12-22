"""Model access, cost accounting and a scripted fake for offline tests."""

from __future__ import annotations

import json
import os
import re
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from .config import PRICES


def block_to_dict(block: Any) -> dict:
    if isinstance(block, dict):
        return block
    if hasattr(block, "model_dump"):
        return block.model_dump(mode="json", exclude_none=True)
    return dict(block.__dict__)


OPENROUTER_BASE_URL = "https://openrouter.ai/api"  # the SDK appends /v1/messages


def openrouter_model_id(model: str) -> str:
    """claude-opus-5-5 -> anthropic/claude-opus-5.5. Ids that already contain '/' pass through."""
    if "/" in model:
        return model
    return "anthropic/" + re.sub(r"-(\d+)-(\d+)$", r"-\1.\2", model)


def price_key(model: str) -> str:
    """anthropic/claude-opus-5.5 -> claude-opus-5-5, for the local price table."""
    name = model.split("/")[-1]
    return re.sub(r"-(\d+)\.(\d+)$", r"-\1-\2", name)


def make_client(provider: str, max_retries: int = 6):
    import anthropic
    if provider == "anthropic":
        return anthropic.Anthropic(max_retries=max_retries)
    if provider == "openrouter":
        key = os.environ.get("OPENROUTER_API_KEY")
        if not key:
            raise SystemExit("OPENROUTER_API_KEY is not set")
        base = os.environ.get("OPENROUTER_BASE_URL", OPENROUTER_BASE_URL)
        return anthropic.Anthropic(api_key=None, auth_token=key, base_url=base, max_retries=max_retries)
    raise ValueError(f"unknown provider {provider}")


def usage_cost(model: str, usage: dict) -> float:
    if isinstance(usage.get("cost"), (int, float)):  # OpenRouter reports the billed cost itself
        return float(usage["cost"])
    p_in, p_out, p_cr, p_cw = PRICES.get(price_key(model), PRICES["claude-opus-5-5"])
    return (
        usage.get("input_tokens", 0) * p_in
        + usage.get("output_tokens", 0) * p_out
        + usage.get("cache_read_input_tokens", 0) * p_cr
        + usage.get("cache_creation_input_tokens", 0) * p_cw
    ) / 1e6


@dataclass
class Budget:
    """Shared budget for one epoch, across every agent in the tree: USD and model turns.

    Both limits are shared, so a single agent (C0) can use the same compute as a
    whole tree (C3); per-agent caps would hand trees more compute than single agents.
    """
    limit_usd: float
    limit_turns: int = 10**9
    spent_usd: float = 0.0
    turns: int = 0
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def charge(self, usd: float) -> None:
        with self._lock:
            self.spent_usd += usd
            self.turns += 1

    @property
    def exhausted(self) -> bool:
        return self.spent_usd >= self.limit_usd or self.turns >= self.limit_turns

    @property
    def nearly_exhausted(self) -> bool:
        return self.spent_usd >= 0.9 * self.limit_usd or self.turns >= self.limit_turns - 10

    @property
    def remaining(self) -> float:
        return max(0.0, self.limit_usd - self.spent_usd)


class LLM:
    """Thin wrapper over the Anthropic Messages API that logs every call."""

    def __init__(self, model: str, effort: str, log_path: Path, client: Any = None,
                 provider: str = "anthropic"):
        self.provider = provider
        self.model = openrouter_model_id(model) if provider == "openrouter" else model
        self.effort = effort
        self.log_path = log_path
        self._lock = threading.Lock()
        self.client = client if client is not None else make_client(provider)

    @property
    def is_claude(self) -> bool:
        return self.provider == "anthropic" or self.model.startswith("anthropic/")

    def request_params(self, system: str, tools: list[dict], messages: list[dict]) -> dict:
        params: dict[str, Any] = dict(model=self.model, max_tokens=16000, system=system,
                                      tools=tools, messages=messages)
        if self.is_claude:
            # Claude needs explicit cache breakpoints; other models on OpenRouter cache automatically.
            params["cache_control"] = {"type": "ephemeral"}
        if self.provider == "anthropic":
            # Thinking counts toward max_tokens; a cut-off turn would look like an agent finishing.
            params["max_tokens"] = 64000
        if self.effort and self.effort != "none":
            params["output_config"] = {"effort": self.effort}
        return params

    def call(self, *, system: str, tools: list[dict], messages: list[dict], agent_id: str,
             epoch: int, budget: Budget) -> tuple[list[Any], str, dict, float]:
        t0 = time.time()
        params = self.request_params(system, tools, messages)
        if self.provider == "anthropic" and hasattr(self.client.messages, "stream"):
            # The SDK refuses long non-streaming requests; streaming returns the same final message.
            with self.client.messages.stream(**params) as stream:
                resp = stream.get_final_message()
        else:
            resp = self.client.messages.create(**params)
        usage = block_to_dict(resp.usage) if resp.usage is not None else {}
        usage = {k: v for k, v in usage.items() if isinstance(v, (int, float))}
        cost = usage_cost(self.model, usage)
        budget.charge(cost)
        with self._lock, self.log_path.open("a") as f:
            f.write(json.dumps({
                "agent": agent_id, "epoch": epoch, "stop_reason": resp.stop_reason,
                "usage": usage, "cost_usd": round(cost, 6), "latency_s": round(time.time() - t0, 2), "t": round(time.time(), 2),
            }) + "\n")
        return list(resp.content), resp.stop_reason, usage, cost


# ---------------------------------------------------------------------------
# Offline fake: a callable decides the next reply from (agent_id, messages).
# ---------------------------------------------------------------------------

@dataclass
class _FakeResp:
    content: list
    stop_reason: str
    usage: dict


class FakeClient:
    def __init__(self, policy: Callable[[str, list[dict]], list[dict]]):
        self.policy = policy
        self.messages = self

    def create(self, *, system: str, messages: list[dict], **_: Any) -> _FakeResp:
        agent_id = system.split("AGENT_ID=")[1].split()[0]
        content = self.policy(agent_id, messages)
        stop = "tool_use" if any(b["type"] == "tool_use" for b in content) else "end_turn"
        return _FakeResp(content=content, stop_reason=stop,
                         usage={"input_tokens": 1000, "output_tokens": 100})
