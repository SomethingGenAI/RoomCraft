"""Gemini adapter. Only this layer translates generation requests to google-genai."""

from __future__ import annotations

import importlib
import json
import time
from collections.abc import Callable
from threading import Lock
from typing import Any, Literal

from google import genai
from google.genai import errors, types
from pydantic_core import to_jsonable_python

from .config import Settings
from .llm_client import LLMClient, LLMConfigError, PreparedRequest
from .llm_messages import (
    Contents,
    GenerationConfig,
    Message,
    ToolCall,
    ToolCallIssue,
    ToolSpec,
    Usage,
)
from .llm_tiers import Task

# HTTP codes that mean "service unavailable right now", so retrying or falling back can help.
# Slow codes cost a full timeout each, so they go straight to the fallback model.
SLOW_HTTP_CODES = frozenset({408, 504})
BUSY_HTTP_CODES = frozenset({429, 500, 502, 503})


def _exception_classes(name: str) -> tuple[type[BaseException], ...]:
    """``name`` from httpx2 and httpx, whichever is installed.

    google-genai sends requests with httpx2, a fork whose exceptions are not httpx subclasses;
    httpx is only a dev dependency here. Both are checked, as the SDK itself does, and neither
    is imported unconditionally, so a deployment without dev packages still starts.
    """
    classes: list[type[BaseException]] = []
    for module_name in ("httpx2", "httpx"):
        try:
            module = importlib.import_module(module_name)
        except ImportError:
            continue
        cls = getattr(module, name, None)
        if isinstance(cls, type) and issubclass(cls, BaseException):
            classes.append(cls)
    return tuple(classes)


_TRANSPORT_ERRORS = (*_exception_classes("TransportError"), TimeoutError, ConnectionError)
_TIMEOUT_ERRORS = (*_exception_classes("TimeoutException"), TimeoutError)


def usage(response: object) -> Usage:
    meta = getattr(response, "usage_metadata", None)
    if meta is None:
        return Usage()

    def count(name: str) -> int:
        return int(getattr(meta, name, None) or 0)

    return Usage(
        prompt_tokens=count("prompt_token_count"),
        cached_tokens=count("cached_content_token_count"),
        output_tokens=count("candidates_token_count"),
        thinking_tokens=count("thoughts_token_count"),
        tool_use_prompt_tokens=count("tool_use_prompt_token_count"),
    )


def finish_reason(response: object) -> str | None:
    candidates = getattr(response, "candidates", None) or []
    reason = getattr(candidates[0], "finish_reason", None) if candidates else None
    if reason is None:
        return None
    return str(getattr(reason, "value", reason))


def assistant_message(response: object) -> Message | None:
    """Preserve the signed Gemini turn and exclude thoughts from the visible text."""
    candidates = getattr(response, "candidates", None) or []
    content = getattr(candidates[0], "content", None) if candidates else None
    if content is None:
        return None
    parts = getattr(content, "parts", None) or []
    texts = [p.text for p in parts if getattr(p, "text", None) and not getattr(p, "thought", None)]
    calls = list(getattr(response, "function_calls", None) or [])
    content_calls = [
        part.function_call for part in parts if getattr(part, "function_call", None) is not None
    ]
    issue: ToolCallIssue | None = None
    if any(
        getattr(call, "will_continue", None) not in (None, False)
        or getattr(call, "partial_args", None)
        for call in [*calls, *content_calls]
    ):
        issue = "partial"
    elif calls != content_calls:
        issue = "mismatch"
    neutral = tuple(
        ToolCall(name=call.name or "", args=call.args, id=call.id or None) for call in calls
    )
    return Message(
        role="assistant",
        text="".join(texts) if texts else None,
        tool_calls=neutral,
        tool_call_issue=issue,
        provider_raw=content,
    )


_NO_AFC = types.AutomaticFunctionCallingConfig(disable=True, maximum_remote_calls=None)


def without_automatic_function_calling(
    config: types.GenerateContentConfig | dict[str, Any] | None,
) -> types.GenerateContentConfig:
    """Copy of ``config`` with automatic function calling forced off, whatever the caller set."""
    if isinstance(config, types.GenerateContentConfig):
        base = config
    else:
        base = types.GenerateContentConfig.model_validate(config or {})
    return base.model_copy(update={"automatic_function_calling": _NO_AFC})


