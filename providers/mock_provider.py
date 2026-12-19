from dataclasses import dataclass, field
from typing import Any

@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict

@dataclass
class Reply:
    text: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)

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