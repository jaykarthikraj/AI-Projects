"""Groq adapter. Same port as the mock: complete(messages, tools) -> Reply.

The loop does not import this file. The demo does. The API key comes from
GROQ_API_KEY, or from a local .env file. The key is never written into code.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from domain.types import Reply, ToolCall

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_MODEL = "qwen/qwen3.8-27b"


def load_local_env(path: Path | None = None) -> None:
    env_path = path or Path(__file__).resolve().parents[1] / ".env"
    if not env_path.exists():
        return
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def tool_result_text(result) -> str:
    if result.ok:
        return str(result.value)
    error = result.error
    return json.dumps(
        {
            "ok": False,
            "code": error.code,
            "message": error.message,
            "remediation": error.remediation,
            "partial": error.partial,
        }
    )


def to_groq_messages(messages: list) -> list[dict]:
    converted = []
    if not any(message.get("role") == "system" and not message.get("partial") for message in messages):
        converted.append(
            {
                "role": "system",
                "content": (
                    "You are a general-purpose agent. Use the tools when you need a fact. "
                    "When the work is done, answer in plain text and stop."
                ),
            }
        )
    for message in messages:
        role = message.get("role")
        if role == "user":
            converted.append({"role": "user", "content": message.get("text", "")})
        elif role == "assistant":
            item = {"role": "assistant", "content": message.get("text") or None}
            calls = message.get("tool_calls") or []
            if calls:
                item["tool_calls"] = [
                    {
                        "id": call.id,
                        "type": "function",
                        "function": {
                            "name": call.name,
                            "arguments": json.dumps(call.arguments),
                        },
                    }
                    for call in calls
                ]
            converted.append(item)
        elif role == "tool":
            converted.append(
                {
                    "role": "tool",
                    "tool_call_id": message.get("tool_call_id"),
                    "content": tool_result_text(message["result"]),
                }
            )
        elif role == "system" and message.get("text"):
            converted.append({"role": "system", "content": message["text"]})
    return converted


def to_groq_tools(tools: list) -> list[dict]:
    converted = []
    for tool in tools:
        converted.append(
            {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": getattr(
                        tool,
                        "parameters",
                        {"type": "object", "properties": {}},
                    ),
                },
            }
        )
    return converted


def reply_from_groq(payload: dict) -> Reply:
    message = payload["choices"][0]["message"]
    calls = []
    for raw in message.get("tool_calls") or []:
        arguments = raw.get("function", {}).get("arguments") or "{}"
        if isinstance(arguments, str):
            arguments = json.loads(arguments or "{}")
        calls.append(
            ToolCall(
                id=raw.get("id") or "call",
                name=raw["function"]["name"],
                arguments=arguments,
            )
        )
    return Reply(text=message.get("content") or "", tool_calls=calls)


class GroqProvider:
    def __init__(self, api_key: str | None = None, model: str | None = None, timeout: int = 60):
        load_local_env()
        self.api_key = api_key or os.environ.get("GROQ_API_KEY", "")
        self.model = model or os.environ.get("GROQ_MODEL", DEFAULT_MODEL)
        self.timeout = timeout
        if not self.api_key:
            raise RuntimeError(
                "GROQ_API_KEY is missing. Set it in the environment, or put "
                "GROQ_API_KEY=... in edgent-thin-slice/.env"
            )

    def complete(self, messages: list, tools: list) -> Reply:
        body = {
            "model": self.model,
            "messages": to_groq_messages(messages),
            "tools": to_groq_tools(tools),
            "tool_choice": "auto",
        }
        request = urllib.request.Request(
            GROQ_URL,
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
                # Cloudflare error 1010 blocks Python's default urllib signature.
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) edgent-thin-slice/0.1",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"Groq HTTP {exc.code}: {detail}") from exc
        return reply_from_groq(payload)


if __name__ == "__main__":
    os.chdir(Path(__file__).resolve().parents[1])

    from loop import run_loop
    from sessions import reset_transcript
    from tools.grep_tool import GREP
    from tools.list_dir_tool import LIST_DIR
    from tools.read_file_tool import READ_FILE
    from tools.registry import Registry
    from tools.write_file_tool import WRITE_FILE

    print("BLOCK: Groq provider")
    print(f"Model: {os.environ.get('GROQ_MODEL', DEFAULT_MODEL)}")
    print("Same loop as the mock. This provider asks a real model.")

    try:
        provider = GroqProvider()
    except RuntimeError as exc:
        print(f"  {exc}")
        print("EXPECTED: after the key is set, the model chooses read_file, then answers.")
        raise SystemExit(2)

    Path("notes.txt").write_text(
        "Linear algebra: vectors, matrices, eigenvalues.", encoding="utf-8"
    )
    answer = Path("answer.txt")
    if answer.exists():
        answer.unlink()

    registry = Registry(allowed_permissions={"read", "write"})
    registry.register(LIST_DIR)
    registry.register(READ_FILE)
    registry.register(GREP)
    registry.register(WRITE_FILE)
    reset_transcript()

    question = (
        "Use grep on notes.txt to find where eigenvalues is mentioned. "
        "Then write the matching file and line into answer.txt, and tell me what you found."
    )
    try:
        messages = run_loop(provider, registry, question)
    except RuntimeError as exc:
        print(f"  {exc}")
        print("EXPECTED: the model greps, writes answer.txt, then answers.")
        raise SystemExit(1)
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
                print(f"  [assistant asks] {call.name}({call.arguments})")
        else:
            print(f"  [{role}] {message['text']}")
    print()
    if answer.exists():
        print("answer.txt:", answer.read_text(encoding="utf-8").strip())
    else:
        print("answer.txt: (not written)")
    print("EXPECTED: the model uses grep, writes answer.txt, then answers in plain text.")
