"""All user- and model-facing text in one place, shared by every adapter."""
from .trigger import LEARN, SKIP

def held_question(question: str) -> str:
    """Context for a take sent on its own after a block: the question it answers."""
    return f"Judgement Gate: the user's question, held back until they gave their view:\n{question}\n\n"


# Shown to people, so each one is a short title, one instruction and the line to add. Each adapter adds its own
# ways out (WAYS_OUT for Claude Code, PROXY_WAYS_OUT for the proxy), since what you can type differs.
TAKE_LINE = "  take: what you'd do, because why (70%)"
ATTACK_LINE = "  attack: the objection you expect"

GATE_MESSAGE = (
    "Judgement Gate: what do you think?\n\n"
    "Before the AI answers, reply with your take, which is your own answer and why:\n"
    f"{TAKE_LINE}\n\n"
    "The % is how sure you are, and it's optional."
)

WEAK_TAKE = (
    "Judgement Gate: that isn't a take yet.\n\n"
    "Say what you'd do and why, even if it's a guess:\n"
    f"{TAKE_LINE}"
)

FIRM_TAKE = (
    "Judgement Gate: how sure are you?\n\n"
    "Your record shows you often switch to the AI, or that your confidence doesn't yet match your results, "
    "so for now add how sure you are:\n"
    f"{TAKE_LINE}"
)

REVIEW_GATE = (
    "Judgement Gate: before this goes out\n\n"
    "Reply with your attack, the strongest objection a critic could raise:\n"
    f"{ATTACK_LINE}"
)

WEAK_ATTACK = (
    "Judgement Gate: that isn't an objection yet.\n\n"
    "Say what a critic would attack, such as a claim the figures don't support:\n"
    f"{ATTACK_LINE}"
)

WAYS_OUT = ("\n\nOr reply with one word: skip to send it as it is, help for what these words mean, "
            "or off to turn the gate off.")
PROXY_WAYS_OUT = f"\n\nOr add {SKIP} to send it without the gate, or {LEARN} to learn the basics first."

HELP = (
    "Judgement Gate: what the words mean\n\n"
    "  take     your own answer and why, written before the AI's\n"
    "  attack   the strongest objection a critic could raise\n"
    "  (70%)    how sure you are, which is optional\n\n"
    "Reply with your take, or with one word:\n"
    "  skip     send the question without the gate\n"
    "  learn    have the AI teach you the basics first\n"
    "  off      turn the gate off (judgement-gate on brings it back)"
)

SKIPPED = "The user chose to answer this without giving their own view first. Answer it normally."
TURNED_OFF = ("The user has just turned Judgement Gate off. Answer the question normally, and start with one short "
              "line saying the gate is off and that `judgement-gate on` turns it back on.")

REVIEW_RULES = (
    "Read the user's work as a critical reader who wants it to fail, not as a collaborator helping to finish it. "
    "Do not polish the wording or praise it. Instead:\n"
    "- List the strongest objections, most serious first, including whether the evidence, statistics and sources "
    "support each claim as it is worded.\n"
    "- For each, say who would raise it and what would fix it.\n"
    "- Say plainly if the work is not ready to go out."
)

# Used by the proxy, which strips the user's expected objection so the critique is independent of it.
HIDDEN_REVIEW = (
    "Judgement Gate review: the user has privately written down the objection they expect. You cannot see it.\n"
    + REVIEW_RULES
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
    "ask whether they kept their view, moved partway towards yours, or switched to yours, and call "
    "record_final_decision.\n"
    "Before helping with work that is about to go out (a report, an article, anything that quotes evidence or "
    "statistics), ask the user what a critical reader would attack and wait for their answer. Then: " + REVIEW_RULES
    + "\nAfter your own list, say whether their expected objection was the most serious one."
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


def review(attack: str) -> str:
    """Context injected when the user asks for a critical read (hook adapter, where the model sees the prompt)."""
    return (
        "Judgement Gate review: " + REVIEW_RULES
        + f"\nThe user expected this objection: {attack!r}. After your own list, say whether it was the most "
        "serious one and what they missed."
    )


def reminder(ids: list[str]) -> str:
    """A short note asking for outcomes, or '' if nothing is overdue. Starts with a blank line, to append."""
    if not ids:
        return ""
    n = len(ids)
    return (f"\n\n{n} older decision{'s' * (n != 1)} still need{'s' * (n == 1)} an outcome: {' '.join(ids)}\n"
            "  judgement-gate resolve <id> me|ai|both|neither")


def footer(take: str, did: str, agrees: bool | None, other_side: str | None = None) -> str:
    """Shown under the AI's answer: your committed take next to the AI's, plus the other-side run if any."""
    verdict = {True: "agrees with you", False: "disagrees with you", None: "may or may not agree"}[agrees]
    other = (f"\nOther side, from a run told the obvious answer is wrong:\n{other_side.strip()[:800]}\n"
             if other_side else "")
    return (
        f"\n\n---\nJudgement Gate: the AI {verdict}.\nYour view before the answer: \"{take}\"\n{other}\n"
        f"Changed your mind?   judgement-gate final {did} kept|partway|switched\n"
        f"Once you know:       judgement-gate resolve {did} me|ai|both|neither"
    )
