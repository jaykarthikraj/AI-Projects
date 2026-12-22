import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.registry import ToolSpec
from tools.workspace import resolve_in_workspace


def list_dir_fn(args: dict):
    raw = str(args.get("path", ".") or ".")
    path = resolve_in_workspace(raw)
    if not path.is_dir():
        raise NotADirectoryError(f"no directory at {raw}")
    names = sorted(child.name for child in path.iterdir() if not child.name.startswith("."))
    return json.dumps(names)


LIST_DIR = ToolSpec(
    name="list_dir",
    description="List the names in a workspace directory. Default path is .",
    permission="read",
    fn=list_dir_fn,
    parameters={
        "type": "object",
        "properties": {
            "path": {
                "type": "string",
                "description": "Directory relative to the workspace. Use . for the workspace root.",
            }
        },
        "required": [],
    },
)


if __name__ == "__main__":
    import os

    os.chdir(Path(__file__).resolve().parents[1])
    from tools.registry import Registry

    registry = Registry()
    registry.register(LIST_DIR)

    inside = registry.call("list_dir", {"path": "."})
    outside = registry.call(
        "list_dir",
        {"path": r"E:\AI-Learning\GIT\Harness_Engineering\examples\mini-workspace"},
    )

    print("BLOCK: list_dir")
    print("Listing stays inside the workspace. An outside folder is a typed error.")
    print(f"  inside  -> ok={inside.ok} value={inside.value}")
    print(f"  outside -> ok={outside.ok} code={outside.error.code}")
    print("EXPECTED: inside lists notes.txt and hides dotfiles; outside permission_denied.")
