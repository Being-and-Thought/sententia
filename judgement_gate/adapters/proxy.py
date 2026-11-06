"""OpenAI-compatible proxy adapter: hard enforcement for any model or app that lets you set a base URL.

Point the client at http://127.0.0.1:8787/v1 instead of the provider. On each chat completion the proxy:
- answers a judgement call that has no take with the gate message (the model is never called),
- strips your take before forwarding, so the model can't just agree with you,
- asks the model whether its answer agreed with your take, logs it, and shows both under the answer.
Everything else (/v1/models, embeddings...) passes straight through.
"""
import json
import os
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .. import ledger, prompts, trigger

FORWARD_HEADERS = {"authorization", "content-type", "openai-organization", "openai-project", "http-referer", "x-title"}


def _text(content) -> str:
    if isinstance(content, str):
        return content
    return "\n".join(p.get("text", "") for p in content or [] if p.get("type") == "text")


def _set_text(msg: dict, text: str) -> None:
    if isinstance(msg["content"], str):
        msg["content"] = text
    else:  # multimodal: keep images etc., replace the text parts
        msg["content"] = [p for p in msg["content"] if p.get("type") != "text"] + [{"type": "text", "text": text}]


def gate(body: dict) -> tuple:
    """Pure decision on a chat request:
    ('reply', text) | ('pass', body) | ('forward', body, did, take, other_side_wanted)."""
    users = [m for m in body.get("messages", []) if m.get("role") == "user"]
    if not users:
        return "pass", body
    last = _text(users[-1]["content"])
    status, take = trigger.check(last)
    if status == "needs_take":
        return "reply", prompts.GATE_MESSAGE
    for m in users:  # hide every take and marker in the conversation, not just the latest
        t = _text(m["content"])
        if trigger.TAKE.search(t) or trigger.OTHER in t:
            _set_text(m, trigger.strip_markers(t))
    if status == "skip":
        return "pass", body
    did = ledger.commit(last, take, source="proxy")
    other = trigger.wants_other(last) or os.environ.get("JUDGEMENT_GATE_OTHER_SIDE") == "1"
    body["messages"] = [{"role": "system", "content": prompts.HIDDEN_TAKE_RULES}, *body["messages"]]
    return "forward", body, did, take, other


def _completion(model: str, text: str) -> dict:
    return {
        "id": f"jg-{int(time.time() * 1000)}", "object": "chat.completion", "created": int(time.time()), "model": model,
        "choices": [{"index": 0, "message": {"role": "assistant", "content": text}, "finish_reason": "stop"}],
        "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
    }


def _sse(model: str, text: str) -> bytes:
    def chunk(delta, finish):
        c = {"id": "jg", "object": "chat.completion.chunk", "created": int(time.time()), "model": model,
             "choices": [{"index": 0, "delta": delta, "finish_reason": finish}]}
        return f"data: {json.dumps(c)}\n\n"
    return (chunk({"role": "assistant", "content": text}, None) + chunk({}, "stop") + "data: [DONE]\n\n").encode()


class Handler(BaseHTTPRequestHandler):
    upstream = "https://api.openai.com"

    def _call(self, method: str, data: bytes | None):
        headers = {k: v for k, v in self.headers.items() if k.lower() in FORWARD_HEADERS}
        req = urllib.request.Request(self.upstream + self.path, data=data, method=method, headers=headers)
        try:
            return urllib.request.urlopen(req, timeout=600)
        except urllib.error.HTTPError as e:
            return e

    def _send(self, status: int, body: bytes, ctype: str = "application/json") -> None:
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _relay(self, resp) -> None:
        """Stream the upstream response back unchanged (works for SSE too)."""
        self.send_response(resp.status)
        self.send_header("Content-Type", resp.headers.get("Content-Type", "application/json"))
        self.end_headers()
        while chunk := resp.read1(8192) if hasattr(resp, "read1") else resp.read(8192):
            self.wfile.write(chunk)
            self.wfile.flush()

    def _guarded(self, fn) -> None:
        """Turn an unreachable upstream into a clean 502 instead of a dropped connection."""
        try:
            fn()
        except urllib.error.URLError as e:
            err = {"error": {"message": f"Judgement Gate: upstream {self.upstream} unreachable: {e.reason}"}}
            self._send(502, json.dumps(err).encode())

    def do_GET(self):
        self._guarded(lambda: self._relay(self._call("GET", None)))

    def do_POST(self):
        self._guarded(self._post)

    def _post(self):
        raw = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if not self.path.rstrip("/").endswith("/chat/completions"):
            return self._relay(self._call("POST", raw))
        body = json.loads(raw)
        model, stream = body.get("model", ""), body.get("stream", False)
        decision = gate(body)
        if decision[0] == "reply":
            if stream:
                return self._send(200, _sse(model, decision[1]), "text/event-stream")
            return self._send(200, json.dumps(_completion(model, decision[1])).encode())
        resp = self._call("POST", json.dumps(decision[1]).encode())
        if decision[0] == "pass" or stream or resp.status != 200:
            # ponytail: streamed gated answers aren't judged or footered. Buffer the SSE if that matters.
            return self._relay(resp)
        _, fwd, did, take, other = decision
        out = json.loads(resp.read())
        msg = out["choices"][0]["message"]
        answer = msg.get("content") or ""
        agrees = self._judge(model, take, answer)
        # ponytail: sequential extra calls. Run them in threads if latency matters.
        other_side = None
        if other:  # an independent run, told the obvious answer is wrong; it never sees the first answer
            other_side = self._ask(model, [{"role": "system", "content": prompts.OTHER_SIDE}, *fwd["messages"][1:]])
        ledger.record_ai(did, answer, agrees)
        msg["content"] = answer + prompts.footer(take, did, agrees, other_side)
        self._send(200, json.dumps(out).encode())

    def _ask(self, model: str, messages: list) -> str | None:
        """One extra non-streamed call to the same model. None on any failure: extras never break the answer."""
        try:
            r = self._call("POST", json.dumps({"model": model, "messages": messages}).encode())
            return json.loads(r.read())["choices"][0]["message"]["content"]
        except Exception:
            return None

    def _judge(self, model: str, take: str, answer: str) -> bool | None:
        """Did the model's answer agree with the user's take?"""
        word = (self._ask(model, [{"role": "user", "content": prompts.JUDGE.format(take=take, answer=answer[:4000])}]) or "").strip().lower()
        return True if word.startswith("yes") else False if word.startswith("no") else None


def serve(upstream: str, port: int) -> ThreadingHTTPServer:
    handler = type("GateHandler", (Handler,), {"upstream": upstream.rstrip("/")})
    return ThreadingHTTPServer(("127.0.0.1", port), handler)  # localhost only: it forwards your API key


def main() -> None:
    upstream = os.environ.get("JUDGEMENT_GATE_UPSTREAM", "https://api.openai.com")
    port = int(os.environ.get("JUDGEMENT_GATE_PORT", "8787"))
    print(f"Judgement Gate proxy: http://127.0.0.1:{port}/v1 -> {upstream}")
    serve(upstream, port).serve_forever()


if __name__ == "__main__":
    main()
