from domain.types import ToolError, ToolResult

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