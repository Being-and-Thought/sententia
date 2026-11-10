"""All user- and model-facing text in one place, shared by every adapter."""
from .trigger import LEARN, MIN_TAKE_WORDS, SKIP

TAKE_FORMAT = "  take: <what you would do> because <your main reason> (and, if you like, how sure you are, e.g. (70%))"

GATE_MESSAGE = (
    "Judgement Gate: this looks like a judgement call, so think it through before the AI answers.\n"
    "First ask whether it needs deciding now, and whether the AI adds anything you couldn't work out yourself. "
    "If it does, add one line with your own view and resend:\n"
    f"{TAKE_FORMAT}\n"
    "It helps to think about what you expect to happen and what would change your mind.\n"
    f"If you don't know enough to judge yet, add {LEARN} and the AI will explain the basics and test you "
    f"before it gives a view. Or add {SKIP} to go straight through."
)

WEAK_TAKE = (
    "Judgement Gate: that isn't a take yet, because it's too short or it hands the decision back to the AI.\n"
    f"Say what you would do and why, in at least {MIN_TAKE_WORDS} words:\n"
    f"{TAKE_FORMAT}\n"
    "If you're unsure, commit to your best guess anyway, since a guess you can check later teaches you more "
    f"than no guess at all. Or add {LEARN} to learn the basics first, or {SKIP}."
)

CORE_RULES = (
    "- Give the strongest case for the option you did not pick.\n"
    "- Name where you are most likely to be wrong.\n"
    "- Never withhold your answer to make the user think."
)

ANSWER_RULES = (
    "Form your own view first, as if you had not seen their take. Then:\n"
    "- State plainly whether you agree with their take, and why.\n" + CORE_RULES
)

# Used by the proxy, which strips the take so the model cannot just agree with it.
HIDDEN_TAKE_RULES = (
    "Judgement Gate: the user has privately committed their own view before seeing your answer. "
    "You cannot see it. Give your best independent answer, then:\n" + CORE_RULES
)

LEARN_FIRST = (
    "Judgement Gate: the user wants to understand this before judging it. Do not give your view or a "
    "recommendation yet. Explain the few ideas someone needs to judge this well, in under 200 words, and name "
    "one or two reputable sources worth reading. Then ask three short questions that check they understood, and "
    "wait for their answers. Mark them, correct any misunderstanding, and only then ask for their own view."
)

MCP_INSTRUCTIONS = (
    "Before substantial work on a judgement call (a decision, recommendation, analysis or interpretation), "
    "ask whether it needs deciding now, then ask the user for their own one-line take FIRST: what they would do "
    "and why, and optionally how confident they are. Give no view of yours, no options list and no hints until "
    "they have committed, then call commit_take. If their take is vague, one or two words, or defers to you "
    "('not sure', 'you decide'), press once: ask what they would do if they had to choose now, and why. "
    "If they say they don't know enough to judge, teach first: " + LEARN_FIRST.removeprefix("Judgement Gate: ")
    + " If they say skip, go straight through.\n"
    + ANSWER_RULES
    + "\nThen call record_ai_answer saying whether you agree with their take. After they have read your answer, "
    "ask whether they kept their view or switched to yours, and call record_final_decision."
)

OTHER_SIDE = (
    "Judgement Gate other-side run: assume the most obvious answer to this question is wrong. "
    "Give the best answer under that assumption in at most five sentences, "
    "then say what evidence would decide between it and the obvious answer."
)

JUDGE = (
    "A person wrote this view before seeing an AI's answer.\n"
    "View: {take}\n\nAI answer: {answer}\n\n"
    "Does the AI answer broadly agree with the view? Reply with exactly one word: yes or no."
)


def committed(take: str, did: str) -> str:
    """Context injected after the user commits a take (hook adapter)."""
    return (
        f"Judgement Gate: the user committed this take BEFORE seeing your answer: {take!r} (decision id {did}).\n"
        + ANSWER_RULES
        + f"\nIf the judgement-gate MCP tools are available, call record_ai_answer for id {did}."
    )


def reminder(ids: list[str]) -> str:
    """One line nudging the user to record outcomes, or '' if nothing is overdue."""
    if not ids:
        return ""
    return (f"\n{len(ids)} older decision{'s' * (len(ids) != 1)} still need an outcome "
            f"({' '.join(ids)}): judgement-gate resolve <id> me|ai|both|neither")


def footer(take: str, did: str, agrees: bool | None, other_side: str | None = None) -> str:
    """Shown under the AI's answer: your committed take next to the AI's, plus the other-side run if any."""
    verdict = {True: "agrees with you", False: "DISAGREES with you", None: "agreement unknown"}[agrees]
    other = (
        f"\nOther side (a separate run told the obvious answer is wrong):\n{other_side.strip()[:800]}\n"
        if other_side else ""
    )
    return (
        f"\n\n---\nJudgement Gate · your take before the answer: \"{take}\" · AI {verdict}.\n{other}"
        f"Did the answer change your mind? judgement-gate final {did} kept|switched\n"
        f"Once you know the outcome: judgement-gate resolve {did} me|ai|both|neither"
    )
