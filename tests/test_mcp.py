"""MCP server smoke test (needs the mcp extra): python3 -m tests.test_mcp"""
import asyncio
import os
import tempfile

import pytest

LOG = os.environ["JUDGEMENT_GATE_LOG"] = os.path.join(tempfile.mkdtemp(), "log.jsonl")
pytest.importorskip("mcp")
from mcp.server.mcpserver.exceptions import ToolError  # noqa: E402

from judgement_gate.adapters.mcp import server  # noqa: E402


def setup_module():
    os.environ["JUDGEMENT_GATE_LOG"] = LOG


async def _run():
    names = [t.name for t in await server.list_tools()]
    assert names == ["commit_take", "record_ai_answer", "record_final_decision", "resolve_decision",
                     "calibration_stats"], names
    with pytest.raises(ToolError, match="isn't a take"):
        await server.call_tool("commit_take", {"task": "fund", "take": "not sure"})
    ok = await server.call_tool("commit_take", {"task": "fund", "take": "the tracker, because fees are lowest"})
    assert not ok.is_error and len(ok.structured_content["result"]) == 8
    with pytest.raises(ToolError, match="kept, partway, switched"):
        await server.call_tool("record_final_decision", {"decision_id": ok.structured_content["result"], "final": "x"})
    with pytest.raises(ToolError, match="no decision"):
        await server.call_tool("resolve_decision", {"decision_id": "nope", "winner": "me"})


def test_mcp():
    asyncio.run(_run())


if __name__ == "__main__":
    test_mcp()
    print("ok")
