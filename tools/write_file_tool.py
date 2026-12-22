import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.registry import ToolSpec
from tools.workspace import resolve_in_workspace


def write_file_fn(args: dict):
    raw = str(args.get("path", ""))
    content = str(args.get("content", ""))
    path = resolve_in_workspace(raw)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return f"wrote {raw} ({len(content)} chars)"


WRITE_FILE = ToolSpec(
    name="write_file",
    description="Create or replace a text file inside the workspace.",
    permission="write",
    fn=write_file_fn,
    parameters={
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "Path relative to the workspace, for example answer.txt",
            },
            "content": {
                "type": "string",
                "description": "Full text to write into the file",
            },
        },
        "required": ["path", "content"],
    },
)


if __name__ == "__main__":
    import os

    os.chdir(Path(__file__).resolve().parents[1])
    from tools.registry import Registry

    read_only = Registry()
    read_only.register(WRITE_FILE)
    denied_mode = read_only.call(
        "write_file", {"path": "answer.txt", "content": "should not write"}
    )

    allowed = Registry(allowed_permissions={"read", "write"})
    allowed.register(WRITE_FILE)
    inside = allowed.call(
        "write_file",
        {"path": "answer.txt", "content": "Linear algebra summary.\n"},
    )
    outside = allowed.call(
        "write_file",
        {
            "path": r"E:\AI-Learning\GIT\Harness_Engineering\examples\mini-workspace\answer.txt",
            "content": "no",
        },
    )

    print("BLOCK: write_file")
    print("Write needs write permission, and the path must stay inside the workspace.")
    print(f"  read-only mode -> ok={denied_mode.ok} code={denied_mode.error.code}")
    print(f"  inside         -> ok={inside.ok} value={inside.value!r}")
    print(f"  outside        -> ok={outside.ok} code={outside.error.code}")
    print("EXPECTED: read-only permission_denied; inside ok=True; outside permission_denied.")
