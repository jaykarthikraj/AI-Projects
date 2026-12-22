"""Type a question. The same loop runs with Groq and the workspace tools.

Usage:
    python ask.py
    python ask.py "What does notes.txt say?"
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))

from loop import run_loop
from providers.groq_provider import DEFAULT_MODEL, GroqProvider
from sessions import reset_transcript
from tools.grep_tool import GREP
from tools.list_dir_tool import LIST_DIR
from tools.read_file_tool import READ_FILE
from tools.registry import Registry
from tools.write_file_tool import WRITE_FILE


def build_registry() -> Registry:
    registry = Registry(allowed_permissions={"read", "write"})
    registry.register(LIST_DIR)
    registry.register(READ_FILE)
    registry.register(GREP)
    registry.register(WRITE_FILE)
    return registry


def print_turn(messages: list) -> None:
    print()
    for message in messages:
        role = message["role"]
        if role == "tool":
            result = message["result"]
            if result.ok:
                print(f"  [tool result] ok=True value={result.value!r}")
            else:
                print(f"  [tool result] ok=False code={result.error.code}")
        elif message.get("tool_calls"):
            for call in message["tool_calls"]:
                print(f"  [tool] {call.name}({call.arguments})")
        elif role == "assistant":
            print(f"  [answer] {message['text']}")
        elif role == "system":
            print(f"  [system] {message['text']}")
    print()


def run_question(provider: GroqProvider, registry: Registry, question: str) -> None:
    try:
        messages = run_loop(provider, registry, question)
    except RuntimeError as exc:
        print(f"  {exc}")
        return
    print_turn(messages)


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    print("BLOCK: prompt")
    print(f"Model: {os.environ.get('GROQ_MODEL', DEFAULT_MODEL)}")
    print("Tools: list_dir, read_file, grep, write_file")
    print("Each question is one turn. Type quit to stop.")

    try:
        provider = GroqProvider()
    except RuntimeError as exc:
        print(f"  {exc}")
        return 2

    registry = build_registry()
    reset_transcript()

    if argv:
        run_question(provider, registry, " ".join(argv))
        return 0

    while True:
        try:
            question = input("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if not question or question.lower() in {"quit", "exit"}:
            return 0
        run_question(provider, registry, question)


if __name__ == "__main__":
    raise SystemExit(main())
