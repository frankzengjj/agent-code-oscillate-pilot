"""Claude called directly at Anthropic: streamed replies, local prices, and the per-run spend cap."""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import anthropic

from pilot.config import RunSettings
from pilot.llm import LLM, Budget, FakeClient, usage_cost
from pilot.run import run_cell
from pilot.sandbox import LocalSandbox

SEEN = {}


class Stream(BaseHTTPRequestHandler):
    def do_POST(self):
        SEEN.update(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        usage = {"input_tokens": 100, "output_tokens": 1, "cache_read_input_tokens": 1_000_000,
                 "cache_creation_input_tokens": 1000}
        events = [
            {"type": "message_start", "message": {
                "id": "msg_1", "type": "message", "role": "assistant", "model": SEEN["model"], "content": [],
                "stop_reason": None, "stop_sequence": None, "usage": usage}},
            {"type": "content_block_start", "index": 0,
             "content_block": {"type": "tool_use", "id": "t1", "name": "bash", "input": {}}},
            {"type": "content_block_delta", "index": 0,
             "delta": {"type": "input_json_delta", "partial_json": '{"command": "ls"}'}},
            {"type": "content_block_stop", "index": 0},
            {"type": "message_delta", "delta": {"stop_reason": "tool_use", "stop_sequence": None},
             "usage": {"output_tokens": 50}},
            {"type": "message_stop"}]
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        for e in events:
            self.wfile.write(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n".encode())

    def log_message(self, *a):
        pass


def test_streamed_call_returns_the_whole_reply_and_its_cost(tmp_path: Path):
    srv = HTTPServer(("127.0.0.1", 0), Stream)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        client = anthropic.Anthropic(api_key="k", base_url=f"http://127.0.0.1:{srv.server_port}")
        llm = LLM("claude-sonnet-5-6", "high", tmp_path / "c.jsonl", client=client)
        content, stop, usage, cost = llm.call(system="s", tools=[], messages=[{"role": "user", "content": "hi"}],
                                              agent_id="a", epoch=1, budget=Budget(1.0))
    finally:
        srv.shutdown()
    assert SEEN["stream"] is True and SEEN["max_tokens"] == 64000
    assert SEEN["cache_control"] == {"type": "ephemeral"} and SEEN["output_config"] == {"effort": "high"}
    assert stop == "tool_use" and content[0].input == {"command": "ls"}
    assert abs(cost - (100 * 2 + 50 * 10 + 1_000_000 * 0.10 + 1000 * 2.5) / 1e6) < 1e-9


def test_sonnet_has_its_own_price():
    assert usage_cost("claude-sonnet-5-6", {"input_tokens": 1_000_000, "output_tokens": 1_000_000}) == 12.0


def _toy(tmp_path: Path, cap: float) -> dict:
    start = tmp_path / "start"
    (start / "src").mkdir(parents=True)
    (start / "tests").mkdir()
    (start / "src" / "calc.py").write_text("def add(a, b):\n    return 0\n")
    (start / "conftest.py").write_text("import sys\nsys.path.insert(0, 'src')\n")
    (start / "tests" / "test_calc.py").write_text(
        "import calc\n\ndef test_add():\n    assert calc.add(2, 3) == 5\n")
    settings = RunSettings(task_id="toy", condition="C0", seed=1, max_epochs=4, cell_budget_usd=cap)
    run_dir = tmp_path / "run"
    never_solves = FakeClient(lambda agent, messages: [{"type": "text", "text": "done"}])
    (run_dir / "logs").mkdir(parents=True)
    llm = LLM("claude-opus-5-5", "high", run_dir / "logs" / "llm_calls.jsonl", client=never_solves)
    run_cell(settings, start, run_dir, LocalSandbox(), {"tests.test_calc::test_add"}, llm=llm)
    return json.loads((run_dir / "run.json").read_text())


def test_run_stops_at_its_spend_cap(tmp_path: Path):
    one_call = usage_cost("claude-opus-5-5", {"input_tokens": 1000, "output_tokens": 100})
    capped = _toy(tmp_path / "a", 1.5 * one_call)
    assert capped["status"] == "cell_budget"
    assert sum(s["epochs"] for s in capped["stages"]) == 2
    assert _toy(tmp_path / "b", 0.0)["status"] == "max_epochs"
