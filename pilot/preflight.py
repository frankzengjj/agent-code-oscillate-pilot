"""Check a model before spending a full run on it.

1. On OpenRouter, confirm the model id exists (and list close matches if not), and that the
   key's spending limit has room for the run (--min-credit).
2. Make one tool-call round trip through the same Messages request the harness sends:
   the model must call a tool, accept the tool result (with any thinking blocks
   passed back), and finish with text.
Exits non-zero with a clear message if any step fails.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import urllib.request
from pathlib import Path

from .llm import LLM, Budget, block_to_dict

TOOL = {
    "name": "add_numbers",
    "description": "Add two integers and return the sum.",
    "input_schema": {"type": "object", "properties": {"a": {"type": "integer"}, "b": {"type": "integer"}},
                     "required": ["a", "b"]},
}


def check_openrouter_id(model_id: str) -> None:
    with urllib.request.urlopen("https://openrouter.ai/api/v1/models", timeout=30) as r:
        models = json.load(r)["data"]
    by_id = {m["id"]: m for m in models}
    if model_id in by_id:
        m = by_id[model_id]
        print(f"[ok] {model_id} exists: context={m.get('context_length')}, pricing={m.get('pricing')}, "
              f"tools={'tools' in (m.get('supported_parameters') or [])}")
        return
    stem = model_id.split("/")[-1].split("-")[0]
    close = sorted(i for i in by_id if stem in i)[:30]
    sys.exit(f"[fail] {model_id} is not an OpenRouter model id. Close matches: {close}")


def key_credit(key: str, base: str = "https://openrouter.ai/api/v1") -> dict | None:
    """The key's own limit and usage from OpenRouter (None if the endpoint can't be read)."""
    for path in ("/key", "/auth/key"):
        req = urllib.request.Request(base + path, headers={"Authorization": f"Bearer {key}"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r).get("data") or {}
        except Exception as e:  # noqa: BLE001 - try the older path, then give up
            print(f"[warn] could not read {path}: {e}")
    return None


def check_credit(info: dict | None, min_credit: float) -> None:
    """Fail when the key has a limit and less than min_credit of it is left."""
    if info is None:
        print("[warn] key limit unknown; not checked")
        return
    limit, usage, left = info.get("limit"), info.get("usage"), info.get("limit_remaining")
    if left is None and isinstance(limit, (int, float)) and isinstance(usage, (int, float)):
        left = limit - usage
    print(f"[info] key limit={limit} usage={usage} remaining={left} (run needs about ${min_credit:.2f})")
    if left is not None and left < min_credit:
        sys.exit(f"[fail] the OpenRouter key has ${left:.2f} left, less than the ${min_credit:.2f} this "
                 f"run is expected to need. Raise the key's limit or lower the run's size.")
    print("[ok] key limit has room for the run" if left is not None else "[ok] key has no spending limit")


def tool_round_trip(llm: LLM) -> None:
    budget = Budget(1.0)
    system = "You are a careful assistant. Use the provided tool for arithmetic."
    messages: list[dict] = [{"role": "user", "content": "What is 1234 + 4321? Use the add_numbers tool."}]
    content, stop, usage, cost = llm.call(system=system, tools=[TOOL], messages=messages,
                                          agent_id="preflight", epoch=0, budget=budget)
    blocks = [block_to_dict(b) for b in content]
    print(f"[info] turn 1: stop={stop}, blocks={[b.get('type') for b in blocks]}, usage={usage}")
    uses = [b for b in blocks if b.get("type") == "tool_use"]
    if stop != "tool_use" or not uses:
        sys.exit("[fail] the model did not call the tool through the Messages endpoint")
    messages.append({"role": "assistant", "content": content})
    a, b = uses[0]["input"].get("a"), uses[0]["input"].get("b")
    messages.append({"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": uses[0]["id"], "content": str((a or 0) + (b or 0))}]})
    content, stop, usage2, cost2 = llm.call(system=system, tools=[TOOL], messages=messages,
                                            agent_id="preflight", epoch=0, budget=budget)
    text = " ".join(block_to_dict(x).get("text", "") for x in content)
    print(f"[info] turn 2: stop={stop}, text={text[:200]!r}, usage={usage2}")
    if stop != "end_turn" or "5555" not in text.replace(",", ""):
        sys.exit("[fail] the model did not finish correctly after the tool result")
    reported = "cost" in usage
    print(f"[ok] tool round trip works; cost ${cost + cost2:.5f} "
          f"({'reported by provider' if reported else 'estimated from local price table'})")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", default="openrouter", choices=["anthropic", "openrouter"])
    ap.add_argument("--model", required=True)
    ap.add_argument("--effort", default="high")
    ap.add_argument("--min-credit", type=float, default=0.0,
                    help="OpenRouter only: fail if the key has less than this many USD of its limit left")
    args = ap.parse_args()
    log = Path(tempfile.mkdtemp()) / "preflight_calls.jsonl"
    llm = LLM(args.model, args.effort, log, provider=args.provider)
    print(f"[info] provider={args.provider} model={llm.model} effort={args.effort} claude={llm.is_claude}")
    if args.provider == "openrouter":
        check_openrouter_id(llm.model)
        check_credit(key_credit(os.environ["OPENROUTER_API_KEY"]), args.min_credit)
    tool_round_trip(llm)


if __name__ == "__main__":
    main()
