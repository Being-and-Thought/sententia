"""Proxy adapter: hard enforcement for any model or app that lets you set a base URL.

Speaks both OpenAI (/v1/chat/completions) and Anthropic (/v1/messages). On each chat request the proxy:
- answers a judgement call that has no take (or a lazy one) with the gate message; the model is never called,
- strips your take before forwarding, so the model can't just agree with you,
- asks a judge model whether the answer agreed with your take, logs it, and shows both under the answer,
- before work goes out, asks what a critic would attack, then has the model read it as a critic would.
The judge is the independent one in sententia/judge.py if that is set up, otherwise SENTENTIA_JUDGE_MODEL
(or the same model) on the same upstream.
Everything else (/v1/models, embeddings, token counting...) passes straight through.
"""
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .. import judge, ledger, prompts, store, trigger

OPENAI, ANTHROPIC = "openai", "anthropic"
FORWARD_HEADERS = {"authorization", "content-type", "openai-organization", "openai-project", "http-referer",
                   "x-title", "x-api-key", "anthropic-version", "anthropic-beta"}
MAX_REQUEST_BYTES = 20 * 1024 * 1024  # room for a few inline images
MAX_UPSTREAM_BYTES = 20 * 1024 * 1024
UPSTREAM_TIMEOUT_S = 600
EXTRA_MAX_TOKENS = 1024  # Anthropic requires max_tokens on the judge and other-side calls
RELAY_CHUNK = 8192
LOCAL_HOSTS = ("127.0.0.1", "localhost")


def _hostname(value: str) -> str:
    """'localhost' from 'localhost:8787' or 'http://localhost:3000'."""
    return urllib.parse.urlsplit(value if "//" in value else "//" + value).hostname or ""


def api_format(path: str) -> str | None:
    p = path.split("?")[0].rstrip("/")
    if p.endswith("/chat/completions"):
        return OPENAI
    if p.endswith("/messages"):
        return ANTHROPIC
    return None


def _text(content) -> str:
    if isinstance(content, str):
        return content
    if not isinstance(content, list):
        return ""
    return "\n".join(p.get("text", "") for p in content if isinstance(p, dict) and p.get("type") == "text")


def _set_text(msg: dict, text: str) -> None:
    if isinstance(msg["content"], str):
        msg["content"] = text
    else:  # multimodal: keep images etc., replace the text parts
        msg["content"] = [p for p in msg["content"] if isinstance(p, dict) and p.get("type") != "text"] + [
            {"type": "text", "text": text}]


REPLIES = {"needs_attack": prompts.REVIEW_GATE, "weak_attack": prompts.WEAK_ATTACK, "weak_take": prompts.WEAK_TAKE}


def gate(body: dict) -> tuple:
    """Decision on a chat request (either format; messages share a shape):
    ('reply', text) | ('pass', body) | ('learn', body) | ('review', body)
    | ('forward', body, did, take, other_side_wanted)."""
    users = [m for m in body.get("messages", []) if isinstance(m, dict) and m.get("role") == "user"]
    if not users or not store.enabled():
        return "pass", body
    last = _text(users[-1].get("content"))
    status, take = trigger.check(last)
    follow_up = any(trigger.has_marker(_text(m.get("content"))) for m in users[:-1])
    if status == "skip" and trigger.SKIP in last:
        ledger.skip("proxy")
    if status == "wrong":
        ledger.misfire("proxy")
    if status == "needs_take" and not follow_up and not ledger.steps_back():
        return "reply", prompts.GATE_MESSAGE + prompts.PROXY_WAYS_OUT
    if status in REPLIES:
        return "reply", REPLIES[status] + prompts.PROXY_WAYS_OUT
    take, confidence = trigger.split_confidence(take) if status == "has_take" else (take, None)
    if status == "has_take" and confidence is None and ledger.needs_confidence():
        return "reply", prompts.FIRM_TAKE + prompts.PROXY_WAYS_OUT
    for m in users:  # hide every take, objection and marker in the conversation, not just the latest
        t = _text(m.get("content"))
        if trigger.has_marker(t) or trigger.OTHER in t:
            _set_text(m, trigger.strip_markers(t))
    if status == "learn":
        return "learn", body
    if status == "has_attack":
        return "review", body
    if status != "has_take":
        return "pass", body
    did = ledger.commit(last, take, source="proxy", confidence=confidence)
    other = trigger.wants_other(last) or os.environ.get("SENTENTIA_OTHER_SIDE") == "1"
    return "forward", body, did, take, other


