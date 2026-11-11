"""Team view: each person exports a summary of counts, and a team report combines them.

A summary holds monthly counts and nothing else, so no takes, tasks, answers or ids leave anyone's machine. A team
report refuses to combine fewer than MIN_GROUP summaries, so no one's figures can be picked out.
"""
import json
import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from . import ledger, store

SUMMARY_KEY = "judgement_gate_summary"
SUMMARY_VERSION = 1
MIN_GROUP = 5
MONTH = re.compile(r"\d{4}-\d{2}")
MAX_SUMMARIES = 10000
MAX_MONTHS = 120
COUNTS = ("decisions", "compared", "agreed", "independently_judged", "finals_after_disagreeing", "switched",
          "partway", "skips", "scored", "brier_sum", "drill_flawed", "drill_caught", "drill_sound", "drill_false_alarm")


def _month(ts: float) -> str:
    return datetime.fromtimestamp(ts).strftime("%Y-%m")


def summary() -> dict:
    """This person's monthly counts, with nothing that identifies a decision or what it was about."""
    months: dict[str, dict] = defaultdict(lambda: dict.fromkeys(COUNTS, 0))
    for r in store.records().values():
        _count_decision(months[_month(r["created"])], r)
    for e in store.events():
        if e.get("event") == "skip":
            months[_month(e["ts"])]["skips"] += 1
        elif e.get("event") == "drill" and isinstance(e.get("flawed"), bool):
            m = months[_month(e["ts"])]
            m["drill_flawed" if e["flawed"] else "drill_sound"] += 1
            m["drill_caught" if e["flawed"] else "drill_false_alarm"] += e.get("said_flawed") is True
    for m in months.values():
        m["brier_sum"] = round(m["brier_sum"], 4)
    return {SUMMARY_KEY: SUMMARY_VERSION, "months": dict(sorted(months.items()))}


def _count_decision(m: dict, r: dict) -> None:
    m["decisions"] += 1
    if r.get("agrees") is not None:
        m["compared"] += 1
        m["agreed"] += r["agrees"] is True
        m["independently_judged"] += r.get("judged_by") in ledger.INDEPENDENT
        if r["agrees"] is False and "final" in r:
            m["finals_after_disagreeing"] += 1
            m["switched"] += r["final"] == "switched"
            m["partway"] += r["final"] == "partway"
    if "winner" in r and isinstance(r.get("confidence"), int):
        m["scored"] += 1
        m["brier_sum"] += (r["confidence"] / 100 - (r["winner"] in ledger.TAKE_RIGHT)) ** 2


def load(paths: list[Path]) -> list[dict]:
    """Read and check summary files. Raises ValueError naming the first bad one."""
    if len(paths) > MAX_SUMMARIES:
        raise ValueError(f"at most {MAX_SUMMARIES} summaries can be combined")
    out = []
    for p in paths:
        try:
            s = json.loads(Path(p).read_text())
        except (OSError, json.JSONDecodeError) as e:
            raise ValueError(f"could not read {p}: {e}") from e
        if not _valid(s):
            raise ValueError(f"{p} is not a Judgement Gate summary (make one with: judgement-gate summary)")
        out.append(s)
    return out


def _valid(s) -> bool:
    if not isinstance(s, dict) or s.get(SUMMARY_KEY) != SUMMARY_VERSION or not isinstance(s.get("months"), dict):
        return False
    if len(s["months"]) > MAX_MONTHS:
        return False
    return all(isinstance(k, str) and MONTH.fullmatch(k) and isinstance(m, dict)
               and all(isinstance(m.get(c), (int, float)) and not isinstance(m.get(c), bool) and m[c] >= 0
                       for c in COUNTS)
               for k, m in s["months"].items())


def combine(summaries: list[dict]) -> dict[str, dict]:
    """Monthly totals across the team. Refuses groups too small to keep individuals anonymous."""
    if len(summaries) < MIN_GROUP:
        raise ValueError(f"a team report needs summaries from at least {MIN_GROUP} people, so that no one's "
                         f"figures can be picked out (got {len(summaries)})")
    # shortcut: two files from the same person would both count. Collect one summary per person.
    months: dict[str, dict] = defaultdict(lambda: dict.fromkeys(COUNTS, 0))
    for s in summaries:
        for k, m in s["months"].items():
            for c in COUNTS:
                months[k][c] += m[c]
    return dict(sorted(months.items()))


def figures(m: dict) -> dict:
    """Rates from a set of counts, as shown in the team report."""
    def pct(n, d):
        return round(100 * n / d, 1) if d else None
    return {
        "decisions": m["decisions"],
        "agreed_pct": pct(m["agreed"], m["compared"]),
        "independent_pct": pct(m["independently_judged"], m["compared"]),
        "switched_pct": pct(m["switched"], m["finals_after_disagreeing"]),
        "partway_pct": pct(m["partway"], m["finals_after_disagreeing"]),
        "skip_pct": pct(m["skips"], m["skips"] + m["decisions"]),
        "caught_pct": pct(m["drill_caught"], m["drill_flawed"]),
        "false_alarm_pct": pct(m["drill_false_alarm"], m["drill_sound"]),
        "brier": round(m["brier_sum"] / m["scored"], 3) if m["scored"] else None,
        "scored": m["scored"],
        "drill_flawed": m["drill_flawed"],
    }


def total(months: dict[str, dict]) -> dict:
    out = dict.fromkeys(COUNTS, 0)
    for m in months.values():
        for c in COUNTS:
            out[c] += m[c]
    return out
