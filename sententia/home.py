"""The home screen, shown by `sen` on its own: your record, and what you did after answers you have not noted yet."""
import sys
import textwrap
from datetime import datetime

from . import ledger, prompts, store, trigger, welcome
from .welcome import BOLD, DIM, RESET, TEAL

MAX_SHOWN = 20  # decisions gone through in one sitting, oldest first
MAX_KEYS = 20  # wrong keys tolerated on one decision before moving on
FINAL_KEYS = {"k": "kept", "p": "partway", "s": "switched"}
SAID = {"kept": "You kept your view.", "partway": "You moved partway towards the AI.",
        "switched": "You switched to the AI's view."}
AI_SAID = {True: "the AI agreed with you", False: "the AI disagreed with you"}


def waiting() -> list[dict]:
    """Decisions the AI has answered where you have not said what you did afterwards, oldest first."""
    rs = [r for r in store.records().values() if "final" not in r and "take" in r and r.get("agrees") is not None]
    return sorted(rs, key=lambda r: r["created"])[:MAX_SHOWN]


def judgement(s: dict) -> list[str]:
    """Your record as plain sentences: how often you thought first, and how you held up when the AI disagreed."""
    n = s["decisions"]
    if not n and not s["skipped"]:
        return [f"{prompts.EMPTY[0]}. {prompts.EMPTY[1]}"]
    lines = [f"You wrote your own view first {n} time{'s' * (n != 1)}, and skipped {s['skipped']}."]
    if s["kept_after_disagreeing_pct"] is not None:
        lines.append(f"When the AI disagreed, you kept your view {s['kept_after_disagreeing_pct']:g}% of the time "
                     f"and switched {s['switched_after_disagreeing_pct']:g}%.")
    return lines


def summary() -> str:
    lines = judgement(ledger.stats())
    return welcome.done(lines[0], " ".join(lines[1:] + ["See every command with sen help."]), sys.stdout.isatty(), "·")


def run(out=sys.stdout, read_key=welcome.read_key) -> None:
    """Your record first. Noting what you did after an answer is there if you want it, one key each."""
    out.write(f"\n  {BOLD}Sententia{RESET}\n\n")
    for line in judgement(ledger.stats()):
        for part in textwrap.wrap(line, welcome.width() - 2):
            out.write(f"  {part}\n")
    rs = waiting()
    n = len(rs)
    finals = f"  {DIM}a to note what you did after an answer ({n} waiting){RESET}\n" if rs else ""
    out.write(f"\n{finals}  {DIM}h for every command · q to quit{RESET}\n")
    key = read_key()
    if key == "h":
        out.write(welcome.commands(True) + "\n")
        return
    if key != "a" or not rs:
        out.write("\n")
        return
    recorded = 0
    for i, r in enumerate(rs, 1):
        final = _ask(r, f"{i} of {n}", out, read_key)
        if final == welcome.QUIT:
            break
        if final:
            ledger.record_final(r["id"], final)
            recorded += 1
            out.write(f"  {TEAL}✓{RESET} {SAID[final]}\n")
    out.write(welcome.done(f"Noted {recorded} answer{'s' * (recorded != 1)}", "", True) + "\n\n")


def _ask(r: dict, position: str, out, read_key) -> str | None:
    """Show one decision and read what you did after the answer. Returns a final, None for later, or QUIT."""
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
    out.write(f"\n  {BOLD}After reading the answer, did you keep your view?{RESET}\n")
    out.write(f"  {DIM}k kept it · p moved partway · s switched to the AI · l later · q quit{RESET}\n")
    for _ in range(MAX_KEYS):
        key = read_key()
        if key in FINAL_KEYS:
            return FINAL_KEYS[key]
        if key == "l":
            out.write(f"  {DIM}Left for later.{RESET}\n")
            return None
        if key == welcome.QUIT:
            return welcome.QUIT
    return None
