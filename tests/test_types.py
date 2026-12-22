from domain.types import Reply, ToolCall, ToolError, ToolResult


def test_failed_tool_result_carries_remediation_and_partial():
    r = ToolResult.failure(ToolError(
        code="timeout",
        category="timeout",
        message="render exceeded 30s",
        retryable=True,
        remediation="reduce scene complexity or raise timeout",
        partial={"beats_done": 18},
    ))
    assert r.ok is False
    assert r.error.retryable is True
    assert r.error.remediation != ""
    assert r.error.partial == {"beats_done": 18}


def test_reply_and_tool_call_live_in_domain():
    reply = Reply(tool_calls=[ToolCall("1", "read_file", {"path": "notes.txt"})])
    assert reply.tool_calls[0].name == "read_file"
    assert reply.text == ""
