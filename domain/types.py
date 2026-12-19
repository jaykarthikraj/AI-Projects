from dataclasses import dataclass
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