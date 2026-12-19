import json
from pathlib import Path
from dataclasses import asdict

SESSION_DIR = Path("sessions/default")

def save_message(msg: dict) -> None:
    SESSION_DIR.mkdir(parents=True, exist_ok=True)
    line = json.dumps(msg, default=lambda o: asdict(o) if hasattr(o, "__dataclass_fields__") else str(o))
    with open(SESSION_DIR / "transcript.jsonl", "a", encoding="utf-8") as f:
        f.write(line + "\n")

def load_transcript() -> list:
    p = SESSION_DIR / "transcript.jsonl"
    if not p.exists():
        return []
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]