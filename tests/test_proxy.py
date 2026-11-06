"""End-to-end proxy check against a fake upstream: python3 -m tests.test_proxy"""
import json
import os
import tempfile
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

os.environ["JUDGEMENT_GATE_LOG"] = os.path.join(tempfile.mkdtemp(), "log.jsonl")
from judgement_gate import ledger  # noqa: E402
from judgement_gate.adapters import proxy  # noqa: E402

seen = []  # every request body the fake model received


class FakeModel(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        seen.append(body)
        judging = "Reply with exactly one word" in body["messages"][-1]["content"]
        other = "other-side run" in body["messages"][0]["content"]
        out = proxy._completion("m", "no" if judging else "Pick the bond fund." if other else "Pick the active fund.")
        data = json.dumps(out).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


def _start(server):
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server.server_address[1]


def _ask(port, text):
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}/v1/chat/completions",
        data=json.dumps({"model": "m", "messages": [{"role": "user", "content": text}]}).encode(),
        headers={"Content-Type": "application/json"},
    )
    return json.loads(urllib.request.urlopen(req).read())["choices"][0]["message"]["content"]


def test_proxy():
    up = _start(ThreadingHTTPServer(("127.0.0.1", 0), FakeModel))
    proxy.Handler.log_message = lambda *a: None
    port = _start(proxy.serve(f"http://127.0.0.1:{up}", 0))

    # 1. Judgement call with no take: gated, model never called.
    assert "take:" in _ask(port, "which fund should I choose for my ISA given my risk appetite")
    assert seen == []

    # 2. With a take: model never sees it, answer is judged, footer shows both.
    reply = _ask(port, "which fund should I choose for my ISA?\ntake: the global tracker")
    forwarded = json.dumps(seen[0])
    assert "global tracker" not in forwarded and "privately committed" in forwarded
    assert reply.startswith("Pick the active fund.") and "DISAGREES" in reply and "global tracker" in reply
    assert ledger.stats()["agreed_with_ai_pct"] == 0.0

    # 3. Not a judgement call: passes straight through, nothing logged.
    assert _ask(port, "fix the typo") == "Pick the active fund."
    assert ledger.stats()["decisions"] == 1

    # 4. !other: an independent opposite-assumption run, shown in the footer; markers never reach the model.
    seen.clear()
    reply = _ask(port, "which fund should I choose for my ISA? !other\ntake: the global tracker")
    assert "Other side" in reply and "Pick the bond fund." in reply
    assert all("!other" not in json.dumps(b) for b in seen) and len(seen) == 3  # answer, judge, other side

    # 5. Upstream down: clean 502, not a dropped connection.
    dead = _start(proxy.serve("http://127.0.0.1:9", 0))
    try:
        _ask(dead, "fix the typo")
        raise AssertionError("expected 502")
    except urllib.error.HTTPError as e:
        assert e.code == 502 and "unreachable" in e.read().decode()


if __name__ == "__main__":
    test_proxy()
    print("ok")
