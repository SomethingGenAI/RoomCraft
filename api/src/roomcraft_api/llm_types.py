"""Provider-neutral request and message types for text generation.

Callers (agent loop, JSON tasks, intake) build these. Each provider client in ``llm_client``
translates them to its own SDK, so callers never import a provider SDK. Images are not
supported yet: no product path sends one.
"""

from __future__ import annotations

from dataclasses import dataclass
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
    args: Any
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
    provider_raw: Any = None


@dataclass(frozen=True)
class GenerationConfig:
    """What a call needs besides the messages.

    ``force_tools`` makes the model answer with a call to one of these tools where the model
    supports it; otherwise the tools are offered and the caller handles a missing call.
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
