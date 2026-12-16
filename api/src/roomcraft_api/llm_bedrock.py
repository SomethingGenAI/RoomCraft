"""Amazon Bedrock text client on the Converse API (boto3).

Only translation lives here; retries, fallback, deadlines and spend accounting come from
``LLMClient``. Requests go to ``AWS_REGION`` (default eu-central-1) with ``eu.*`` inference
profiles from ``llm_tiers.json``.

Credentials: ``AWS_BEARER_TOKEN_BEDROCK`` (a Bedrock API key) is sent as a bearer token when
set; otherwise boto3's default AWS credential chain signs the request. botocore retries are
off, so every attempt is counted and reserved by the shared loop.

A forced tool choice (``toolChoice: any``) is sent only to models whose tier entry says they
accept it; Sonnet 5.5 and Opus 5.5 reject it, so they get ``auto`` and the agent loop's
"no tool call" handling covers a reply without one. ``LLM_THINKING_LEVEL`` maps to Converse
``outputConfig.effort`` ("minimal" becomes "low").
"""

from __future__ import annotations

import json
import math
from typing import Any

import boto3
import botocore
from botocore.config import Config
from botocore.exceptions import (
    ClientError,
    ConnectionClosedError,
    ConnectTimeoutError,
    EndpointConnectionError,
    ReadTimeoutError,
)

from .config import Settings
from .llm_client import LLMClient, LLMConfigError, Parsed, Prepared, Usage, json_size
from .llm_tiers import model_info
from .llm_types import GenerationConfig, Message, ToolCall

# Error codes that mean "busy right now": retry, then fall back.
_BUSY_CODES = frozenset(
    {
        "ThrottlingException",
        "ServiceUnavailableException",
        "InternalServerException",
        "ModelNotReadyException",
        "ServiceQuotaExceededException",
    }
)
# Error codes that already used up the time: go straight to the fallback.
_SLOW_CODES = frozenset({"ModelTimeoutException"})
_SLOW_ERRORS = (ReadTimeoutError, ConnectTimeoutError, TimeoutError)
_TRANSPORT_ERRORS = (
    *_SLOW_ERRORS,
    EndpointConnectionError,
    ConnectionClosedError,
    ConnectionError,
)

_STOP_REASONS = {
    "end_turn": "STOP",
    "tool_use": "STOP",
    "stop_sequence": "STOP",
    "max_tokens": "MAX_TOKENS",
    "model_context_window_exceeded": "MAX_TOKENS",
    "guardrail_intervened": "SAFETY",
    "content_filtered": "SAFETY",
}
_EFFORT = {"minimal": "low", "low": "low", "medium": "medium", "high": "high"}


def _error_code(exc: Exception) -> str | None:
    if isinstance(exc, ClientError):
        return str(exc.response.get("Error", {}).get("Code") or "") or None
    return None


def bedrock_messages(contents: object) -> list[dict[str, Any]]:
    """Neutral contents as Converse messages. A plain string is one user turn."""
    if isinstance(contents, str):
        return [{"role": "user", "content": [{"text": contents}]}]
    if not isinstance(contents, list) or not all(isinstance(m, Message) for m in contents):
        raise TypeError("BedrockClient takes a string or a list of llm_types.Message")
    out: list[dict[str, Any]] = []
    for message in contents:
        if message.role == "assistant" and isinstance(message.provider_raw, dict):
            out.append(message.provider_raw)  # the model's own turn, unchanged
            continue
        blocks: list[dict[str, Any]] = []
        if message.text:
            blocks.append({"text": message.text})
        for call in message.tool_calls:
            blocks.append(
                {"toolUse": {"toolUseId": call.id or "", "name": call.name, "input": call.args}}
            )
        for result in message.tool_results:
            blocks.append(
                {
                    "toolResult": {
                        "toolUseId": result.id or "",
                        "content": [{"json": result.response}],
                    }
                }
            )
        out.append({"role": message.role, "content": blocks})
    return out


# Length and range keywords Claude's structured output rejects (minItems 0 and 1 are allowed).
_UNSUPPORTED_SCHEMA_KEYS = frozenset(
    {
        "maxItems",
        "minLength",
        "maxLength",
        "minimum",
        "maximum",
        "exclusiveMinimum",
        "exclusiveMaximum",
        "multipleOf",
    }
)


