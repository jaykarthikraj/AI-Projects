import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.registry import ToolSpec
import tools.workspace as workspace
from tools.workspace import resolve_in_workspace

MAX_MATCHES = 40
SKIP_DIRS = {".git", ".pytest_cache", "__pycache__", "sessions"}


def _iter_files(root: Path):
    root_workspace = workspace.WORKSPACE.resolve()
    root = root.resolve()
    if root.is_file():
        yield root
        return
    for path in root.rglob("*"):
        resolved = path.resolve()
        if not resolved.is_file():
            continue
        relative = resolved.relative_to(root_workspace)
        if any(part in SKIP_DIRS or part.startswith(".") for part in relative.parts):
            continue
        yield resolved


def grep_fn(args: dict):
    pattern = str(args.get("pattern", ""))
    if not pattern:
        raise ValueError("pattern is required")
    raw = str(args.get("path", ".") or ".")
    root = resolve_in_workspace(raw)
    try:
        regex = re.compile(pattern, re.IGNORECASE)
    except re.error as exc:
        raise ValueError(f"invalid pattern: {exc}") from exc

    matches = []
    root_workspace = workspace.WORKSPACE.resolve()
    for path in _iter_files(root):
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (UnicodeDecodeError, OSError):
            continue
        relative = path.relative_to(root_workspace).as_posix()
        for number, line in enumerate(lines, start=1):
            if regex.search(line):
                matches.append({"path": relative, "line": number, "text": line})
                if len(matches) >= MAX_MATCHES:
                    return json.dumps(
                        {
                            "matches": matches,
                            "truncated": True,
                            "note": f"stopped at {MAX_MATCHES} matches; narrow the pattern or path",
                        }
                    )
    return json.dumps({"matches": matches, "truncated": False})


GREP = ToolSpec(
    name="grep",
    description="Search workspace text files for a pattern. Returns file, line number, and the matching line.",
    permission="read",
    fn=grep_fn,
    parameters={
        "type": "object",
        "properties": {
            "pattern": {
                "type": "string",
                "description": "Text or regular expression to search for",
            },
            "path": {
                "type": "string",
                "description": "File or directory to search. Default is the workspace root.",
            },
        },
        "required": ["pattern"],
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
    registry.register(GREP)

    found = registry.call("grep", {"pattern": "eigenvalues", "path": "notes.txt"})
    missing = registry.call("grep", {"pattern": "photosynthesis", "path": "notes.txt"})
    outside = registry.call(
        "grep",
        {
            "pattern": "damping",
            "path": r"E:\AI-Learning\GIT\Harness_Engineering\examples\mini-workspace",
        },
    )

    print("BLOCK: grep")
    print("Search stays inside the workspace. A miss is an empty list, not a crash.")
    print(f"  eigenvalues   -> ok={found.ok} value={found.value}")
    print(f"  photosynthesis -> ok={missing.ok} value={missing.value}")
    print(f"  outside       -> ok={outside.ok} code={outside.error.code}")
    print("EXPECTED: notes.txt line 1 matches eigenvalues; photosynthesis finds []; outside permission_denied.")
