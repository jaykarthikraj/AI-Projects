"""Workspace fence shared by read, write, list, and grep."""

from pathlib import Path

WORKSPACE = Path(__file__).resolve().parents[1]


def set_workspace(path: Path) -> None:
    global WORKSPACE
    WORKSPACE = Path(path).resolve()


def resolve_in_workspace(raw: str) -> Path:
    root = WORKSPACE.resolve()
    path = Path(raw)
    candidate = path if path.is_absolute() else (root / path)
    resolved = candidate.resolve()
    if resolved != root and root not in resolved.parents:
        raise PermissionError(f"{raw} is outside the workspace")
    return resolved