def closed_schema(schema: object) -> object:
    """Copy of ``schema`` in the form Claude's structured output on Bedrock accepts.

    Every object gets ``additionalProperties: false``; length and range limits are dropped.
    The caller still validates the answer with its Pydantic model, which enforces those
    limits, so this only changes the request format, not what is accepted.
    """
    if isinstance(schema, list):
        return [closed_schema(item) for item in schema]
    if not isinstance(schema, dict):
        return schema
    closed = {
        key: closed_schema(value)
        for key, value in schema.items()
        if key not in _UNSUPPORTED_SCHEMA_KEYS
        and not (key == "minItems" and isinstance(value, int) and value > 1)
    }
    if closed.get("type") == "object" or "properties" in closed:
        closed["additionalProperties"] = False
    return closed


def converse_request(
    contents: object, config: GenerationConfig | None, settings: Settings
) -> dict[str, Any]:
    """Converse parameters without ``modelId`` (added per attempt). Callers cannot raise
    ``LLM_MAX_OUTPUT_TOKENS``."""
    config = config or GenerationConfig()
    if not isinstance(config, GenerationConfig):
        raise TypeError("BedrockClient takes an llm_types.GenerationConfig")
    inference: dict[str, Any] = {
        "maxTokens": min(
            config.max_output_tokens or settings.llm_max_output_tokens,
            settings.llm_max_output_tokens,
        )
    }
    if config.temperature is not None:
        inference["temperature"] = config.temperature
    request: dict[str, Any] = {
        "messages": bedrock_messages(contents),
        "inferenceConfig": inference,
    }
    if config.system:
        request["system"] = [{"text": config.system}]
    if config.tools:
        request["toolConfig"] = {
            "tools": [
                {
                    "toolSpec": {
                        "name": tool.name,
                        "description": tool.description,
                        "inputSchema": {"json": tool.parameters},
                    }
                }
                for tool in config.tools
            ]
        }
    output: dict[str, Any] = {}
    if config.json_schema is not None:
        output["textFormat"] = {
            "type": "json_schema",
            "structure": {
                "jsonSchema": {
                    "schema": json.dumps(closed_schema(config.json_schema)),
                    "name": "answer",
                }
            },
        }
    if settings.llm_thinking_level is not None:
        output["effort"] = _EFFORT[settings.llm_thinking_level]
    if output:
        request["outputConfig"] = output
    return request


def bedrock_sdk_client(settings: Settings, service: str, read_timeout_s: int) -> Any:  # noqa: ANN401
    """A boto3 client for ``service`` ("bedrock-runtime" or "bedrock") without retries.

    With AWS_BEARER_TOKEN_BEDROCK the request is sent unsigned with the key as a bearer
    token; otherwise boto3's default credential chain signs it.
    """
    token = settings.aws_bearer_token_bedrock
    options: dict[str, Any] = {
        "retries": {"max_attempts": 1, "mode": "standard"},
        "read_timeout": read_timeout_s,
        "connect_timeout": min(10, read_timeout_s),
    }
    if token is not None:
        options["signature_version"] = botocore.UNSIGNED
    client = boto3.client(service, region_name=settings.aws_region, config=Config(**options))
    if token is not None:
        secret = token.get_secret_value()

        def add_bearer(request: Any, **_: Any) -> None:  # noqa: ANN401
            request.headers["Authorization"] = f"Bearer {secret}"

        client.meta.events.register(f"before-send.{service}.*", add_bearer)
    return client


def bedrock_credentials_available(settings: Settings) -> bool:
    """A Bedrock API key in settings, or any credential boto3's default chain finds."""
    if settings.aws_bearer_token_bedrock is not None:
        return True
    return boto3.Session().get_credentials() is not None


