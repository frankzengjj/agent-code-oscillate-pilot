"""Check a model before spending a full run on it.

1. On OpenRouter, confirm the model id exists (and list close matches if not).
2. Make one tool-call round trip through the same Messages request the harness sends:
   the model must call a tool, accept the tool result (with any thinking blocks
   passed back), and finish with text.
Exits non-zero with a clear message if any step fails.
"""

from __future__ import annotations

import argparse
import json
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
    args = ap.parse_args()
    log = Path(tempfile.mkdtemp()) / "preflight_calls.jsonl"
    llm = LLM(args.model, args.effort, log, provider=args.provider)
    print(f"[info] provider={args.provider} model={llm.model} effort={args.effort} claude={llm.is_claude}")
    if args.provider == "openrouter":
        check_openrouter_id(llm.model)
    tool_round_trip(llm)


if __name__ == "__main__":
    main()
