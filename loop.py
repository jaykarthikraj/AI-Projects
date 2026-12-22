"""The thin loop. It talks to a provider port, never to a specific model."""

from domain.types import Reply
from providers.port import Provider
from sessions import save_message
from tools.registry import Registry


def run_loop(provider: Provider, registry: Registry, user_message: str, max_turns: int = 10) -> list:
    messages = [{"role": "user", "text": user_message}]
    save_message(messages[-1])
    last_action = "none"

    for _ in range(max_turns):
        reply: Reply = provider.complete(messages, tools=list(registry.tools.values()))
        msg = {"role": "assistant", "text": reply.text, "tool_calls": reply.tool_calls}
        messages.append(msg)
        save_message(msg)

        if not reply.tool_calls:
            return messages

        for tc in reply.tool_calls:
            last_action = tc.name
            result = registry.call(tc.name, tc.arguments)
            tmsg = {"role": "tool", "tool_call_id": tc.id, "result": result}
            messages.append(tmsg)
            save_message(tmsg)

    note = (
        f"LOOP STOPPED: max_turns={max_turns} exhausted; partial=True; "
        f'note="stopped at budget, {max_turns} turns; last action: {last_action}"'
    )
    stop = {"role": "system", "text": note, "partial": True}
    messages.append(stop)
    save_message(stop)
    return messages


def _print_conversation(title: str, messages: list) -> None:
    print(title)
    for message in messages:
        role = message["role"]
        if role == "tool":
            result = message["result"]
            if result.ok:
                print(f"  [tool result] ok=True value={result.value!r}")
            else:
                err = result.error
                print(
                    f"  [tool result] ok=False code={err.code} "
                    f"remediation={err.remediation!r} partial={err.partial}"
                )
        elif message.get("tool_calls"):
            for call in message["tool_calls"]:
                print(f"  [assistant asks] {call.name}({call.arguments})")
        else:
            print(f"  [{role}] {message['text']}")


if __name__ == "__main__":
    import os
    from pathlib import Path

    os.chdir(Path(__file__).resolve().parent)

    from domain.types import ToolCall
    from providers.echo_provider import EchoProvider
    from providers.mock_provider import MockProvider
    from sessions import load_transcript, reset_transcript
    from tools.read_file_tool import READ_FILE

    Path("notes.txt").write_text(
        "Linear algebra: vectors, matrices, eigenvalues.", encoding="utf-8"
    )
    registry = Registry()
    registry.register(READ_FILE)
    reset_transcript()

    mock = MockProvider(
        [
            Reply(tool_calls=[ToolCall("1", "read_file", {"path": "notes.txt"})]),
            Reply(text="Here is what notes.txt says: Linear algebra: vectors, matrices, eigenvalues."),
        ]
    )
    echo = EchoProvider()
    fence_mock = MockProvider(
        [
            Reply(
                tool_calls=[
                    ToolCall(
                        "1",
                        "read_file",
                        {
                            "path": r"E:\AI-Learning\GIT\Harness_Engineering\examples\mini-workspace\notes.txt"
                        },
                    )
                ]
            ),
            Reply(text="That path was outside the workspace, so I stopped and reported the error."),
        ]
    )
    endless = MockProvider(
        [
            Reply(tool_calls=[ToolCall(str(i), "read_file", {"path": "notes.txt"})])
            for i in range(1, 6)
        ]
    )

    print("BLOCK: the loop, through the provider port")
    print("Same run_loop. Two providers. The loop code does not change.")
    print()
    mock_messages = run_loop(mock, registry, "what does notes.txt say?")
    _print_conversation("RUN 1 — MockProvider (scripted tool, then an answer)", mock_messages)
    print()
    echo_messages = run_loop(echo, registry, "what does notes.txt say?")
    _print_conversation("RUN 2 — EchoProvider (plain text, no tool)", echo_messages)
    print()
    fence_messages = run_loop(fence_mock, registry, "read a file outside the workspace")
    _print_conversation(
        "RUN 3 — fence: outside path is a typed error; the loop continues",
        fence_messages,
    )
    print()
    budget_messages = run_loop(endless, registry, "keep reading", max_turns=3)
    _print_conversation("RUN 4 — max_turns=3, the mock never answers in plain text", budget_messages)
    print()
    recorded = [row for row in load_transcript() if row.get("partial")]
    print("TRANSCRIPT NOTE:", recorded[-1]["text"] if recorded else "(missing)")
    print()
    print("EXPECTED: run 1 reads then answers; run 2 echoes; run 3 shows permission_denied and continues;")
    print("          run 4 prints LOOP STOPPED and the transcript records that note.")
