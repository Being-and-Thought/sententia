"""Storage: an append-only JSONL event log, folded into one record per decision on read.

Swap this module to change the backend (SQLite, a team server); nothing else touches the file.
"""
import json
import os
import time
from pathlib import Path


def path() -> Path:
    return Path(os.environ.get("JUDGEMENT_GATE_LOG", Path.home() / ".judgement-gate" / "log.jsonl"))


def append(event: dict) -> None:
    p = path()
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a") as f:
        f.write(json.dumps({"ts": time.time(), **event}) + "\n")


def records() -> dict[str, dict]:
    out: dict[str, dict] = {}
    p = path()
    if not p.exists():
        return out
    for line in p.read_text().splitlines():
        if line.strip():
            e = json.loads(line)
            r = out.setdefault(e["id"], {"created": e["ts"]})
            r.update({k: v for k, v in e.items() if k != "event"})
    return out