def with_timeout(
    config: types.GenerateContentConfig, timeout_s: float
) -> types.GenerateContentConfig:
    """``config`` with this request's HTTP timeout; the SDK applies it over the client default."""
    options = (config.http_options or types.HttpOptions()).model_copy(
        update={"timeout": int(timeout_s * 1000)}
    )
    return config.model_copy(update={"http_options": options})


def gemini_tools(tools: tuple[ToolSpec, ...]) -> list[types.Tool]:
    return [
        types.Tool(
            function_declarations=[
                types.FunctionDeclaration(
                    name=tool.name,
                    description=tool.description,
                    parameters_json_schema=tool.parameters,
                )
                for tool in tools
            ]
        )
    ]


def gemini_config(config: GenerationConfig) -> types.GenerateContentConfig:
    """The Gemini SDK config for a neutral ``GenerationConfig``."""
    fields: dict[str, Any] = {
        "system_instruction": config.system,
        "temperature": config.temperature,
        "max_output_tokens": config.max_output_tokens,
    }
    if config.tools:
        fields["tools"] = gemini_tools(config.tools)
        if config.force_tools:
            fields["tool_config"] = types.ToolConfig(
                function_calling_config=types.FunctionCallingConfig(
                    mode=types.FunctionCallingConfigMode.ANY,
                    allowed_function_names=list(config.force_tools),
                )
            )
    if config.json_schema is not None:
        fields["response_mime_type"] = "application/json"
        fields["response_json_schema"] = config.json_schema
    if config.timeout_s is not None:
        fields["http_options"] = types.HttpOptions(timeout=max(1, int(config.timeout_s * 1000)))
    return types.GenerateContentConfig(**{k: v for k, v in fields.items() if v is not None})


def gemini_contents(
    contents: Contents | types.ContentListUnionDict,
) -> types.ContentListUnionDict:
    """Neutral messages as Gemini ``Content``; strings and SDK objects pass unchanged."""
    if not isinstance(contents, list) or not all(isinstance(m, Message) for m in contents):
        return contents
    out: list[types.Content] = []
    for message in contents:
        if message.role == "assistant" and isinstance(message.provider_raw, types.Content):
            out.append(message.provider_raw)  # unchanged: keeps thought signatures
            continue
        parts: list[types.Part] = []
        if message.text is not None:
            parts.append(types.Part.from_text(text=message.text))
        for call in message.tool_calls:
            parts.append(
                types.Part(
                    function_call=types.FunctionCall(id=call.id, name=call.name, args=call.args)
                )
            )
        for result in message.tool_results:
            part = types.Part.from_function_response(name=result.name, response=result.response)
            if result.id and part.function_response is not None:
                part.function_response.id = result.id
            parts.append(part)
        role = "model" if message.role == "assistant" else "user"
        out.append(types.Content(role=role, parts=parts))
    return out


def request_config(
    config: GenerationConfig | types.GenerateContentConfig | dict[str, Any] | None,
    settings: Settings,
) -> types.GenerateContentConfig:
    if isinstance(config, GenerationConfig):
        config = gemini_config(config)
    safe_config = without_automatic_function_calling(config)
    if settings.llm_thinking_level is not None:
        safe_config = safe_config.model_copy(
            update={
                "thinking_config": types.ThinkingConfig(
                    thinking_level=types.ThinkingLevel(settings.llm_thinking_level.upper())
                )
            }
        )
    # Preserve caller tools/thought signatures, but callers cannot expand output/spend.
    safe_config = safe_config.model_copy(
        update={
            "max_output_tokens": min(
                safe_config.max_output_tokens or settings.llm_max_output_tokens,
                settings.llm_max_output_tokens,
            ),
            "candidate_count": 1,
            "http_options": (safe_config.http_options or types.HttpOptions()).model_copy(
                update={"retry_options": types.HttpRetryOptions(attempts=1)}
            ),
        }
    )
    return safe_config


