from pathlib import Path
from providers.mock_provider import MockProvider, Reply, ToolCall
from tools.registry import Registry
from tools.read_file_tool import READ_FILE
from loop import run_loop

# 1. create a sample file for the tool to read
Path("notes.txt").write_text("Linear algebra: vectors, matrices, eigenvalues.", encoding="utf-8")

# 2. set up the registry with one tool
reg = Registry()
reg.register(READ_FILE)

# 3. script the Mock: turn 1 asks for the tool, turn 2 says "done"
mock = MockProvider([
    Reply(tool_calls=[ToolCall("1", "read_file", {"path": "notes.txt"})]),
    Reply(text="Here is what notes.txt says: Linear algebra: vectors, matrices, eigenvalues."),
])

# 4. run the loop and show the conversation
messages = run_loop(mock, reg, "what does notes.txt say?")

print("\n--- CONVERSATION ---")
for m in messages:
    role = m["role"]
    if role == "tool":
        print(f"[tool result] ok={m['result'].ok} value={m['result'].value!r}")
    elif m.get("tool_calls"):
        for tc in m["tool_calls"]:
            print(f"[assistant asks] {tc.name}({tc.arguments})")
    else:
        print(f"[{role}] {m['text']}")

print("\n--- TRANSCRIPT FILE ---")
print(Path("sessions/default/transcript.jsonl").read_text(encoding="utf-8"))