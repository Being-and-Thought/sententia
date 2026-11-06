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
OTHER = "!other"  # ask for an other-side run (a second, opposite-assumption answer)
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


def wants_other(prompt: str) -> bool:
    return OTHER in prompt


def strip_markers(prompt: str) -> str:
    """Remove the take line and gate markers, so a proxy can hide them from the model."""
    return TAKE.sub("", prompt).replace(OTHER, "").strip()
