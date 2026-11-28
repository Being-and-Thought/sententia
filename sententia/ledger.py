"""Ledger: the decision lifecycle (commit -> AI answer -> final choice -> outcome), skips, drills and the stats."""
import time
import uuid

from . import store

WINNERS, FINALS = store.WINNERS, store.FINALS
# Who decided whether the AI agreed: an independent judge model, the answering model itself, or the user.
JUDGES = ("judge", "self", "person")
INDEPENDENT = ("judge", "person")
TAKE_RIGHT = ("me", "both")  # outcomes where your committed take turned out right
CONFIDENCE_BUCKETS = ((0, 59), (60, 79), (80, 100))
MIN_BAND_CASES = 10  # fewer resolved decisions than this in a band is too few to read much into
MAX_DRILL_TEXT = 1000

# How hard the gate presses, from your own record (see gate_level).
MIN_LEVEL_FINALS = 5
MIN_LEVEL_SCORED = 20
FIRM_SWITCH_PCT = 60
FIRM_BRIER = 0.25  # no better than always saying 50%
LIGHT_BRIER = 0.15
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


def resolve(did: str, winner: str) -> None:
    if winner not in WINNERS:
        raise ValueError(f"winner must be one of {', '.join(WINNERS)}")
    _need(did)
    store.append({"event": "resolve", "id": did, "winner": winner})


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
    disagreed = [r for r in compared if not r["agrees"] and "winner" in r]
    finals = [r for r in compared if not r["agrees"] and "final" in r]
    brier_score, brier_n = brier(rs)
    skipped = sum(e.get("event") == "skip" for e in events)
    return {
        "decisions": len(rs),
        "thought_first_pct": _pct(len(rs), len(rs) + skipped),
        "compared_with_ai": len(compared),
        "independently_judged": sum(r.get("judged_by") in INDEPENDENT for r in compared),
        "agreed_with_ai_pct": _pct(sum(r["agrees"] for r in compared), len(compared)),
        "resolved_disagreements": len(disagreed),
        "you_right_when_disagreeing_pct": _pct(sum(r["winner"] == "me" for r in disagreed), len(disagreed)),
        "finals_after_disagreeing": len(finals),
        "switched_after_disagreeing_pct": _pct(sum(r["final"] == "switched" for r in finals), len(finals)),
        "partway_after_disagreeing_pct": _pct(sum(r["final"] == "partway" for r in finals), len(finals)),
        "kept_after_disagreeing_pct": _pct(sum(r["final"] == "kept" for r in finals), len(finals)),
        "skipped": skipped,
        "misfires": sum(e.get("event") == "misfire" for e in events),
        "brier": brier_score,
        "brier_n": brier_n,
        "calibration": calibration(rs),
        "drills": drill_stats(events),
        "unresolved": [r["id"] for r in rs if "winner" not in r],
    }


def calibration(rs: list[dict]) -> list[dict]:
    """For each confidence band: how many resolved takes, how often the take turned out right, and whether that
    is enough decisions to read much into."""
    out = []
    for lo, hi in CONFIDENCE_BUCKETS:
        band = [r for r in rs if "winner" in r and lo <= r.get("confidence", -1) <= hi]
        right = sum(r["winner"] in TAKE_RIGHT for r in band)
        out.append({"band": f"{lo}-{hi}%", "n": len(band), "right_pct": _pct(right, len(band)),
                    "enough": len(band) >= MIN_BAND_CASES})
    return out


def brier(rs: list[dict]) -> tuple[float | None, int]:
    """Mean squared gap between how sure you said you were and whether your take turned out right.
    0 is perfect, and 0.25 is what always saying 50% would score. Returns (score, number of decisions)."""
    scored = [r for r in rs if "winner" in r and isinstance(r.get("confidence"), int)]
    if not scored:
        return None, 0
    total = sum((r["confidence"] / 100 - (r["winner"] in TAKE_RIGHT)) ** 2 for r in scored)
    return round(total / len(scored), 3), len(scored)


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
    your confidence is poorly calibrated. Light once you have a long, well-calibrated record."""
    s = s or stats()
    switches_often = (s["finals_after_disagreeing"] >= MIN_LEVEL_FINALS
                      and s["switched_after_disagreeing_pct"] >= FIRM_SWITCH_PCT)
    scored = s["brier_n"] >= MIN_LEVEL_SCORED
    if switches_often or (scored and s["brier"] > FIRM_BRIER):
        return "firm"
    if scored and s["brier"] <= LIGHT_BRIER:
        return "light"
    return "normal"


def needs_confidence() -> bool:
    """True when the gate is firm, so a take without a confidence is sent back."""
    return gate_level() == "firm"


def steps_back() -> bool:
    """The gate steps back for a long, well-calibrated record, asking for a view at most once a day."""
    return gate_level() == "light" and recent(LIGHT_GAP_S)


def _need(did: str) -> None:
    if did not in store.records():
        raise KeyError(f"no decision with id {did}")


def _pct(n: int, d: int) -> float | None:
    return round(100 * n / d, 1) if d else None
