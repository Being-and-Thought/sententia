"""Storage: an append-only JSONL event log, folded into one record per decision on read.

Swap this module to change the backend (SQLite, a team server); nothing else touches the file.
"""
import json
import os
import sys
import time
from pathlib import Path


HOME_DIR = Path.home() / ".sententia"
MAX_LOG_BYTES = 5_000_000  # past this the oldest events are dropped, like the extension's 5,000-event cap
MAX_IMPORT_BYTES = 20_000_000
# Files Sententia writes next to the log, removed by clear(). The on/off flag is a setting, so it stays.
OWN_FILES = ("held.json", "report.html", "team-report.html")


def path() -> Path:
    if "SENTENTIA_LOG" in os.environ:
        return Path(os.environ["SENTENTIA_LOG"])
    return HOME_DIR / "log.jsonl"


def append(event: dict) -> None:
    p = path()
    p.parent.mkdir(parents=True, exist_ok=True)
    # shortcut: no file lock. One short line per O_APPEND write is safe enough for one user; lock for a team server.
    with p.open("a") as f:
        f.write(json.dumps({"ts": time.time(), **event}) + "\n")
    if p.stat().st_size > MAX_LOG_BYTES:
        _trim(p)


def _trim(p: Path) -> None:
    """Keep the newest lines that fit in half the size limit, so trimming happens rarely."""
    kept, size = [], 0
    for line in reversed(p.read_text().splitlines(keepends=True)):
        size += len(line.encode())
        if size > MAX_LOG_BYTES // 2:
            break
        kept.append(line)
    _replace(p, "".join(reversed(kept)))


def _replace(p: Path, text: str) -> None:
    """Write the whole log at once, so a crash part-way leaves the old file intact."""
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(text)
    os.replace(tmp, p)


def merge(path_in: Path) -> int:
    """Add the valid events from another log, such as the extension's download, skipping ones already here.
    Returns how many were added."""
    if path_in.stat().st_size > MAX_IMPORT_BYTES:
        raise ValueError(f"{path_in} is larger than {MAX_IMPORT_BYTES // 1_000_000} MB, so it isn't a Sententia log")
    existing = events()
    seen = {_key(e) for e in existing}
    new = []
    for e in filter(None, map(_parse, path_in.read_text().splitlines())):
        if _key(e) not in seen:
            seen.add(_key(e))
            new.append(e)
    if new:
        p = path()
        p.parent.mkdir(parents=True, exist_ok=True)
        merged = sorted(existing + new, key=lambda e: e["ts"])
        _replace(p, "".join(json.dumps(e) + "\n" for e in merged))
    return len(new)


def _key(e: dict) -> tuple:
    return e.get("event"), e["id"], e["ts"]


def clear() -> None:
    """Delete the whole record and the files made from it."""
    p = path()
    for f in (p, *(p.with_name(name) for name in OWN_FILES)):
        f.unlink(missing_ok=True)


# After reading the answer: kept your own view, moved partway towards the AI's, or switched to it.
FINALS = ("kept", "partway", "switched")
DECISION_EVENTS = ("commit", "ai", "final")  # skips, misfires and drills are logged too; older logs
# may hold "resolve" events (who turned out right), which are no longer recorded and are ignored
VOID = "void"  # removes a decision from the record, for one saved by mistake
# The log can come from the browser extension's download, so fields are checked before anything uses them.
FIELDS = {
    "take": lambda v: isinstance(v, str),
    "confidence": lambda v: type(v) is int and 0 <= v <= 100,
    "agrees": lambda v: v is None or type(v) is bool,
    "final": lambda v: v in FINALS,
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
    """One record per decision, folding its commit, ai and final events together."""
    out: dict[str, dict] = {}
    log = events()
    void = {e["id"] for e in log if e.get("event") == VOID}
    for e in log:
        if e.get("event") not in DECISION_EVENTS or e["id"] in void:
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
