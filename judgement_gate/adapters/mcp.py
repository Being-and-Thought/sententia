"""MCP adapter: works with any MCP client. Soft enforcement (the model chooses to comply)."""
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from .. import ledger, prompts, trigger

server = MCPServer("judgement-gate", instructions=prompts.MCP_INSTRUCTIONS)


@server.tool()
def commit_take(task: str, take: str, confidence: int | None = None) -> str:
    """Record the user's own take on a task BEFORE the AI answers. Returns a decision id.
    confidence is the user's own 0-100 rating, if they gave one. Rejects vague takes: ask again for what
    they would do and why."""
    if trigger.is_weak_take(take):
        raise ToolError(prompts.WEAK_TAKE)  # ToolError text reaches the model; other exceptions are masked
    if confidence is not None and not 0 <= confidence <= 100:
        raise ToolError("confidence must be between 0 and 100")
    if confidence is None and ledger.gate_level() == "firm":
        raise ToolError(prompts.FIRM_TAKE)
    return ledger.commit(task, take, source="mcp", confidence=confidence)


@server.tool()
def record_ai_answer(decision_id: str, ai_answer_summary: str, agrees_with_user: bool) -> str:
    """Record a one-line summary of the AI's answer and whether it agrees with the user's take."""
    _checked(ledger.record_ai, decision_id, ai_answer_summary, agrees_with_user, "self")
    return "recorded"


@server.tool()
def record_final_decision(decision_id: str, final: str) -> str:
    """After the user has read your answer: did they keep their own view, move partway towards yours, or switch
    to yours? kept | partway | switched"""
    _checked(ledger.record_final, decision_id, final)
    return "recorded"


@server.tool()
def resolve_decision(decision_id: str, winner: str) -> str:
    """Once the outcome is known, record who was right: me | ai | both | neither ('me' = the user)."""
    _checked(ledger.resolve, decision_id, winner)
    return "resolved"


@server.tool()
def calibration_stats() -> dict:
    """The user's record: how often they agree with the AI, and who is right when they disagree."""
    return ledger.stats()


def _checked(fn, *args) -> None:
    """Pass a bad id or value back to the model as a readable tool error."""
    try:
        fn(*args)
    except (KeyError, ValueError) as e:
        raise ToolError(str(e)) from e


def main() -> None:
    server.run()


if __name__ == "__main__":
    main()
