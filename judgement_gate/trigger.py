"""Trigger: decide whether a prompt is a judgement call that needs the user's take first."""
import re

# shortcut: keyword heuristic tuned on tests/test_trigger.py. Upgrade to a classifier call if it misfires.
LIFE_VERBS = "buy|sell|rent|quit|leave|hire|fire|accept|move|switch|invest|keep|stay|take"
DECISION_CUES = re.compile(
    r"\b(should|shall) (i|we)\b|\bwould you (recommend|advise)\b|\b(recommend|advise|decide|decision)\b|"
    r"\bworth (it|buying|doing|the)\b|\bpros and cons\b|\bbetter (to|off|option)\b|\bchoose\b|\bpick between\b|"
    rf"\b({LIFE_VERBS})\b[^?]*\bor\b|\bor\b[^?]*\b({LIFE_VERBS})(ing)?\b|"
    r"\bwhich (one|option|offer|fund|job|candidate|is better)\b",
    re.I,
)
# Code and tooling work is gated only when the user opts in with an explicit take.
CODE_WORDS = re.compile(
    r"`|\b\w+\.(py|ts|tsx|js|json|md|sql|go|rs|zig)\b|\b(file|function|variable|method|class|test|tests|bug|"
    r"error|typo|rename|refactor|compile|lint|regex|stack trace|commit|branch|repo|endpoint|CI|PR|dict|list|"
    r"array|script|module|import|deploy|build|CSS|HTML|SQL|API)\b",
    re.I,
)
TAKE = re.compile(r"^\s*(?:my\s+)?take\s*:\s*(.+)$", re.I | re.M)
# A take that hands the decision back to the AI is not a take.
DEFERRAL = re.compile(r"\b(idk|dunno|no idea|not sure|don'?t know|up to you|you decide|whatever you)\b", re.I)
# Optional confidence at the end of a take, e.g. "take: the tracker because fees are low (70%)".
CONFIDENCE = re.compile(r"\s*\(\s*(\d{1,3})\s*%\s*\)\s*$")
SKIP = "!skip"
OTHER = "!other"  # ask for an other-side run (a second, opposite-assumption answer)
LEARN = "!learn"  # explain the basics and test the user before giving a view
MIN_PROMPT_WORDS = 5
MIN_TAKE_WORDS = 5


def check(prompt: str) -> tuple[str, str | None]:
    """('skip', None) | ('learn', None) | ('needs_take', None) | ('weak_take', take) | ('has_take', take)"""
    if SKIP in prompt:
        return "skip", None
    if LEARN in prompt:
        return "learn", None
    m = TAKE.search(prompt)
    if m:
        take = m.group(1).strip()
        return ("weak_take" if is_weak_take(take) else "has_take"), take
    if is_judgement_call(prompt):
        return "needs_take", None
    return "skip", None


def is_judgement_call(prompt: str) -> bool:
    if len(prompt.split()) < MIN_PROMPT_WORDS or CODE_WORDS.search(prompt):
        return False
    return bool(DECISION_CUES.search(prompt))


def is_weak_take(take: str) -> bool:
    """Too short to test yourself against, or hands the decision back to the AI."""
    text, _ = split_confidence(take)
    return len(text.split()) < MIN_TAKE_WORDS or bool(DEFERRAL.search(text))


def split_confidence(take: str) -> tuple[str, int | None]:
    """('the tracker because fees are low', 70) from 'the tracker because fees are low (70%)'."""
    m = CONFIDENCE.search(take)
    if not m or int(m.group(1)) > 100:
        return take, None
    return take[: m.start()].strip(), int(m.group(1))


def has_marker(prompt: str) -> bool:
    """True if the user already took a position (or skipped) in this message."""
    return SKIP in prompt or LEARN in prompt or bool(TAKE.search(prompt))


def wants_other(prompt: str) -> bool:
    return OTHER in prompt


def strip_markers(prompt: str) -> str:
    """Remove the take line and gate markers, so a proxy can hide them from the model."""
    return TAKE.sub("", prompt).replace(OTHER, "").replace(SKIP, "").replace(LEARN, "").strip()
