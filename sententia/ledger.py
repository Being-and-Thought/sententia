"""Ledger: the decision lifecycle (commit -> AI answer -> final choice), skips, drills and the stats."""
import time
import uuid

from . import store

FINALS = store.FINALS
# Who decided whether the AI agreed: an independent judge model, the answering model itself, or the user.
JUDGES = ("judge", "self", "person")
INDEPENDENT = ("judge", "person")
MAX_DRILL_TEXT = 1000

# How hard the gate presses, from whether your record shows you using your own judgement (see gate_level).
MIN_LEVEL_FINALS = 5  # final choices after a disagreement before switching counts for anything
MIN_LEVEL_GATED = 10  # gated prompts (views written plus skips) before skipping counts for anything
FIRM_SWITCH_PCT = 60
FIRM_SKIP_PCT = 50
LIGHT_DECISIONS = 20  # a long record: this many views written
LIGHT_SWITCH_PCT = 25
LIGHT_THOUGHT_FIRST_PCT = 90
LIGHT_GAP_S = 24 * 3600  # when the gate steps back, it still asks for a view at most once a day


def _new_id() -> str:
    return uuid.uuid4().hex[:8]


def commit(task: str, take: str, source: str = "unknown", session: str | None = None,
           confidence: int | None = None) -> str:
    """Record the human's take before seeing the AI's answer. Returns the decision id."""
    if not take.strip():
        raise ValueError("take must not be empty")
    if confidence is not None and not 0 <= confidence <= 100:
        raise ValueError("confidence must be between 0 and 100")
    did = _new_id()
    event = {"event": "commit", "id": did, "task": task[:500], "take": take[:1000], "source": source}
    if session:
        event["session"] = session
    if confidence is not None:
        event["confidence"] = confidence
    store.append(event)
    return did


def record_ai(did: str, ai_answer: str, agrees: bool | None, judged_by: str = "self") -> None:
    """Record the AI's answer. agrees=None when it could not be judged; it is left out of stats."""
    if judged_by not in JUDGES:
        raise ValueError(f"judged_by must be one of {', '.join(JUDGES)}")
    _need(did)
    store.append({"event": "ai", "id": did, "ai_answer": ai_answer[:1000], "agrees": agrees, "judged_by": judged_by})


def record_final(did: str, final: str) -> None:
    """After reading the answer: did you keep your own view, move partway, or switch to the AI's?"""
    if final not in FINALS:
        raise ValueError(f"final must be one of {', '.join(FINALS)}")
    _need(did)
    store.append({"event": "final", "id": did, "final": final})


def skip(source: str) -> None:
    """Record that a gated prompt was skipped. Nothing about the prompt is kept."""
    store.append({"event": "skip", "id": _new_id(), "source": source})


def misfire(source: str) -> None:
    """Record that the gate held a prompt that wasn't a judgement call. Nothing about the prompt is kept."""
    store.append({"event": "misfire", "id": _new_id(), "source": source})


def delete(did: str) -> None:
    """Remove one decision from the record. The log is append-only, so this adds an event that hides it."""
    _need(did)
    store.append({"event": store.VOID, "id": did})


def record_drill(case: str, flawed: bool, said_flawed: bool, take: str, objection: str) -> None:
    """One error-drill case: whether the AI answer had a planted mistake, and whether you said it did."""
    store.append({"event": "drill", "id": _new_id(), "case": case[:100], "flawed": flawed,
                  "said_flawed": said_flawed, "take": take[:MAX_DRILL_TEXT], "objection": objection[:MAX_DRILL_TEXT]})


def recent(within_s: float, session: str | None = None) -> bool:
    """True if a take was committed in the last within_s seconds (in this session, if one is given)."""
    cutoff = time.time() - within_s
    return any(r["created"] >= cutoff and (session is None or r.get("session") == session)
               for r in store.records().values())


def awaiting_judge(session: str, within_s: float) -> dict | None:
    """The latest decision in this session from the last within_s seconds that no independent judge has marked."""
    cutoff = time.time() - within_s
    rs = [r for r in store.records().values()
          if r.get("session") == session and r["created"] >= cutoff and r.get("judged_by") != "judge"]
    return max(rs, key=lambda r: r["created"]) if rs else None


def stats() -> dict:
    events = store.events()
    rs = list(store.records().values())
    compared = [r for r in rs if r.get("agrees") is not None]
    finals = [r for r in compared if not r["agrees"] and "final" in r]
    skipped = sum(e.get("event") == "skip" for e in events)
    return {
        "decisions": len(rs),
        "thought_first_pct": _pct(len(rs), len(rs) + skipped),
        "compared_with_ai": len(compared),
        "independently_judged": sum(r.get("judged_by") in INDEPENDENT for r in compared),
        "agreed_with_ai_pct": _pct(sum(r["agrees"] for r in compared), len(compared)),
        "finals_after_disagreeing": len(finals),
        "switched_after_disagreeing_pct": _pct(sum(r["final"] == "switched" for r in finals), len(finals)),
        "partway_after_disagreeing_pct": _pct(sum(r["final"] == "partway" for r in finals), len(finals)),
        "kept_after_disagreeing_pct": _pct(sum(r["final"] == "kept" for r in finals), len(finals)),
        "skipped": skipped,
        "misfires": sum(e.get("event") == "misfire" for e in events),
        "drills": drill_stats(events),
    }


def drill_stats(events: list[dict]) -> dict:
    drills = [e for e in events if e.get("event") == "drill"]
    flawed = [d for d in drills if d.get("flawed") is True]
    sound = [d for d in drills if d.get("flawed") is False]
    return {
        "cases": len(drills),
        "flawed": len(flawed),
        "caught_pct": _pct(sum(d.get("said_flawed") is True for d in flawed), len(flawed)),
        "false_alarm_pct": _pct(sum(d.get("said_flawed") is True for d in sound), len(sound)),
    }


def gate_level(s: dict | None = None) -> str:
    """'firm', 'normal' or 'light'. Firm when your record shows you often switch to the AI when it disagrees, or
    often skip the gate. Light once you have a long record of writing your view first and mostly standing by it."""
    s = s or stats()
    switched = s["switched_after_disagreeing_pct"] or 0
    gated = s["decisions"] + s["skipped"]
    switches_often = s["finals_after_disagreeing"] >= MIN_LEVEL_FINALS and switched >= FIRM_SWITCH_PCT
    skips_often = gated >= MIN_LEVEL_GATED and 100 * s["skipped"] / gated >= FIRM_SKIP_PCT
    if switches_often or skips_often:
        return "firm"
    if (s["decisions"] >= LIGHT_DECISIONS and s["finals_after_disagreeing"] >= MIN_LEVEL_FINALS
            and switched <= LIGHT_SWITCH_PCT and (s["thought_first_pct"] or 0) >= LIGHT_THOUGHT_FIRST_PCT):
        return "light"
    return "normal"


def needs_confidence() -> bool:
    """True when the gate is firm, so a take without a confidence is sent back."""
    return gate_level() == "firm"


def steps_back() -> bool:
    """The gate steps back for a long record of using your own judgement, asking for a view at most once a day."""
    return gate_level() == "light" and recent(LIGHT_GAP_S)


def _need(did: str) -> None:
    if did not in store.records():
        raise KeyError(f"no decision with id {did}")


def _pct(n: int, d: int) -> float | None:
    return round(100 * n / d, 1) if d else None