class BedrockClient(LLMClient):
    """Calls Bedrock's Converse API. Build once and reuse."""

    provider = "bedrock"

    def __init__(self, settings: Settings | None = None, **kwargs: Any) -> None:  # noqa: ANN401
        super().__init__(settings, **kwargs)
        # One boto3 client per whole-second read timeout: a deadline can shorten an attempt,
        # and botocore sets timeouts per client, not per call.
        self._clients: dict[int, Any] = {}
        self._ready = False

    def _sdk(self, timeout_s: float | None) -> Any:  # noqa: ANN401
        seconds = max(
            1, math.ceil(timeout_s if timeout_s is not None else self.settings.llm_timeout_s)
        )
        with self._client_lock:
            client = self._clients.get(seconds)
            if client is None:
                client = self._build(seconds)
                self._clients[seconds] = client
            return client

    def _build(self, read_timeout_s: int) -> Any:  # noqa: ANN401
        return bedrock_sdk_client(self.settings, "bedrock-runtime", read_timeout_s)

    def _ensure_ready(self) -> None:
        if self._ready:
            return
        if not bedrock_credentials_available(self.settings):
            raise LLMConfigError(
                "No Bedrock credentials: set AWS_BEARER_TOKEN_BEDROCK or an AWS profile "
                "(see .env.example)."
            )
        self._ready = True

    def close(self) -> None:
        with self._client_lock:
            clients = list(self._clients.values())
            self._clients.clear()
        for client in clients:
            client.close()

    def _prepare(self, contents: object, config: object) -> Prepared:
        if config is not None and not isinstance(config, GenerationConfig):
            raise TypeError("BedrockClient takes an llm_types.GenerationConfig")
        request = converse_request(contents, config, self.settings)
        forced = tuple(config.force_tools) if config is not None else ()
        return Prepared(
            payload=(request, forced),
            size_bytes=json_size(request),
            timeout_s=config.timeout_s if config is not None else None,
        )

    def _send(self, prepared: Prepared, model: str, timeout_s: float | None) -> object:
        request, forced = prepared.payload
        params = {"modelId": model, **request}
        if forced and "toolConfig" in params:
            info = model_info(model)
            choice: dict[str, Any] = {"auto": {}}
            if info is not None and info.forced_tool_choice:
                choice = {"any": {}}
            params["toolConfig"] = {**params["toolConfig"], "toolChoice": choice}
        info = model_info(model)
        inference = params.get("inferenceConfig")
        if (
            info is not None
            and not info.accepts_temperature
            and inference
            and "temperature" in inference
        ):
            params["inferenceConfig"] = {k: v for k, v in inference.items() if k != "temperature"}
        return self._sdk(timeout_s).converse(**params)

    def _parse(self, response: object) -> Parsed:
        data = response if isinstance(response, dict) else {}
        message = (data.get("output") or {}).get("message")
        blocks = (message or {}).get("content") or []
        texts = [b["text"] for b in blocks if isinstance(b.get("text"), str)]
        text = "".join(texts) if texts else None
        calls = tuple(
            ToolCall(
                name=str(b["toolUse"].get("name") or ""),
                args=b["toolUse"].get("input"),
                id=b["toolUse"].get("toolUseId"),
            )
            for b in blocks
            if isinstance(b.get("toolUse"), dict)
        )
        reason = data.get("stopReason")
        usage = data.get("usage") or {}
        assistant = None
        if message is not None:
            assistant = Message(role="assistant", text=text, tool_calls=calls, provider_raw=message)
        return Parsed(
            text=text,
            finish_reason=_STOP_REASONS.get(reason, reason) if reason else None,
            usage=Usage(
                prompt_tokens=int(usage.get("inputTokens") or 0),
                cached_tokens=int(usage.get("cacheReadInputTokens") or 0),
                output_tokens=int(usage.get("outputTokens") or 0),
            ),
            tool_calls=calls,
            assistant_message=assistant,
        )

    def _is_retryable(self, exc: Exception) -> bool:
        code = _error_code(exc)
        if code is not None:
            return code in _BUSY_CODES or code in _SLOW_CODES
        return isinstance(exc, _TRANSPORT_ERRORS)

    def _is_slow(self, exc: Exception) -> bool:
        code = _error_code(exc)
        if code is not None:
            return code in _SLOW_CODES
        return isinstance(exc, _SLOW_ERRORS)

    def _describe(self, exc: Exception) -> str:
        code = _error_code(exc)
        if code is not None:
            status = exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode")  # type: ignore[attr-defined]
            return f"HTTP {status} {code}" if status else code
        return type(exc).__name__
