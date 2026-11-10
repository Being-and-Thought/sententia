"""Ledger: the decision lifecycle (commit -> AI answer -> resolve) and calibration stats."""
import time
import uuid

from . import store

WINNERS = ("me", "ai", "both", "neither")
OVERDUE_DAYS = 7
MAX_REMINDER_IDS = 5


def commit(task: str, take: str, source: str = "unknown", session: str | None = None) -> str:
    """Record the human's take before seeing the AI's answer. Returns the decision id."""
    if not take.strip():
        raise ValueError("take must not be empty")
    did = uuid.uuid4().hex[:8]
    event = {"event": "commit", "id": did, "task": task[:500], "take": take[:1000], "source": source}
    if session:
        event["session"] = session
    store.append(event)
    return did


def recent_in_session(session: str, within_s: float) -> bool:
    """True if this session committed a take in the last within_s seconds (a follow-up, not a new decision)."""
    cutoff = time.time() - within_s
    return any(r.get("session") == session and r["created"] >= cutoff for r in store.records().values())


def overdue(days: float = OVERDUE_DAYS) -> list[str]:
    """Ids of decisions older than `days` with no outcome yet, oldest first, capped for display."""
    cutoff = time.time() - days * 86400
    old = sorted((r for r in store.records().values() if "winner" not in r and r["created"] < cutoff),
                 key=lambda r: r["created"])
    return [r["id"] for r in old][:MAX_REMINDER_IDS]


def record_ai(did: str, ai_answer: str, agrees: bool | None) -> None:
    """Record the AI's answer. agrees=None when it could not be judged; it is left out of stats."""
    _need(did)
    store.append({"event": "ai", "id": did, "ai_answer": ai_answer[:1000], "agrees": agrees})


def resolve(did: str, winner: str) -> None:
    if winner not in WINNERS:
        raise ValueError(f"winner must be one of {', '.join(WINNERS)}")
    _need(did)
    store.append({"event": "resolve", "id": did, "winner": winner})


def stats() -> dict:
    rs = list(store.records().values())
    compared = [r for r in rs if r.get("agrees") is not None]
    disagreed = [r for r in compared if not r["agrees"] and "winner" in r]
    won = sum(r["winner"] == "me" for r in disagreed)
    return {
        "decisions": len(rs),
        "compared_with_ai": len(compared),
        "agreed_with_ai_pct": _pct(sum(r["agrees"] for r in compared), len(compared)),
        "resolved_disagreements": len(disagreed),
        "you_right_when_disagreeing_pct": _pct(won, len(disagreed)),
        "unresolved": [r["id"] for r in rs if "winner" not in r],
    }


def _need(did: str) -> None:
    if did not in store.records():
        raise KeyError(f"no decision with id {did}")


def _pct(n: int, d: int) -> float | None:
    return round(100 * n / d, 1) if d else None
