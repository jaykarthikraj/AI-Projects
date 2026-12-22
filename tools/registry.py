"""One door for every tool call. Failures come back as ToolResult, not exceptions."""

import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from domain.types import ToolError, ToolResult


@dataclass
class ToolSpec:
    name: str
    description: str
    permission: str
    fn: Callable[[dict], Any]
    parameters: dict = field(
        default_factory=lambda: {"type": "object", "properties": {}}
    )


class Registry:
    def __init__(self, allowed_permissions: set[str] | None = None):
        self.tools: dict[str, ToolSpec] = {}
        self.allowed_permissions = set(allowed_permissions or {"read"})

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
        if spec.permission not in self.allowed_permissions:
            return ToolResult.failure(ToolError(
                code="permission_denied",
                category="permission",
                message=(
                    f"tool {name!r} needs permission {spec.permission!r}; "
                    f"allowed: {sorted(self.allowed_permissions)}"
                ),
                retryable=False,
                remediation="use a tool whose permission is allowed in this mode",
            ))
        try:
            out = spec.fn(args)
        except PermissionError as e:
            return ToolResult.failure(ToolError(
                code="permission_denied",
                category="permission",
                message=str(e),
                retryable=False,
                remediation="use a path inside the workspace",
                partial=None,
            ))
        except Exception as e:
            return ToolResult.failure(ToolError(
                code="execution_failure",
                category="execution_failure",
                message=str(e),
                retryable=False,
                remediation="inspect the error and try a different approach",
            ))
        return ToolResult.success(out)


if __name__ == "__main__":
    import os

    os.chdir(Path(__file__).resolve().parents[1])
    from tools.grep_tool import GREP
    from tools.list_dir_tool import LIST_DIR
    from tools.read_file_tool import READ_FILE
    from tools.write_file_tool import WRITE_FILE

    Path("notes.txt").write_text(
        "Linear algebra: vectors, matrices, eigenvalues.", encoding="utf-8"
    )
    read_only = Registry()
    read_only.register(READ_FILE)
    read_only.register(LIST_DIR)
    read_only.register(GREP)
    read_only.register(WRITE_FILE)

    allowed = read_only.call("read_file", {"path": "notes.txt"})
    listed = read_only.call("list_dir", {"path": "."})
    searched = read_only.call("grep", {"pattern": "eigenvalues"})
    denied = read_only.call("write_file", {"path": "notes.txt", "content": "no"})
    missing = read_only.call("delete_everything", {})

    writable = Registry(allowed_permissions={"read", "write"})
    writable.register(WRITE_FILE)
    wrote = writable.call(
        "write_file",
        {"path": "answer.txt", "content": "Registry allowed this write.\n"},
    )

    print("BLOCK: tool registry")
    print("Read and list are allowed. Write is denied until write permission is on.")
    print(f"  read_file  -> ok={allowed.ok} value={allowed.value!r}")
    print(f"  list_dir   -> ok={listed.ok} value={listed.value}")
    print(f"  grep       -> ok={searched.ok} value={searched.value}")
    print(f"  write_file in read-only -> ok={denied.ok} code={denied.error.code}")
    print(f"  write_file with write on -> ok={wrote.ok} value={wrote.value!r}")
    print(f"  delete_everything -> ok={missing.ok} code={missing.error.code}")
    print("EXPECTED: read, list, and grep ok=True; read-only write permission_denied;")
    print("          write with permission ok=True; unknown code=not_found.")
