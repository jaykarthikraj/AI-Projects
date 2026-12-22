"""Shared shapes. The loop, the tools, and every provider speak these.

Nothing here imports a provider, a tool, or a file. If a type lives here,
swapping the model cannot change what a reply or a tool result looks like.
"""

# Running this file directly puts domain/ on sys.path, and this filename
# would then hide Python's own types module. Drop that entry before imports.
import os
import sys

_DOMAIN_DIR = os.path.dirname(os.path.abspath(__file__))
if sys.path and os.path.abspath(sys.path[0]) == _DOMAIN_DIR:
    sys.path.pop(0)

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ToolError:
    code: str
    category: str
    message: str
    retryable: bool = False
    remediation: str = ""
    partial: Any = None


@dataclass(frozen=True)
class ToolResult:
    ok: bool
    value: Any = None
    error: ToolError | None = None

    @classmethod
    def success(cls, value: Any) -> "ToolResult":
        return cls(ok=True, value=value)

    @classmethod
    def failure(cls, error: ToolError) -> "ToolResult":
        return cls(ok=False, error=error)


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict


@dataclass
class Reply:
    """One model response: plain text, tool calls, or both."""

    text: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)


if __name__ == "__main__":
    os.chdir(os.path.dirname(_DOMAIN_DIR))
    failed = ToolResult.failure(
        ToolError(
            code="timeout",
            category="timeout",
            message="render exceeded 30s",
            retryable=True,
            remediation="reduce scene complexity or raise timeout",
            partial={"beats_done": 18},
        )
    )
    reply = Reply(
        text="",
        tool_calls=[ToolCall(id="1", name="read_file", arguments={"path": "notes.txt"})],
    )

    print("BLOCK: domain types")
    print("A failed tool result is data. It carries a remedy and any partial work.")
    print(f"  ok={failed.ok}")
    print(f"  code={failed.error.code}")
    print(f"  remediation={failed.error.remediation}")
    print(f"  partial={failed.error.partial}")
    print("A reply can ask for a tool without answering yet.")
    print(f"  text={reply.text!r}")
    print(f"  tool={reply.tool_calls[0].name}({reply.tool_calls[0].arguments})")
    print("EXPECTED: ok=False, partial beats_done=18, one read_file call.")
