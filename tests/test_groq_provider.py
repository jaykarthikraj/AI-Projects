from domain.types import ToolCall, ToolError, ToolResult
from providers.groq_provider import reply_from_groq, to_groq_messages, to_groq_tools
from tools.read_file_tool import READ_FILE


def test_loop_messages_become_groq_messages():
    messages = [
        {"role": "user", "text": "what does notes.txt say?"},
        {
            "role": "assistant",
            "text": "",
            "tool_calls": [ToolCall("1", "read_file", {"path": "notes.txt"})],
        },
        {
            "role": "tool",
            "tool_call_id": "1",
            "result": ToolResult.success("Linear algebra"),
        },
    ]
    converted = to_groq_messages(messages)
    assert converted[0]["role"] == "system"
    assert converted[1] == {"role": "user", "content": "what does notes.txt say?"}
    assert converted[2]["tool_calls"][0]["function"]["name"] == "read_file"
    assert converted[3]["role"] == "tool"
    assert converted[3]["tool_call_id"] == "1"
    assert converted[3]["content"] == "Linear algebra"


def test_failed_tool_result_is_sent_back_as_text():
    messages = [
        {
            "role": "tool",
            "tool_call_id": "1",
            "result": ToolResult.failure(
                ToolError(
                    code="permission_denied",
                    category="permission",
                    message="outside",
                    remediation="use a path inside the workspace",
                )
            ),
        }
    ]
    converted = to_groq_messages(messages)
    assert "permission_denied" in converted[-1]["content"]
    assert "use a path inside the workspace" in converted[-1]["content"]


def test_tool_spec_becomes_a_groq_function():
    tools = to_groq_tools([READ_FILE])
    assert tools[0]["function"]["name"] == "read_file"
    assert tools[0]["function"]["parameters"]["required"] == ["path"]


def test_groq_tool_call_becomes_a_reply():
    payload = {
        "choices": [
            {
                "message": {
                    "content": None,
                    "tool_calls": [
                        {
                            "id": "call_1",
                            "function": {
                                "name": "read_file",
                                "arguments": "{\"path\": \"notes.txt\"}",
                            },
                        }
                    ],
                }
            }
        ]
    }
    reply = reply_from_groq(payload)
    assert reply.tool_calls[0].name == "read_file"
    assert reply.tool_calls[0].arguments == {"path": "notes.txt"}
