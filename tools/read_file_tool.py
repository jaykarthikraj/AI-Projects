import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.registry import ToolSpec
from tools.workspace import resolve_in_workspace, set_workspace

__all__ = ["READ_FILE", "read_file_fn", "set_workspace"]


def read_file_fn(args: dict):
    raw = str(args.get("path", ""))
    path = resolve_in_workspace(raw)
    if not path.exists():
        raise FileNotFoundError(f"file not found: {raw}")
    return path.read_text(encoding="utf-8")


READ_FILE = ToolSpec(
    name="read_file",
    description="Read a text file from the workspace. Args: {path: str}",
    permission="read",
    fn=read_file_fn,
    parameters={
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "Path relative to the workspace, for example notes.txt",
            }
        },
        "required": ["path"],
    },
)


if __name__ == "__main__":
    import os

    os.chdir(Path(__file__).resolve().parents[1])
    from tools.registry import Registry

    Path("notes.txt").write_text(
        "Linear algebra: vectors, matrices, eigenvalues.", encoding="utf-8"
    )
    registry = Registry()
    registry.register(READ_FILE)

    inside = registry.call("read_file", {"path": "notes.txt"})
    outside = registry.call(
        "read_file",
        {"path": r"E:\AI-Learning\GIT\Harness_Engineering\examples\mini-workspace\notes.txt"},
    )

    print("BLOCK: read_file fence")
    print("A path inside the workspace is read. A path outside is a typed error.")
    print(f"  inside  -> ok={inside.ok} value={inside.value!r}")
    print(f"  outside -> ok={outside.ok} code={outside.error.code}")
    print(f"  remediation={outside.error.remediation}")
    print(f"  partial={outside.error.partial}")
    print("EXPECTED: inside ok=True; outside ok=False code=permission_denied; no crash.")
