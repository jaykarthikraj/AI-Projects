"""A second provider, used only to prove the loop is provider-blind.

It ignores tools and always answers in plain text. If the same loop can
run this and the mock with no loop-code change, the port is real.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from domain.types import Reply


class EchoProvider:
    def complete(self, messages: list, tools: list) -> Reply:
        user = next((m.get("text", "") for m in messages if m.get("role") == "user"), "")
        return Reply(text=f"echo: {user}")
