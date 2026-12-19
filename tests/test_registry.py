from tools.registry import Registry, ToolSpec
from tools.read_file_tool import READ_FILE

def test_unknown_tool_returns_failure_not_exception():
    reg = Registry()
    reg.register(READ_FILE)
    r = reg.call("delete_everything", {})
    assert r.ok is False
    assert r.error.code == "not_found"
    assert r.error.retryable is False
    assert "read_file" in r.error.remediation or "available" in r.error.message