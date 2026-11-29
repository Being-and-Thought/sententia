"""Trigger: decide whether a prompt is a judgement call that needs the user's take first."""
import re

# shortcut: keyword heuristic tuned on tests/test_trigger.py. Upgrade to a classifier call if it misfires.
LIFE_VERBS = "buy|sell|rent|quit|leave|hire|fire|accept|move|switch|invest|keep|stay|take"
# After "or", "take" is too often ordinary speech ("what attack or take mean"), so it only counts before "or".
AFTER_OR_VERBS = LIFE_VERBS.removesuffix("|take")
DECISION_CUES = re.compile(
    r"\b(should|shall) (i|we)\b|\bwould you (recommend|advise)\b|\b(recommend|advise|decide|decision)\b|"
    r"\bworth (it|buying|doing|the)\b|\bpros and cons\b|\bbetter (to|off|option)\b|\bchoose\b|\bpick between\b|"
    rf"\b({LIFE_VERBS})\b[^?]*\bor\b|\bor\b[^?]*\b({AFTER_OR_VERBS})(ing)?\b|"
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
# Spaces and tabs only, never \s: \s also matches line breaks, and a long blank run would then take minutes to scan.
TAKE = re.compile(r"^[ \t]*(?:my[ \t]+)?take[ \t]*:[ \t]*(\S.*)$", re.I | re.M)
# A take that hands the decision back to the AI is not a take.
DEFERRAL = re.compile(r"\b(idk|dunno|no idea|not sure|don'?t know|up to you|you decide|whatever you)\b", re.I)
# Optional confidence at the end of a take, e.g. "take: the tracker because fees are low (70%)".
CONFIDENCE = re.compile(r"\([ \t]*(\d{1,3})[ \t]*%[ \t]*\)\s*$")
SKIP = "!skip"
WRONG = "!wrong"  # not a judgement call: sent like a skip, but logged as the gate getting it wrong
OTHER = "!other"  # ask for an other-side run (a second, opposite-assumption answer)
LEARN = "!learn"  # explain the basics and test the user before giving a view
REVIEW = "!review"  # read the user's work as a critic would before it goes out
# Work about to go out is reviewed even when it doesn't look like a decision.
REVIEW_CUES = re.compile(r"\b(before|about to|ready to) (i |we )?(send|publish|submit|post|share)\b", re.I)
ATTACK = re.compile(r"^[ \t]*(?:attack|critic|objection)[ \t]*:[ \t]*(\S.*)$", re.I | re.M)
MIN_PROMPT_WORDS = 5
MIN_TAKE_WORDS = 5


def check(prompt: str) -> tuple[str, str | None]:
    """('skip', None) | ('wrong', None) | ('learn', None) | ('needs_take', None) | ('weak_take', take)
    | ('has_take', take) | ('needs_attack', None) | ('weak_attack', attack) | ('has_attack', attack)"""
    if SKIP in prompt:
        return "skip", None
    if WRONG in prompt:
        return "wrong", None
    if LEARN in prompt:
        return "learn", None
    if is_review_request(prompt):
        m = ATTACK.search(prompt)
        if not m:
            return "needs_attack", None
        attack = m.group(1).strip()
        return ("weak_attack" if is_weak_take(attack) else "has_attack"), attack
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


def is_review_request(prompt: str) -> bool:
    """Asked for with !review, or work that is about to go out (unless it is code)."""
    if REVIEW in prompt:
        return True
    return bool(REVIEW_CUES.search(prompt)) and not CODE_WORDS.search(prompt)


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
    return any(m in prompt for m in (SKIP, WRONG, LEARN, REVIEW)) or bool(TAKE.search(prompt) or ATTACK.search(prompt))


def wants_other(prompt: str) -> bool:
    return OTHER in prompt


def strip_markers(prompt: str) -> str:
    """Remove the take or attack line and gate markers, so a proxy can hide them from the model."""
    text = ATTACK.sub("", TAKE.sub("", prompt))
    for marker in (OTHER, SKIP, WRONG, LEARN, REVIEW):
        text = text.replace(marker, "")
    return text.strip()
