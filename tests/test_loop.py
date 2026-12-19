from providers.mock_provider import MockProvider, Reply, ToolCall
from tools.registry import Registry
from tools.read_file_tool import READ_FILE
from loop import run_loop
from pathlib import Path

def test_loop_runs_tool_then_stops_on_plain_text(tmp_path):
    (tmp_path / "notes.txt").write_text("hello world")
    reg = Registry(); reg.register(READ_FILE)
    script = [
        Reply(tool_calls=[ToolCall("1", "read_file", {"path": str(tmp_path / "notes.txt")})]),
        Reply(text="done"),
    ]
    provider = MockProvider(script)
    msgs = run_loop(provider, reg, "read notes.txt")
    assert msgs[-1]["text"] == "done"
    assert any(m["role"] == "tool" and m["result"].value == "hello world" for m in msgs)