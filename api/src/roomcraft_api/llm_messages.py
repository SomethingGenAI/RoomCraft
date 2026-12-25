"""Messages, tool calls and generation options shared by the agent and providers."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

ToolCallIssue = Literal["partial", "mismatch"]


@dataclass(frozen=True)
class ToolSpec:
    """One tool the model may propose. ``parameters`` is a JSON schema without ``$ref``."""

    name: str
    description: str
    parameters: dict[str, Any]


@dataclass(frozen=True)
class ToolCall:
    """A tool call the model proposed. Code decides whether it runs.

    ``args`` is whatever the model sent; the dispatcher validates it.
    """

    name: str
    args: object
    id: str | None = None


@dataclass(frozen=True)
class ToolResult:
    """The JSON result code returns to the model for one ``ToolCall``."""

    name: str
    response: dict[str, Any]
    id: str | None = None


@dataclass(frozen=True)
class Message:
    """One conversation turn.

    ``provider_raw`` holds the provider's own copy of an assistant turn. The client that
    produced it sends it back unchanged, so provider state such as Gemini thought
    signatures survives the round trip.
    """

    role: Literal["user", "assistant"]
    text: str | None = None
    tool_calls: tuple[ToolCall, ...] = ()
    tool_results: tuple[ToolResult, ...] = ()
    # Reject partial calls and mismatched batches when the response was cut short.
    tool_call_issue: ToolCallIssue | None = None
    provider_raw: object | None = field(default=None, repr=False, compare=False)


@dataclass(frozen=True)
class GenerationConfig:
    """What a call needs besides the messages.

    ``force_tools`` lists the tools the model must choose from when proposing a call.
    ``json_schema`` asks for JSON matching the schema (no tools at the same time).
    ``timeout_s`` can only shorten ``LLM_TIMEOUT_S``.
    """

    system: str | None = None
    tools: tuple[ToolSpec, ...] = ()
    force_tools: tuple[str, ...] = ()
    json_schema: dict[str, Any] | None = None
    temperature: float | None = None
    max_output_tokens: int | None = None
    timeout_s: float | None = None


Contents = str | list[Message]


@dataclass(frozen=True)
class Usage:
    """Token counts as reported by the provider. Thinking tokens are billed as output."""

    prompt_tokens: int = 0
    cached_tokens: int = 0
    output_tokens: int = 0
    thinking_tokens: int = 0
    tool_use_prompt_tokens: int = 0
    # Cache reads and writes are subsets of prompt_tokens.
    cache_write_tokens: int = 0
