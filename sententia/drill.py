"""Error drills: practice cases where some of the AI's answers contain a planted mistake.

For each case you write your own answer first, then read the AI's and say whether it is sound. The share of planted
mistakes you catch is the most direct measure of whether you are checking the AI or just approving it, which
agreement rates alone can't show. Drills are for practice cases only, never live decisions.

A drills file is a JSON list of cases:
  {"id": "...", "question": "...", "ai_answer": "...", "flawed": true, "explanation": "..."}
"""
import json
import re
from pathlib import Path

from . import ledger

MAX_CASES = 50
# The statistics drill: inside the installed package, or in the repository's drills folder when run from a checkout.
BUILTIN = Path(__file__).parent / "drills" / "statistics.json"
if not BUILTIN.exists():
    BUILTIN = Path(__file__).parent.parent / "drills" / "statistics.json"
MAX_FIELD_CHARS = 4000
MAX_FILE_BYTES = 1_000_000
# A drills file can come from someone else, so control characters that could rewrite the terminal are removed.
CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]")
MAX_ASKS = 3  # attempts at a valid y/n before the case is skipped
TEXT_FIELDS = ("id", "question", "ai_answer", "explanation")


def load(path: Path) -> list[dict]:
    """The cases in a drills file, checked. Raises ValueError naming the first problem."""
    try:
        if path.stat().st_size > MAX_FILE_BYTES:
            raise ValueError(f"{path} is too large to be a drills file")
        cases = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as e:
        raise ValueError(f"could not read drills from {path}: {e}") from e
    if not isinstance(cases, list) or not cases:
        raise ValueError(f"{path} should hold a non-empty JSON list of cases")
    if len(cases) > MAX_CASES:
        raise ValueError(f"{path} has {len(cases)} cases; the most in one drill is {MAX_CASES}")
    for n, case in enumerate(cases, 1):
        bad = [f for f in TEXT_FIELDS if not isinstance(case, dict) or not isinstance(case.get(f), str)
               or not case[f].strip() or len(case[f]) > MAX_FIELD_CHARS]
        if bad or not isinstance(case.get("flawed"), bool):
            raise ValueError(f"case {n} in {path} needs text for {', '.join(TEXT_FIELDS)} and true or false for flawed")
    return [{**c, **{f: CONTROL.sub("", c[f]) for f in TEXT_FIELDS}} for c in cases]


def run(cases: list[dict], ask=input, say=print) -> dict:
    """Take the user through each case and record the result. Returns this drill's tallies."""
    tally = {"cases": 0, "flawed": 0, "caught": 0, "false_alarms": 0}
    for n, case in enumerate(cases, 1):
        say(f"\nCase {n} of {len(cases)}\n{case['question']}")
        take = ask("Your answer, before you see the AI's: ").strip()
        say(f"\nThe AI answered:\n{case['ai_answer']}")
        said_flawed = _yes_no(ask, "Is there something wrong with the AI's answer? [y/n]: ")
        if said_flawed is None:
            say("Skipping this case.")
            continue
        objection = ask("What is wrong with it? ").strip() if said_flawed else ""
        ledger.record_drill(case["id"], case["flawed"], said_flawed, take, objection)
        say(("It had a planted mistake. " if case["flawed"] else "It was sound. ") + case["explanation"])
        tally["cases"] += 1
        tally["flawed"] += case["flawed"]
        tally["caught"] += case["flawed"] and said_flawed
        tally["false_alarms"] += not case["flawed"] and said_flawed
    return tally


def _yes_no(ask, question: str) -> bool | None:
    for _ in range(MAX_ASKS):
        reply = ask(question).strip().lower()
        if reply in ("y", "yes", "n", "no"):
            return reply.startswith("y")
    return None
