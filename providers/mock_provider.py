"""A scripted stand-in. It replays replies. It is not a model."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from domain.types import Reply, ToolCall


class MockProvider:
    def __init__(self, script: list[Reply]):
        self.script = list(script)
        self._i = 0

    def complete(self, messages: list, tools: list) -> Reply:
        if self._i >= len(self.script):
            return Reply(text="[mock: script exhausted]")
        reply = self.script[self._i]
        self._i += 1
        return reply


if __name__ == "__main__":
    import os

    os.chdir(Path(__file__).resolve().parents[1])
    mock = MockProvider(
        [
            Reply(tool_calls=[ToolCall("1", "read_file", {"path": "notes.txt"})]),
            Reply(text="notes.txt is about linear algebra."),
        ]
    )
    first = mock.complete(messages=[], tools=[])
    second = mock.complete(messages=[{"role": "tool"}], tools=["ignored"])

    print("BLOCK: mock provider")
    print("The mock ignores the briefing. It returns the next scripted reply.")
    print(f"  call 1 tool={first.tool_calls[0].name} path={first.tool_calls[0].arguments['path']}")
    print(f"  call 2 text={second.text}")
    print("EXPECTED: first reply asks for read_file; second reply is plain text.")
