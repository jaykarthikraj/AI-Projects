"""The provider port.

The loop calls complete(messages, tools) and receives a Reply.
It does not know whether the answer came from a mock, Groq, or Gemini.
"""

import sys
from pathlib import Path
from typing import Protocol

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from domain.types import Reply


class Provider(Protocol):
    def complete(self, messages: list, tools: list) -> Reply:
        ...
