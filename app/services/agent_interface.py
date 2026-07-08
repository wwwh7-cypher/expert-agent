"""
Agent Backend Protocol

This module defines the interface that any AI backend must implement.
To swap in a real LLM (Anthropic, OpenAI, Ollama, etc.), create a class
that implements AgentBackend and inject it into ChatService.

Example for Anthropic Claude:
────────────────────────────────────────────────────────────
class AnthropicBackend:
    def __init__(self, api_key: str, model: str = "claude-sonnet-4-20250514"):
        import anthropic
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model

    async def stream_response(self, messages, system_prompt="", tools=None):
        async with self.client.messages.stream(
            model=self.model,
            messages=messages,
            system=system_prompt,
            tools=tools,
        ) as stream:
            async for event in stream:
                if event.type == "content_block_delta":
                    yield SSEEvent(type="text", content=event.delta.text)
                elif event.type == "content_block_start":
                    if event.content_block.type == "tool_use":
                        yield SSEEvent(
                            type="tool_call_start",
                            call_id=event.content_block.id,
                            tool_name=event.content_block.name,
                            tool_input=event.content_block.input,
                        )
────────────────────────────────────────────────────────────

Example for OpenAI:
────────────────────────────────────────────────────────────
class OpenAIBackend:
    def __init__(self, api_key: str, model: str = "gpt-4o"):
        import openai
        self.client = openai.AsyncOpenAI(api_key=api_key)
        self.model = model

    async def stream_response(self, messages, system_prompt="", tools=None):
        stream = await self.client.chat.completions.create(
            model=self.model, messages=messages, stream=True, tools=tools
        )
        async for chunk in stream:
            delta = chunk.choices[0].delta
            if delta.content:
                yield SSEEvent(type="text", content=delta.content)
────────────────────────────────────────────────────────────
"""

from dataclasses import dataclass, field
from typing import AsyncIterator, Protocol, runtime_checkable


@dataclass
class SSEEvent:
    """Standardized SSE event emitted during response streaming."""

    type: str  # "text" | "tool_call_start" | "tool_call_end" | "done" | "error"
    content: str = ""
    tool_name: str = ""
    tool_input: dict | None = None
    call_id: str = ""
    tool_output: str = ""


@runtime_checkable
class AgentBackend(Protocol):
    """Protocol that any LLM backend must satisfy.

    Implement this protocol to plug in a real AI model.
    """

    async def stream_response(
        self,
        messages: list[dict],
        system_prompt: str = "",
        tools: list[dict] | None = None,
    ) -> AsyncIterator[SSEEvent]:
        """Stream the assistant's response as SSEEvent objects.

        Args:
            messages: Chat history as [{"role": "...", "content": "..."}, ...]
            system_prompt: Optional system-level instruction
            tools: Optional tool definitions for function calling

        Yields:
            SSEEvent objects representing streaming text, tool calls, etc.
        """
        ...
