from pathlib import Path
from tools.registry import ToolSpec

def read_file_fn(args: dict):
    p = Path(args["path"])
    if not p.exists():
        raise FileNotFoundError(f"file not found: {p}")
    return p.read_text(encoding="utf-8")

READ_FILE = ToolSpec(
    name="read_file",
    description="Read a text file from the workspace. Args: {path: str}",
    permission="read",
    fn=read_file_fn,
)