def with_system(body: dict, fmt: str, text: str) -> dict:
    """A copy of body with text added ahead of the client's own system prompt."""
    out = dict(body)
    if fmt == OPENAI:
        out["messages"] = [{"role": "system", "content": text}, *body["messages"]]
        return out
    own = body.get("system")
    if isinstance(own, list):
        out["system"] = [{"type": "text", "text": text}, *own]
    else:
        out["system"] = text + ("\n\n" + own if isinstance(own, str) and own else "")
    return out


def extra_request(fmt: str, model: str, system: str | None, user: str) -> dict:
    """Body for a one-shot, non-streamed call (judge or other side)."""
    if fmt == OPENAI:
        msgs = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": user}]
        return {"model": model, "messages": msgs}
    body = {"model": model, "max_tokens": EXTRA_MAX_TOKENS, "messages": [{"role": "user", "content": user}]}
    if system:
        body["system"] = system
    return body


def reply_text(out, fmt: str) -> str | None:
    """The assistant text of a non-streamed response, or None if the response isn't the expected shape."""
    if not isinstance(out, dict):
        return None
    if fmt == ANTHROPIC:
        blocks = out.get("content")
        return _text(blocks) if isinstance(blocks, list) else None
    try:
        content = out["choices"][0]["message"].get("content")
    except (KeyError, IndexError, TypeError, AttributeError):
        return None
    return content if isinstance(content, str) else ""


def append_text(out: dict, fmt: str, text: str) -> None:
    if fmt == ANTHROPIC:
        out["content"].append({"type": "text", "text": text})
        return
    msg = out["choices"][0]["message"]
    msg["content"] = (msg.get("content") or "") + text


def completion(fmt: str, model: str, text: str) -> dict:
    now = int(time.time() * 1000)
    if fmt == ANTHROPIC:
        return {"id": f"msg_jg{now}", "type": "message", "role": "assistant", "model": model,
                "content": [{"type": "text", "text": text}], "stop_reason": "end_turn", "stop_sequence": None,
                "usage": {"input_tokens": 0, "output_tokens": 0}}
    return {
        "id": f"jg-{now}", "object": "chat.completion", "created": now // 1000, "model": model,
        "choices": [{"index": 0, "message": {"role": "assistant", "content": text}, "finish_reason": "stop"}],
        "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
    }


def sse(fmt: str, model: str, text: str) -> bytes:
    """A whole answer as one streamed event sequence, for clients that asked for stream=true."""
    if fmt == ANTHROPIC:
        start = completion(fmt, model, "")
        start["content"], start["stop_reason"] = [], None
        events = [
            ("message_start", {"type": "message_start", "message": start}),
            ("content_block_start", {"type": "content_block_start", "index": 0,
                                     "content_block": {"type": "text", "text": ""}}),
            ("content_block_delta", {"type": "content_block_delta", "index": 0,
                                     "delta": {"type": "text_delta", "text": text}}),
            ("content_block_stop", {"type": "content_block_stop", "index": 0}),
            ("message_delta", {"type": "message_delta", "delta": {"stop_reason": "end_turn", "stop_sequence": None},
                               "usage": {"output_tokens": 0}}),
            ("message_stop", {"type": "message_stop"}),
        ]
        return "".join(f"event: {e}\ndata: {json.dumps(d)}\n\n" for e, d in events).encode()

    def chunk(delta, finish):
        c = {"id": "jg", "object": "chat.completion.chunk", "created": int(time.time()), "model": model,
             "choices": [{"index": 0, "delta": delta, "finish_reason": finish}]}
        return f"data: {json.dumps(c)}\n\n"
    return (chunk({"role": "assistant", "content": text}, None) + chunk({}, "stop") + "data: [DONE]\n\n").encode()


