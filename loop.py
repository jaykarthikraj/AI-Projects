from providers.mock_provider import Reply
from tools.registry import Registry
from sessions import save_message

def run_loop(provider, registry: Registry, user_message: str, max_turns: int = 10) -> list:
    messages = [{"role": "user", "text": user_message}]
    save_message(messages[-1])

    for _ in range(max_turns):
        reply: Reply = provider.complete(messages, tools=list(registry.tools.values()))
        msg = {"role": "assistant", "text": reply.text, "tool_calls": reply.tool_calls}
        messages.append(msg)
        save_message(msg)

        if not reply.tool_calls:
            return messages

        for tc in reply.tool_calls:
            result = registry.call(tc.name, tc.arguments)
            tmsg = {"role": "tool", "tool_call_id": tc.id, "result": result}
            messages.append(tmsg)
            save_message(tmsg)

    return messages