from dataclasses import dataclass
from typing import Any, Callable
from domain.types import ToolError, ToolResult

@dataclass
class ToolSpec:
    name: str
    description: str
    permission: str
    fn: Callable[[dict], Any]

class Registry:
    def __init__(self):
        self.tools: dict[str, ToolSpec] = {}

    def register(self, spec: ToolSpec) -> None:
        self.tools[spec.name] = spec

    def call(self, name: str, args: dict) -> ToolResult:
        spec = self.tools.get(name)
        if spec is None:
            return ToolResult.failure(ToolError(
                code="not_found",
                category="invalid_input",
                message=f"unknown tool {name!r}; available: {sorted(self.tools)}",
                retryable=False,
                remediation="use one of the available tools; do not repeat this call",
            ))
        try:
            out = spec.fn(args)
        except Exception as e:
            return ToolResult.failure(ToolError(
                code="execution_failure",
                category="execution_failure",
                message=str(e),
                retryable=False,
                remediation="inspect the error and try a different approach",
            ))
        return ToolResult.success(out)