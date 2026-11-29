"""Team view: each person exports a summary of counts, and a team report combines them.

A summary holds monthly counts and a random id made once per record, and nothing else, so no takes, tasks, answers
or decision ids leave anyone's machine. The id only lets a team report keep one summary per person. A team report
refuses to combine summaries from fewer than MIN_GROUP people, so no one's figures can be picked out of the report.
The person who combines the summaries receives each file and can read each person's counts.
"""
import json
import re
import uuid
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from . import ledger, store

SUMMARY_KEY = "sententia_summary"
SUMMARY_VERSION = 1
MIN_GROUP = 5
MONTH = re.compile(r"\d{4}-\d{2}")
PERSON = re.compile(r"[0-9a-f]{32}")
PERSON_FILE = "summary-id"
MAX_SUMMARIES = 10000
MAX_MONTHS = 120
MAX_COUNT = 1_000_000  # per month; far above one person's use, and keeps a bad file from swamping the totals
MAX_SUMMARY_BYTES = 1_000_000
COUNTS = ("decisions", "compared", "agreed", "independently_judged", "finals_after_disagreeing", "switched",
          "partway", "skips", "drill_flawed", "drill_caught", "drill_sound", "drill_false_alarm")
# Summaries made before outcomes were dropped also hold "scored" and "brier_sum"; those are ignored.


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
    return {SUMMARY_KEY: SUMMARY_VERSION, "months": dict(sorted(months.items()))}


def person_id() -> str:
    """A random id for this record, made on first use. It says nothing about who you are."""
    p = store.path().with_name(PERSON_FILE)
    try:
        pid = p.read_text().strip()
    except OSError:
        pid = ""
    if not PERSON.fullmatch(pid):
        pid = uuid.uuid4().hex
        store.write_private(p, pid)
    return pid


def export() -> dict:
    """The file to send for a team report: this record's id and its monthly counts."""
    return {**summary(), "person": person_id()}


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


def load(paths: list[Path]) -> list[dict]:
    """Read and check summary files. Raises ValueError naming the first bad one."""
    if len(paths) > MAX_SUMMARIES:
        raise ValueError(f"at most {MAX_SUMMARIES} summaries can be combined")
    out = []
    for p in paths:
        try:
            if Path(p).stat().st_size > MAX_SUMMARY_BYTES:
                raise ValueError(f"{p} is too large to be a Sententia summary")
            s = json.loads(Path(p).read_text())
        except (OSError, json.JSONDecodeError) as e:
            raise ValueError(f"could not read {p}: {e}") from e
        if not _valid(s):
            raise ValueError(f"{p} is not a Sententia summary (make one with: sen summary)")
        out.append(s)
    return out


def _valid(s) -> bool:
    if not isinstance(s, dict) or s.get(SUMMARY_KEY) != SUMMARY_VERSION or not isinstance(s.get("months"), dict):
        return False
    if len(s["months"]) > MAX_MONTHS or "person" in s and not (isinstance(s["person"], str)
                                                               and PERSON.fullmatch(s["person"])):
        return False
    return all(isinstance(k, str) and MONTH.fullmatch(k) and _valid_month(m) for k, m in s["months"].items())


def _valid_month(m) -> bool:
    """Whole counts in range that fit together, so one file can't produce impossible or runaway figures."""
    if not isinstance(m, dict) or not all(type(m.get(c)) is int and 0 <= m[c] <= MAX_COUNT for c in COUNTS):
        return False
    return (m["agreed"] <= m["compared"] and m["independently_judged"] <= m["compared"]
            and m["finals_after_disagreeing"] <= m["compared"] <= m["decisions"]
            and m["switched"] + m["partway"] <= m["finals_after_disagreeing"]
            and m["drill_caught"] <= m["drill_flawed"] and m["drill_false_alarm"] <= m["drill_sound"])


def one_per_person(summaries: list[dict]) -> list[dict]:
    """Keeps each person's newest summary, so sending a second, later file doesn't count them twice.
    Summaries made before ids were added can't be told apart, so each of those counts as one person."""
    newest: dict[str, dict] = {}
    older = [s for s in summaries if "person" not in s]
    for s in summaries:
        if "person" in s and (s["person"] not in newest or _age(s) > _age(newest[s["person"]])):
            newest[s["person"]] = s
    return older + list(newest.values())


def _age(s: dict) -> tuple:
    return max(s["months"], default=""), sum(sum(m[c] for c in COUNTS) for m in s["months"].values())


def combine(summaries: list[dict]) -> dict[str, dict]:
    """Monthly totals across the team, one summary per person. Refuses groups too small to keep individuals
    anonymous."""
    if len(summaries) < MIN_GROUP:
        raise ValueError(f"a team report needs summaries from at least {MIN_GROUP} people, so that no one's "
                         f"figures can be picked out of it (got {len(summaries)})")
    by_month: dict[str, list[dict]] = defaultdict(list)
    for s in summaries:
        for k, m in s["months"].items():
            by_month[k].append(m)
    return {k: _sum(by_month[k]) for k in sorted(by_month)}


def _sum(months) -> dict:
    return {c: sum(m[c] for m in months) for c in COUNTS}


def figures(m: dict) -> dict:
    """Rates from a set of counts, as shown in the team report."""
    pct = ledger.pct
    return {
        "decisions": m["decisions"],
        "agreed_pct": pct(m["agreed"], m["compared"]),
        "independent_pct": pct(m["independently_judged"], m["compared"]),
        "switched_pct": pct(m["switched"], m["finals_after_disagreeing"]),
        "partway_pct": pct(m["partway"], m["finals_after_disagreeing"]),
        "skip_pct": pct(m["skips"], m["skips"] + m["decisions"]),
        "caught_pct": pct(m["drill_caught"], m["drill_flawed"]),
        "false_alarm_pct": pct(m["drill_false_alarm"], m["drill_sound"]),
        "drill_flawed": m["drill_flawed"],
    }


def total(months: dict[str, dict]) -> dict:
    return _sum(months.values())
