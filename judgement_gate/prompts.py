"""All user- and model-facing text in one place, shared by every adapter."""
from .trigger import SKIP

GATE_MESSAGE = (
    "Judgement Gate: this looks like a judgement call.\n"
    "Before the AI answers, add one line with your own view, then resend:\n"
    "  take: <your answer, expectation, or what would make this wrong>\n"
    f"Or add {SKIP} to go straight through."
)

ANSWER_RULES = (
    "Form your own view first, as if you had not seen their take. Then:\n"
    "1. State plainly whether you agree with their take, and why.\n"
    "2. Give the strongest case for the option you did not pick.\n"
    "3. Name where you are most likely to be wrong.\n"
    "Never withhold your answer to make them think."
)

MCP_INSTRUCTIONS = (
    "Before substantial work on a judgement call (a decision, recommendation, analysis or interpretation), "
    "ask the user for their own one-line take FIRST, before giving any view of yours, and call commit_take. "
    "If they say skip, go straight through.\n"
    + ANSWER_RULES
    + "\nFinally call record_ai_answer saying whether you agree with their take."
)


def committed(take: str, did: str) -> str:
    """Context injected after the user commits a take (hook adapter)."""
    return (
        f"Judgement Gate: the user committed this take BEFORE seeing your answer: {take!r} (decision id {did}).\n"
        + ANSWER_RULES
        + f"\nIf the judgement-gate MCP tools are available, call record_ai_answer for id {did}."
    )
