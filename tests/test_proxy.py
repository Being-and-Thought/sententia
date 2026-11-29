"""End-to-end proxy check against a fake upstream, both API formats: python3 -m tests.test_proxy"""
import json
import os
import tempfile
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

LOG = os.environ["SENTENTIA_LOG"] = os.path.join(tempfile.mkdtemp(), "log.jsonl")
from sententia import ledger  # noqa: E402
from sententia.adapters import proxy  # noqa: E402

seen = []  # (path, body) of every request the fake model received
GATED = "which fund should I choose for my ISA given my risk appetite"
TAKE = "\ntake: the global tracker, because the fees are lowest"


class FakeModel(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        seen.append((self.path, body))
        fmt = proxy.api_format(self.path)
        system = json.dumps(body.get("system", "")) + json.dumps(body["messages"][0])
        judging = "Reply with exactly one word" in body["messages"][-1]["content"]
        text = "no" if judging else "Pick the bond fund." if "other-side run" in system else "Pick the active fund."
        data = json.dumps(proxy.completion(fmt, body["model"], text)).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


def setup_module():  # pytest imports every test file first; give each its own log
    os.environ["SENTENTIA_LOG"] = LOG


def _start(server):
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server.server_address[1]


def _post(port, path, body, headers=()):
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", **dict(headers)})
    return urllib.request.urlopen(req).read().decode()


def _ask(port, text, history=(), stream=False):
    msgs = [*history, {"role": "user", "content": text}]
    raw = _post(port, "/v1/chat/completions", {"model": "m", "messages": msgs, "stream": stream})
    if stream:
        chunks = [json.loads(line[6:]) for line in raw.splitlines() if line.startswith("data: {")]
        return "".join(c["choices"][0]["delta"].get("content", "") for c in chunks)
    return json.loads(raw)["choices"][0]["message"]["content"]


def _ask_claude(port, text, stream=False):
    body = {"model": "c", "max_tokens": 100, "system": "Be brief.", "stream": stream,
            "messages": [{"role": "user", "content": [{"type": "text", "text": text}]}]}
    raw = _post(port, "/v1/messages", body)
    if stream:
        deltas = [json.loads(line[6:]) for line in raw.splitlines() if line.startswith("data: ")]
        return "".join(d["delta"]["text"] for d in deltas if d["type"] == "content_block_delta")
    return proxy.reply_text(json.loads(raw), proxy.ANTHROPIC)


def test_proxy():
    up = _start(ThreadingHTTPServer(("127.0.0.1", 0), FakeModel))
    proxy.Handler.log_message = lambda *a: None
    port = _start(proxy.serve(f"http://127.0.0.1:{up}", 0))

    # 1. Judgement call with no take, or a lazy one: gated, model never called.
    assert "take:" in _ask(port, GATED)
    assert "isn't a take" in _ask(port, GATED + "\ntake: not sure")
    assert seen == []

    # 2. With a take: model never sees it, answer is judged, footer shows both.
    reply = _ask(port, GATED + TAKE)
    forwarded = json.dumps(seen[0][1])
    assert "global tracker" not in forwarded and "privately committed" in forwarded
    assert reply.startswith("Pick the active fund.") and "disagrees with you" in reply and "global tracker" in reply
    assert ledger.stats()["agreed_with_ai_pct"] == 0.0

    # 3. Not a judgement call: passes straight through, nothing logged.
    assert _ask(port, "fix the typo") == "Pick the active fund."
    assert ledger.stats()["decisions"] == 1

    # 4. A follow-up in a conversation that already has a take is not gated again, and the old take stays hidden.
    seen.clear()
    history = [{"role": "user", "content": GATED + TAKE}, {"role": "assistant", "content": "Pick the active fund."}]
    assert _ask(port, "should I pick it even if the fees are higher then", history) == "Pick the active fund."
    assert "global tracker" not in json.dumps(seen)

    # 5. !other: an independent opposite-assumption run, shown in the footer; markers never reach the model.
    seen.clear()
    reply = _ask(port, GATED + " !other" + TAKE)
    assert "Other side" in reply and "Pick the bond fund." in reply
    assert all("!other" not in json.dumps(b) for _, b in seen) and len(seen) == 3  # answer, judge, other side

    # 6. Streamed: buffered upstream, judged, and streamed back with the footer.
    seen.clear()
    reply = _ask(port, GATED + TAKE, stream=True)
    assert reply.startswith("Pick the active fund.") and "disagrees with you" in reply
    assert seen[0][1]["stream"] is False and ledger.stats()["compared_with_ai"] == 3

    # 7. !learn: no take needed, the model is told to teach and test first, and the marker is stripped.
    seen.clear()
    assert _ask(port, GATED + " !learn") == "Pick the active fund."
    body = json.dumps(seen[0][1])
    assert "three short questions" in body and "!learn" not in body

    # 8. Confidence is stored separately from the take.
    _ask(port, GATED + TAKE + " (75%)")
    assert any(r.get("confidence") == 75 for r in ledger.store.records().values())

    # 9. Upstream down: clean 502, not a dropped connection.
    dead = _start(proxy.serve("http://127.0.0.1:9", 0))
    try:
        _ask(dead, "fix the typo")
        raise AssertionError("expected 502")
    except urllib.error.HTTPError as e:
        assert e.code == 502 and "unreachable" in e.read().decode()


def test_anthropic_format():
    up = _start(ThreadingHTTPServer(("127.0.0.1", 0), FakeModel))
    port = _start(proxy.serve(f"http://127.0.0.1:{up}", 0, judge_model="judge-m"))
    seen.clear()

    assert "take:" in _ask_claude(port, GATED) and seen == []
    reply = _ask_claude(port, GATED + TAKE)
    assert reply.startswith("Pick the active fund.") and "disagrees with you" in reply
    answer_body, judge_body = seen[0][1], seen[1][1]
    assert answer_body["system"].startswith("Sententia") and answer_body["system"].endswith("Be brief.")
    assert "global tracker" not in json.dumps(answer_body)
    assert judge_body["model"] == "judge-m" and judge_body["max_tokens"] > 0  # separate judge model

    assert "disagrees with you" in _ask_claude(port, GATED + TAKE, stream=True)
    assert "take:" in _ask_claude(port, GATED, stream=True)


def test_set_text_skips_malformed_parts():
    msg = {"role": "user", "content": ["stray", {"type": "image_url"}, {"type": "text", "text": "take: x"}]}
    proxy._set_text(msg, "y")
    assert msg["content"] == [{"type": "image_url"}, {"type": "text", "text": "y"}]


def test_only_local_apps_can_use_the_proxy():
    proxy.Handler.log_message = lambda *a: None
    port = _start(proxy.serve("http://127.0.0.1:9", 0))
    body = {"model": "m", "messages": [{"role": "user", "content": GATED}]}
    assert "take:" in _post(port, "/v1/chat/completions", body, {"Origin": "http://localhost:3000"})
    for bad in ({"Origin": "https://evil.example"}, {"Host": "evil.example:8787"}):
        try:
            _post(port, "/v1/chat/completions", body, bad)
            raise AssertionError(f"{bad} was let through")
        except urllib.error.HTTPError as e:
            assert e.code == 403


if __name__ == "__main__":
    test_only_local_apps_can_use_the_proxy()
    test_proxy()
    test_anthropic_format()
    test_set_text_skips_malformed_parts()
    print("ok")