def request_size(
    contents: types.ContentListUnionDict, safe_config: types.GenerateContentConfig
) -> int:
    # The SDK converts Python tool declarations to schemas before sending. Count that
    # schema too, without executing the callable or enabling automatic function calls.
    size_config = safe_config.model_copy(
        update={
            "tools": [
                types.Tool(
                    function_declarations=[
                        types.FunctionDeclaration.from_callable_with_api_option(
                            api_option="GEMINI_API", callable=tool
                        )
                    ]
                )
                if callable(tool)
                else tool
                for tool in safe_config.tools or []
            ]
        }
    )
    request = {"contents": contents, "config": size_config}
    return len(
        json.dumps(
            to_jsonable_python(request, exclude_none=True, bytes_mode="base64"),
            ensure_ascii=False,
        ).encode("utf-8")
    )


type GeminiRequest = tuple[types.ContentListUnionDict, types.GenerateContentConfig]


class GeminiClient(LLMClient[GeminiRequest]):
    """Calls Gemini through ``google-genai``. Also accepts Gemini SDK contents and configs."""

    def __init__(
        self,
        settings: Settings | None = None,
        *,
        task: Task = "planning",
        client: genai.Client | None = None,
        retry_delay_s: float = 1.0,
        cooldown_s: float | None = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        super().__init__(
            settings,
            task=task,
            retry_delay_s=retry_delay_s,
            cooldown_s=cooldown_s,
            sleep=sleep,
            clock=clock,
        )
        self._client_lock = Lock()
        self._client = client

    @staticmethod
    def configuration_error(settings: Settings) -> str | None:
        key = settings.gemini_api_key
        return None if key and key.get_secret_value() else "GEMINI_API_KEY is not set"

    def _api_key(self) -> str:
        if error := self.configuration_error(self.settings):
            raise LLMConfigError(f"{error} (see .env.example).")
        key = self.settings.gemini_api_key
        assert key is not None
        return key.get_secret_value()

    @property
    def client(self) -> genai.Client:
        # Sync planning requests may reach an unused shared client concurrently.
        with self._client_lock:
            if self._client is None:
                # SDK retries stay off; the generation loop owns retries and accounting.
                self._client = genai.Client(
                    api_key=self._api_key(),
                    http_options=types.HttpOptions(
                        timeout=int(self.settings.llm_timeout_s * 1000),
                        retry_options=types.HttpRetryOptions(attempts=1),
                    ),
                )
            return self._client

    def available_models(self) -> set[str]:
        # Keep the SDK defaults used by check_llm for this read-only listing.
        discovery = genai.Client(api_key=self._api_key())
        try:
            return {model.name.removeprefix("models/") for model in discovery.models.list()}
        finally:
            discovery.close()

    def close(self) -> None:
        with self._client_lock:
            client = self._client
            self._client = None
            if client is not None:
                client.close()

    def _ensure_ready(self) -> None:
        self.client  # noqa: B018 - builds the SDK client or raises LLMConfigError

    def _prepare(
        self,
        contents: Contents | types.ContentListUnionDict,
        config: GenerationConfig | types.GenerateContentConfig | dict[str, Any] | None,
    ) -> PreparedRequest[GeminiRequest]:
        contents = gemini_contents(contents)
        safe_config = request_config(config, self.settings)
        size = request_size(contents, safe_config)
        timeout_s = None
        if safe_config.http_options.timeout is not None:
            timeout_s = safe_config.http_options.timeout / 1000
        return PreparedRequest(
            payload=(contents, safe_config), size_bytes=size, timeout_s=timeout_s
        )

    def _send(
        self, prepared: PreparedRequest[GeminiRequest], model: str, timeout_s: float
    ) -> object:
        contents, config = prepared.payload
        config = with_timeout(config, timeout_s)
        return self.client.models.generate_content(model=model, contents=contents, config=config)

    def _parse(self, response: object) -> tuple[Message | None, str | None, Usage]:
        return (
            assistant_message(response),
            finish_reason(response),
            usage(response),
        )

    def _classify_error(self, exc: Exception) -> tuple[Literal["slow", "busy", "rejected"], str]:
        if isinstance(exc, errors.APIError):
            label = f"HTTP {exc.code} {exc.status or ''}".strip()
            if exc.code in SLOW_HTTP_CODES:
                return "slow", label
            if exc.code in BUSY_HTTP_CODES:
                return "busy", label
            return "rejected", label
        label = type(exc).__name__
        if isinstance(exc, _TIMEOUT_ERRORS):
            return "slow", label
        if isinstance(exc, _TRANSPORT_ERRORS):
            return "busy", label
        return "rejected", label
