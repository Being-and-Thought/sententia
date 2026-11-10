"""MCP adapter: works with any MCP client. Soft enforcement (the model chooses to comply)."""
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from .. import ledger, prompts, trigger

server = MCPServer("judgement-gate", instructions=prompts.MCP_INSTRUCTIONS)


@server.tool()
def commit_take(task: str, take: str) -> str:
    """Record the user's own take on a task BEFORE the AI answers. Returns a decision id.
    Rejects vague takes: ask the user again for what they would do and why."""
    if trigger.is_weak_take(take):
        raise ToolError(prompts.WEAK_TAKE)  # ToolError text reaches the model; other exceptions are masked
    return ledger.commit(task, take, source="mcp")


@server.tool()
def record_ai_answer(decision_id: str, ai_answer_summary: str, agrees_with_user: bool) -> str:
    """Record a one-line summary of the AI's answer and whether it agrees with the user's take."""
    ledger.record_ai(decision_id, ai_answer_summary, agrees_with_user)
    return "recorded"


@server.tool()
def resolve_decision(decision_id: str, winner: str) -> str:
    """Once the outcome is known, record who was right: me | ai | both | neither ('me' = the user)."""
    ledger.resolve(decision_id, winner)
    return "resolved"


@server.tool()
def calibration_stats() -> dict:
    """The user's record: how often they agree with the AI, and who is right when they disagree."""
    return ledger.stats()


def main() -> None:
    server.run()


if __name__ == "__main__":
    main()
