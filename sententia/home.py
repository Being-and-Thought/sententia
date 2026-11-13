"""The home screen, shown by `sen` on its own: your record, and outcomes to record if you want to."""
import sys
import textwrap
from datetime import datetime

from . import ledger, store, trigger, welcome
from .welcome import BOLD, DIM, RESET, TEAL

MAX_SHOWN = 20  # decisions gone through in one sitting, oldest first
MAX_KEYS = 20  # wrong keys tolerated on one decision before moving on
OUTCOME_KEYS = {"m": "me", "a": "ai", "b": "both", "n": "neither"}
SAID = {"me": "You were right.", "ai": "The AI was right.", "both": "You were both right.",
        "neither": "Neither of you was right."}
AI_SAID = {True: "the AI agreed with you", False: "the AI disagreed with you"}


def waiting() -> list[dict]:
    """Decisions without an outcome, oldest first."""
    rs = [r for r in store.records().values() if "winner" not in r and "take" in r]
    return sorted(rs, key=lambda r: r["created"])[:MAX_SHOWN]


def judgement(s: dict) -> list[str]:
    """Your record as plain sentences: how often you thought first, and how you held up when the AI disagreed."""
    n = s["decisions"]
    if not n and not s["skipped"]:
        return ["No views written yet. The gate asks for one when a question needs your judgement."]
    lines = [f"You wrote your own view first {n} time{'s' * (n != 1)}, and skipped {s['skipped']}."]
    if s["kept_after_disagreeing_pct"] is not None:
        lines.append(f"When the AI disagreed, you kept your view {s['kept_after_disagreeing_pct']:g}% of the time "
                     f"and switched {s['switched_after_disagreeing_pct']:g}%.")
    return lines


def summary() -> str:
    lines = judgement(ledger.stats())
    return welcome.done(lines[0], " ".join(lines[1:] + ["See every command with sen help."]), sys.stdout.isatty(), "·")


def run(out=sys.stdout, read_key=welcome.read_key) -> None:
    """Your record first. Recording outcomes is there if you want it, one key each."""
    out.write(f"\n  {BOLD}Sententia{RESET}\n\n")
    for line in judgement(ledger.stats()):
        for part in textwrap.wrap(line, welcome.width() - 2):
            out.write(f"  {part}\n")
    rs = waiting()
    n = len(rs)
    outcomes = f"  {DIM}o to record outcomes ({n} waiting){RESET}\n" if rs else ""
    out.write(f"\n{outcomes}  {DIM}h for every command · q to quit{RESET}\n")
    key = read_key()
    if key == "h":
        out.write(welcome.commands(True) + "\n")
        return
    if key != "o" or not rs:
        out.write("\n")
        return
    recorded = 0
    for i, r in enumerate(rs, 1):
        outcome = _ask(r, f"{i} of {n}", out, read_key)
        if outcome == welcome.QUIT:
            break
        if outcome:
            ledger.resolve(r["id"], outcome)
            recorded += 1
            out.write(f"  {TEAL}✓{RESET} {SAID[outcome]}\n")
    out.write(welcome.done(f"Recorded {recorded} outcome{'s' * (recorded != 1)}", "", True) + "\n\n")


def _ask(r: dict, position: str, out, read_key) -> str | None:
    """Show one decision and read its outcome. Returns a winner, None to leave it for later, or QUIT."""
    when = datetime.fromtimestamp(r["created"]).strftime("%-d %b")
    ai = AI_SAID.get(r.get("agrees"))
    out.write(f"\n  {DIM}{position} · {when}{' · ' + ai if ai else ''}{RESET}\n")
    question = trigger.strip_markers(str(r.get("task", ""))).strip()
    question = question[:1].upper() + question[1:]
    if len(question.split()) > 2:
        for line in textwrap.wrap(question[:200], welcome.width() - 2):
            out.write(f"  {line}\n")
    sure = f" ({r['confidence']}%)" if isinstance(r.get("confidence"), int) else ""
    for line in textwrap.wrap(f"Your view: {r['take']}{sure}", welcome.width() - 2):
        out.write(f"  {TEAL}{line}{RESET}\n")
    out.write(f"\n  {BOLD}Who was right?{RESET}\n")
    out.write(f"  {DIM}m me · a the AI · b both · n neither · s not yet · q quit{RESET}\n")
    for _ in range(MAX_KEYS):
        key = read_key()
        if key in OUTCOME_KEYS:
            return OUTCOME_KEYS[key]
        if key == "s":
            out.write(f"  {DIM}Left for later.{RESET}\n")
            return None
        if key == welcome.QUIT:
            return welcome.QUIT
    return None
