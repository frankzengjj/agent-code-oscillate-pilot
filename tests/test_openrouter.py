"""OpenRouter goes through the same Anthropic SDK, pointed at OpenRouter's Messages endpoint."""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from pilot.llm import LLM, Budget, make_client, openrouter_model_id, price_key, usage_cost

SEEN = {}


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        SEEN.update(path=self.path, auth=self.headers.get("Authorization"),
                    xkey=self.headers.get("x-api-key"), body=body)
        out = json.dumps({
            "id": "msg_1", "type": "message", "role": "assistant", "model": body["model"],
            "content": [{"type": "text", "text": "ok"}], "stop_reason": "end_turn", "stop_sequence": None,
            "usage": {"input_tokens": 10, "output_tokens": 5, "cost": 0.0123},
        }).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    def log_message(self, *a):
        pass


def test_model_id_mapping():
    assert openrouter_model_id("claude-opus-5-5") == "anthropic/claude-opus-5.5"
    assert openrouter_model_id("claude-sonnet-5-5") == "anthropic/claude-sonnet-5.5"
    assert openrouter_model_id("openai/gpt-5") == "openai/gpt-5"
    assert price_key("anthropic/claude-opus-5.5") == "claude-opus-5-5"


def test_cost_prefers_reported_cost():
    assert usage_cost("anthropic/claude-opus-5.5", {"input_tokens": 1_000_000, "cost": 0.5}) == 0.5
    assert usage_cost("anthropic/claude-opus-5.5", {"input_tokens": 1_000_000}) == 4.0


def test_openrouter_request_shape(tmp_path: Path, monkeypatch):
    srv = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    monkeypatch.setenv("OPENROUTER_BASE_URL", f"http://127.0.0.1:{srv.server_port}/api")
    try:
        llm = LLM("claude-opus-5-5", "high", tmp_path / "calls.jsonl", provider="openrouter")
        budget = Budget(1.0)
        content, stop, usage, cost = llm.call(system="s", tools=[], messages=[{"role": "user", "content": "hi"}],
                                              agent_id="a", epoch=1, budget=budget)
    finally:
        srv.shutdown()
    assert SEEN["path"] == "/api/v1/messages"
    assert SEEN["auth"] == "Bearer sk-or-test"
    assert SEEN["body"]["model"] == "anthropic/claude-opus-5.5"
    assert SEEN["body"]["output_config"] == {"effort": "high"}
    assert stop == "end_turn" and cost == 0.0123 and budget.spent_usd == 0.0123


def test_non_claude_models_skip_claude_only_params(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    llm = LLM("deepseek/deepseek-v4.1-flash", "high", tmp_path / "c.jsonl", provider="openrouter")
    p = llm.request_params("s", [], [])
    assert p["model"] == "deepseek/deepseek-v4.1-flash"
    assert "cache_control" not in p and p["output_config"] == {"effort": "high"}
    llm2 = LLM("deepseek/deepseek-v4.1-flash", "none", tmp_path / "c.jsonl", provider="openrouter")
    assert "output_config" not in llm2.request_params("s", [], [])
    claude = LLM("claude-haiku-5-5", "high", tmp_path / "c.jsonl", provider="openrouter")
    assert claude.request_params("s", [], [])["cache_control"] == {"type": "ephemeral"}
