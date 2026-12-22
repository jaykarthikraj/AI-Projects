"""Full thin-slice demo. Press Run here to see one complete mock turn."""

import os
from pathlib import Path

os.chdir(Path(__file__).resolve().parent)

from domain.types import Reply, ToolCall
from loop import run_loop
from providers.mock_provider import MockProvider
from sessions import reset_transcript
from tools.read_file_tool import READ_FILE
from tools.registry import Registry

reset_transcript()
Path("notes.txt").write_text("Linear algebra: vectors, matrices, eigenvalues.", encoding="utf-8")

reg = Registry()
reg.register(READ_FILE)

mock = MockProvider([
    Reply(tool_calls=[ToolCall("1", "read_file", {"path": "notes.txt"})]),
    Reply(text="Here is what notes.txt says: Linear algebra: vectors, matrices, eigenvalues."),
])

messages = run_loop(mock, reg, "what does notes.txt say?")

print("\n--- CONVERSATION ---")
for m in messages:
    role = m["role"]
    if role == "tool":
        result = m["result"]
        if result.ok:
            print(f"[tool result] ok=True value={result.value!r}")
        else:
            print(f"[tool result] ok=False code={result.error.code}")
    elif m.get("tool_calls"):
        for tc in m["tool_calls"]:
            print(f"[assistant asks] {tc.name}({tc.arguments})")
    else:
        print(f"[{role}] {m['text']}")

print("\n--- TRANSCRIPT FILE ---")
print(Path("sessions/default/transcript.jsonl").read_text(encoding="utf-8"))
print("EXPECTED: this transcript holds only this demo run.")
print("Tip: press Run on loop.py to see the port, the fence, and the turn limit.")
