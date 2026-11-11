"""Independent judge: a separate model decides whether the AI's answer agreed with the user's take, so the model
that answered never marks its own work. Ideally it comes from a different provider to the one being judged.

Set these to use any OpenAI-compatible endpoint (OpenAI, Gemini, OpenRouter, a local model):
  JUDGEMENT_GATE_JUDGE_URL    base URL, e.g. https://generativelanguage.googleapis.com/v1beta/openai
  JUDGEMENT_GATE_JUDGE_KEY    API key for that endpoint (optional for a local model)
  JUDGEMENT_GATE_JUDGE_MODEL  model name
"""
import json
import os
import sys
import urllib.error
import urllib.request

from . import prompts

TIMEOUT_S = 60
MAX_ANSWER_CHARS = 4000
MAX_RESPONSE_BYTES = 1024 * 1024
LOCAL_PREFIXES = ("http://127.0.0.1", "http://localhost", "http://[::1]")


def config() -> tuple[str, str, str] | None:
    """(url, key, model) if an independent judge is set up, else None."""
    url = os.environ.get("JUDGEMENT_GATE_JUDGE_URL", "").strip().rstrip("/")
    model = os.environ.get("JUDGEMENT_GATE_JUDGE_MODEL", "").strip()
    if not url or not model:
        return None
    if not url.startswith("https://") and not url.startswith(LOCAL_PREFIXES):
        # The key would travel in clear text, so refuse rather than send it.
        print("judgement-gate: JUDGEMENT_GATE_JUDGE_URL must use https (or be a local address)", file=sys.stderr)
        return None
    return url, os.environ.get("JUDGEMENT_GATE_JUDGE_KEY", "").strip(), model


def verdict(word: str | None) -> bool | None:
    """True for yes, False for no, None for anything else."""
    w = (word or "").strip().lower()
    return True if w.startswith("yes") else False if w.startswith("no") else None


def agrees(take: str, answer: str) -> bool | None:
    """Ask the independent judge. None if it isn't set up or the call fails, so the caller records nothing."""
    cfg = config()
    if cfg is None:
        return None
    url, key, model = cfg
    content = prompts.JUDGE.format(take=take, answer=answer[:MAX_ANSWER_CHARS])
    body = json.dumps({"model": model, "messages": [{"role": "user", "content": content}]}).encode()
    headers = {"Content-Type": "application/json", **({"Authorization": f"Bearer {key}"} if key else {})}
    req = urllib.request.Request(url + "/chat/completions", data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:
            out = json.loads(resp.read(MAX_RESPONSE_BYTES))
        return verdict(out["choices"][0]["message"]["content"])
    except (urllib.error.URLError, OSError, json.JSONDecodeError, KeyError, IndexError, TypeError, AttributeError) as e:
        print(f"judgement-gate: the judge call failed: {e}", file=sys.stderr)
        return None
