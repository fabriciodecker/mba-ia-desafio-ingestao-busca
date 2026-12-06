from typing import Any

import tiktoken
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.messages import AIMessage
from langchain_core.messages.ai import UsageMetadata
from langchain_core.outputs import ChatGeneration, LLMResult


class TokenUsageCallbackHandler(BaseCallbackHandler):
    def __init__(self) -> None:
        self.usage: UsageMetadata | None = None

    def on_llm_end(self, response: LLMResult, **_: Any) -> None:
        try:
            generation = response.generations[0][0]
        except IndexError:
            return

        if isinstance(generation, ChatGeneration) and isinstance(
            generation.message, AIMessage
        ):
            self.usage = generation.message.usage_metadata


def estimate_tokens(text: str, model: str | None = None) -> int:
    try:
        encoding = tiktoken.encoding_for_model(model) if model else None
    except KeyError:
        encoding = None

    if encoding is None:
        encoding = tiktoken.get_encoding("cl100k_base")

    return len(encoding.encode(text, disallowed_special=()))
