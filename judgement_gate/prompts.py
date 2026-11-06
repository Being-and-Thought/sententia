"""All user- and model-facing text in one place, shared by every adapter."""
from .trigger import SKIP

GATE_MESSAGE = (
    "Judgement Gate: this looks like a judgement call.\n"
    "Before the AI answers, add one line with your own view, then resend:\n"
    "  take: <your answer, expectation, or what would make this wrong>\n"
    f"Or add {SKIP} to go straight through."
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

MCP_INSTRUCTIONS = (
    "Before substantial work on a judgement call (a decision, recommendation, analysis or interpretation), "
    "ask the user for their own one-line take FIRST, before giving any view of yours, and call commit_take. "
    "If they say skip, go straight through.\n"
    + ANSWER_RULES
    + "\nFinally call record_ai_answer saying whether you agree with their take."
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


def footer(take: str, did: str, agrees: bool | None) -> str:
    """Shown under the AI's answer: your committed take next to the AI's."""
    verdict = {True: "agrees with you", False: "DISAGREES with you", None: "agreement unknown"}[agrees]
    return (
        f"\n\n---\nJudgement Gate · your take before the answer: \"{take}\" · AI {verdict}.\n"
        f"Once you know the outcome: judgement-gate resolve {did} me|ai|both|neither"
    )