class Handler(BaseHTTPRequestHandler):
    upstream = "https://api.openai.com"
    judge_model: str | None = None

    def _call(self, method: str, data: bytes | None, path: str | None = None):
        headers = {k: v for k, v in self.headers.items() if k.lower() in FORWARD_HEADERS}
        req = urllib.request.Request(self.upstream + (path or self.path), data=data, method=method, headers=headers)
        try:
            return urllib.request.urlopen(req, timeout=UPSTREAM_TIMEOUT_S)
        except urllib.error.HTTPError as e:
            return e

    def _send(self, status: int, body: bytes, ctype: str = "application/json") -> None:
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _error(self, status: int, message: str) -> None:
        self._send(status, json.dumps({"error": {"message": f"Sententia: {message}"}}).encode())

    def _relay(self, resp) -> None:
        """Stream the upstream response back unchanged (works for SSE too); ends when upstream closes."""
        self.send_response(resp.status)
        self.send_header("Content-Type", resp.headers.get("Content-Type", "application/json"))
        self.end_headers()
        while chunk := resp.read1(RELAY_CHUNK) if hasattr(resp, "read1") else resp.read(RELAY_CHUNK):
            self.wfile.write(chunk)
            self.wfile.flush()

    def _guarded(self, fn) -> None:
        """Turn an unreachable upstream into a clean 502 instead of a dropped connection."""
        try:
            fn()
        except urllib.error.URLError as e:
            self._error(502, f"upstream {self.upstream} unreachable: {e.reason}")

    def _local(self) -> bool:
        """Only local apps may use the proxy. A web page can send requests to localhost too, so a request from a
        browser tab on another site (its Origin) or through a hostname pointed at this machine (its Host) is refused."""
        sources = [self.headers.get("Host", ""), *([self.headers["Origin"]] if "Origin" in self.headers else [])]
        if any(_hostname(s) not in LOCAL_HOSTS for s in sources):
            self._error(403, "only apps on this computer can use the proxy")
            return False
        return True

    def do_GET(self):
        if self._local():
            self._guarded(lambda: self._relay(self._call("GET", None)))

    def do_POST(self):
        if self._local():
            self._guarded(self._post)

    def _post(self):
        length = self.headers.get("Content-Length") or "0"
        if not length.isdigit():
            return self._error(400, "bad Content-Length")
        size = int(length)
        if size > MAX_REQUEST_BYTES:
            return self._error(413, f"request over {MAX_REQUEST_BYTES} bytes")
        raw = self.rfile.read(size)
        fmt = api_format(self.path)
        if fmt is None:
            return self._relay(self._call("POST", raw))
        try:
            body = json.loads(raw)
        except json.JSONDecodeError:
            return self._error(400, "request body is not JSON")
        if not isinstance(body, dict) or not isinstance(body.get("messages"), list):
            return self._relay(self._call("POST", raw))
        model, stream = str(body.get("model", "")), body.get("stream") is True
        decision = gate(body)
        if decision[0] == "reply":
            if stream:
                return self._send(200, sse(fmt, model, decision[1]), "text/event-stream")
            return self._send(200, json.dumps(completion(fmt, model, decision[1])).encode())
        if decision[0] == "pass":
            return self._relay(self._call("POST", json.dumps(body).encode()))
        if decision[0] in ("learn", "review"):
            system = prompts.LEARN_FIRST if decision[0] == "learn" else prompts.HIDDEN_REVIEW
            return self._relay(self._call("POST", json.dumps(with_system(body, fmt, system)).encode()))
        self._judged(fmt, model, stream, *decision[1:])

    def _judged(self, fmt: str, model: str, stream: bool, body: dict, did: str, take: str, other: bool) -> None:
        """Forward a committed decision, judge the answer, and reply with the footer underneath."""
        fwd = with_system(body, fmt, prompts.HIDDEN_TAKE_RULES)
        # shortcut: gated answers are buffered so they can be judged, so they arrive all at once, not token by token.
        fwd["stream"] = False
        fwd.pop("stream_options", None)
        resp = self._call("POST", json.dumps(fwd).encode())
        data = resp.read(MAX_UPSTREAM_BYTES + 1)
        if resp.status != 200 or len(data) > MAX_UPSTREAM_BYTES:
            return self._send(resp.status if resp.status != 200 else 502, data[:MAX_UPSTREAM_BYTES])
        try:
            out = json.loads(data)
        except json.JSONDecodeError:
            return self._error(502, "upstream returned a non-JSON answer")
        answer = reply_text(out, fmt)
        if answer is None:
            return self._error(502, "upstream answer was not in the expected format")
        agrees, judged_by = self._judge(fmt, model, take, answer)
        # shortcut: sequential extra calls. Run them in threads if latency matters.
        other_side = self._other_side(fmt, body) if other else None
        ledger.record_ai(did, answer, agrees, judged_by)
        tail = prompts.footer(take, did, agrees, other_side)
        if stream:
            return self._send(200, sse(fmt, model, answer + tail), "text/event-stream")
        append_text(out, fmt, tail)
        self._send(200, json.dumps(out).encode())

    def _ask(self, fmt: str, body: dict) -> str | None:
        """One extra non-streamed call. None on any failure: extras never break the main answer."""
        try:
            r = self._call("POST", json.dumps(body).encode())
            if r.status != 200:
                return None
            return reply_text(json.loads(r.read(MAX_UPSTREAM_BYTES)), fmt)
        except (urllib.error.URLError, json.JSONDecodeError, OSError):
            return None

    def _other_side(self, fmt: str, body: dict) -> str | None:
        """An independent run told the obvious answer is wrong; it never sees the first answer."""
        other = with_system(body, fmt, prompts.OTHER_SIDE)
        other["stream"] = False
        other.pop("stream_options", None)
        return self._ask(fmt, other)

    def _judge(self, fmt: str, model: str, take: str, answer: str) -> tuple[bool | None, str]:
        """Did the answer agree with the user's take, and who decided? The independent judge if it is set up,
        else a separate judge model on this upstream, else the answering model itself."""
        if judge.config() is not None:
            return judge.agrees(take, answer), "judge"
        user = prompts.JUDGE.format(take=take, answer=answer[:judge.MAX_ANSWER_CHARS])
        word = self._ask(fmt, extra_request(fmt, self.judge_model or model, None, user))
        return judge.verdict(word), "judge" if self.judge_model else "self"


def serve(upstream: str, port: int, judge_model: str | None = None) -> ThreadingHTTPServer:
    handler = type("GateHandler", (Handler,), {"upstream": upstream.rstrip("/"), "judge_model": judge_model})
    return ThreadingHTTPServer(("127.0.0.1", port), handler)  # localhost only: it forwards your API key


def main() -> None:
    upstream = os.environ.get("SENTENTIA_UPSTREAM", "https://api.openai.com")
    port_s = os.environ.get("SENTENTIA_PORT", "8787")
    if not port_s.isdigit() or not 0 < int(port_s) < 65536:
        raise SystemExit(f"SENTENTIA_PORT must be a port number, got {port_s!r}")
    judge = os.environ.get("SENTENTIA_JUDGE_MODEL") or None
    print(f"Sententia proxy: http://127.0.0.1:{port_s} -> {upstream}" + (f" (judge: {judge})" if judge else ""))
    serve(upstream, int(port_s), judge).serve_forever()


if __name__ == "__main__":
    main()
