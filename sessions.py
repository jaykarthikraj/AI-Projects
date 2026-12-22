"""Append-only transcript. The conversation lives in a file, not in the process."""

import json
from dataclasses import asdict
from pathlib import Path

SESSION_DIR = Path("sessions/default")


def set_session_dir(path: Path) -> None:
    global SESSION_DIR
    SESSION_DIR = Path(path)


def reset_transcript() -> None:
    """Clear this session's transcript. Used at the start of a demo run."""
    path = SESSION_DIR / "transcript.jsonl"
    if path.exists():
        path.unlink()


def save_message(msg: dict) -> None:
    SESSION_DIR.mkdir(parents=True, exist_ok=True)
    line = json.dumps(msg, default=lambda o: asdict(o) if hasattr(o, "__dataclass_fields__") else str(o))
    with open(SESSION_DIR / "transcript.jsonl", "a", encoding="utf-8") as f:
        f.write(line + "\n")


def load_transcript() -> list:
    path = SESSION_DIR / "transcript.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


if __name__ == "__main__":
    import os

    os.chdir(Path(__file__).resolve().parent)
    demo_dir = Path("sessions/round-b-demo")
    set_session_dir(demo_dir)
    reset_transcript()
    save_message({"role": "user", "text": "what does notes.txt say?"})
    save_message({"role": "assistant", "text": "It is about linear algebra."})
    loaded = load_transcript()

    print("BLOCK: sessions")
    print("Two messages were written, then read back from disk.")
    print(f"  file={demo_dir / 'transcript.jsonl'}")
    print(f"  lines={len(loaded)}")
    for row in loaded:
        print(f"  [{row['role']}] {row['text']}")
    print("EXPECTED: 2 lines, user then assistant. The process can exit; the file remains.")
