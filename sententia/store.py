"""Storage: an append-only JSONL event log, folded into one record per decision on read.

Swap this module to change the backend (SQLite, a team server); nothing else touches the file.
"""
import json
import os
import sys
import time
from pathlib import Path


HOME_DIR = Path.home() / ".sententia"
OLD_HOME_DIR = Path.home() / ".judgement-gate"  # where logs lived before the rename


def path() -> Path:
    if "SENTENTIA_LOG" in os.environ:
        return Path(os.environ["SENTENTIA_LOG"])
    if OLD_HOME_DIR.is_dir() and not HOME_DIR.exists():
        OLD_HOME_DIR.rename(HOME_DIR)  # carry an existing record over to the new name, once
    return HOME_DIR / "log.jsonl"


def append(event: dict) -> None:
    p = path()
    p.parent.mkdir(parents=True, exist_ok=True)
    # shortcut: no file lock. One short line per O_APPEND write is safe enough for one user; lock for a team server.
    with p.open("a") as f:
        f.write(json.dumps({"ts": time.time(), **event}) + "\n")


DECISION_EVENTS = ("commit", "ai", "final", "resolve")  # skips and drills are logged too, but aren't decisions
# The log can come from the browser extension's download, so fields are checked before anything uses them.
FIELDS = {
    "take": lambda v: isinstance(v, str),
    "confidence": lambda v: type(v) is int and 0 <= v <= 100,
    "agrees": lambda v: v is None or type(v) is bool,
    "final": lambda v: v in ("kept", "partway", "switched"),
    "winner": lambda v: v in ("me", "ai", "both", "neither"),
}


def events() -> list[dict]:
    """Every valid event in the log, oldest first."""
    p = path()
    if not p.exists():
        return []
    out = []
    for n, line in enumerate(p.read_text().splitlines(), 1):
        e = _parse(line)
        if e is None:
            if line.strip():
                print(f"sen: skipping unreadable line {n} in {p}", file=sys.stderr)
            continue
        out.append(e)
    return out


def records() -> dict[str, dict]:
    """One record per decision, folding its commit, ai, final and resolve events together."""
    out: dict[str, dict] = {}
    for e in events():
        if e.get("event") not in DECISION_EVENTS:
            continue
        r = out.setdefault(e["id"], {"created": e["ts"]})
        r.update({k: v for k, v in e.items() if k != "event"})
    return out


def _parse(line: str) -> dict | None:
    """One event, or None if the line is blank or not a valid event (e.g. a half-written line after a crash)."""
    try:
        e = json.loads(line)
    except json.JSONDecodeError:
        return None
    ok = isinstance(e, dict) and isinstance(e.get("id"), str) and isinstance(e.get("ts"), (int, float))
    return e if ok and all(check(e[k]) for k, check in FIELDS.items() if k in e) else None


def enabled() -> bool:
    """False after `sen off`: every adapter lets prompts through untouched."""
    return not _off_flag().exists()


def set_enabled(on: bool) -> None:
    flag = _off_flag()
    if on:
        flag.unlink(missing_ok=True)
        return
    flag.parent.mkdir(parents=True, exist_ok=True)
    flag.touch()


def _off_flag() -> Path:
    return path().with_name("off")
