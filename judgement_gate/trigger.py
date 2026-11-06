"""Trigger: decide whether a prompt is a judgement call that needs the user's take first."""
import re

# ponytail: keyword heuristic. Upgrade to a cheap classifier call if it misfires.
DECISION_WORDS = re.compile(
    r"\b(should|decide|decision|recommend|choose|which|best|compare|evaluate|assess|why|"
    r"strategy|plan|invest|prioriti[sz]e|analy[sz]e|interpret|diagnose|worth|trade-?off)\b",
    re.I,
)
TAKE = re.compile(r"^\s*(?:my\s+)?take\s*:\s*(.+)$", re.I | re.M)
SKIP = "!skip"
MIN_WORDS = 8


def check(prompt: str) -> tuple[str, str | None]:
    """('skip', None) | ('needs_take', None) | ('has_take', take)"""
    if SKIP in prompt:
        return "skip", None
    m = TAKE.search(prompt)
    if m:
        return "has_take", m.group(1).strip()
    if len(prompt.split()) >= MIN_WORDS and DECISION_WORDS.search(prompt):
        return "needs_take", None
    return "skip", None


def strip_take(prompt: str) -> str:
    """Remove the take line, so a proxy can hide it from the model."""
    return TAKE.sub("", prompt).strip()
