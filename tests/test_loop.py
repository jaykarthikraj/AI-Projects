from domain.types import Reply, ToolCall
from loop import run_loop
from providers.echo_provider import EchoProvider
from providers.mock_provider import MockProvider
from tools.read_file_tool import READ_FILE
from tools.workspace import set_workspace
from tools.registry import Registry


def test_loop_runs_tool_then_stops_on_plain_text(tmp_path):
    set_workspace(tmp_path)
    (tmp_path / "notes.txt").write_text("hello world")
    reg = Registry()
    reg.register(READ_FILE)
    script = [
        Reply(tool_calls=[ToolCall("1", "read_file", {"path": "notes.txt"})]),
        Reply(text="done"),
    ]
    provider = MockProvider(script)
    msgs = run_loop(provider, reg, "read notes.txt")
    assert msgs[-1]["text"] == "done"
    assert any(m["role"] == "tool" and m["result"].value == "hello world" for m in msgs)


def test_same_loop_runs_a_second_provider_with_no_loop_change():
    reg = Registry()
    reg.register(READ_FILE)
    msgs = run_loop(EchoProvider(), reg, "hello")
    assert msgs[-1]["role"] == "assistant"
    assert msgs[-1]["text"] == "echo: hello"
    assert msgs[-1]["tool_calls"] == []


def test_loop_continues_after_a_permission_error(tmp_path):
    set_workspace(tmp_path)
    (tmp_path / "notes.txt").write_text("hello world")
    outside = tmp_path.parent / "outside.txt"
    outside.write_text("secret", encoding="utf-8")
    reg = Registry()
    reg.register(READ_FILE)
    provider = MockProvider(
        [
            Reply(tool_calls=[ToolCall("1", "read_file", {"path": str(outside)})]),
            Reply(text="I saw the permission error and stopped."),
        ]
    )
    msgs = run_loop(provider, reg, "read outside")
    tool_msg = next(m for m in msgs if m["role"] == "tool")
    assert tool_msg["result"].ok is False
    assert tool_msg["result"].error.code == "permission_denied"
    assert msgs[-1]["text"] == "I saw the permission error and stopped."


def test_max_turns_records_an_honest_partial_note(tmp_path):
    set_workspace(tmp_path)
    (tmp_path / "notes.txt").write_text("hello world")
    reg = Registry()
    reg.register(READ_FILE)
    provider = MockProvider(
        [
            Reply(tool_calls=[ToolCall(str(i), "read_file", {"path": "notes.txt"})])
            for i in range(5)
        ]
    )
    msgs = run_loop(provider, reg, "keep going", max_turns=3)
    assert msgs[-1]["partial"] is True
    assert "LOOP STOPPED: max_turns=3 exhausted" in msgs[-1]["text"]
    assert "last action: read_file" in msgs[-1]["text"]
