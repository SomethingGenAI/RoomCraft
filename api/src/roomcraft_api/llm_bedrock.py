"""Bedrock Converse translation. The shared LLMClient owns retries and spend."""

from __future__ import annotations

import json
from decimal import Decimal
from threading import Lock
from typing import Any, Literal

import boto3
import botocore
from botocore.config import Config
from botocore.exceptions import (
    ClientError,
    ConnectTimeoutError,
    HTTPClientError,
    ReadTimeoutError,
)
from botocore.exceptions import (
    ConnectionError as BotocoreConnectionError,
)
from pydantic import BaseModel, Field, NonNegativeInt, ValidationError
from pydantic_core import to_jsonable_python

from .config import Settings
from .llm_client import LLMClient, LLMConfigError, PreparedRequest, attempt_cost_eur
from .llm_messages import Contents, GenerationConfig, Message, ToolCall, Usage
from .llm_tiers import load_tiers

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
_TRANSPORT_ERRORS = (BotocoreConnectionError, HTTPClientError, ConnectionError)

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


class _TokenCounts(BaseModel, strict=True):
    inputTokens: NonNegativeInt
    outputTokens: NonNegativeInt
    cacheReadInputTokens: NonNegativeInt = 0
    cacheWriteInputTokens: NonNegativeInt = 0


class _ToolUse(BaseModel, strict=True):
    name: str = Field(min_length=1)
    toolUseId: str = Field(min_length=1)
    input: dict[str, Any]


def _usage(value: object) -> Usage:
    try:
        counts = _TokenCounts.model_validate(value)
    except ValidationError:
        return Usage()  # Incomplete billing information keeps the full reservation.
    # Converse reports uncached input separately from both cache counters.
    cached = counts.cacheReadInputTokens + counts.cacheWriteInputTokens
    return Usage(
        prompt_tokens=counts.inputTokens + cached,
        cache_write_tokens=counts.cacheWriteInputTokens,
        cached_tokens=counts.cacheReadInputTokens,
        output_tokens=counts.outputTokens,
    )


def bedrock_messages(contents: Contents) -> list[dict[str, Any]]:
    """Neutral contents as Converse messages. A plain string is one user turn."""
    if isinstance(contents, str):
        return [{"role": "user", "content": [{"text": contents}]}]
    if not isinstance(contents, list) or not all(isinstance(m, Message) for m in contents):
        raise TypeError("BedrockClient takes a string or a list of llm_messages.Message")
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
    closed = {}
    for key, value in schema.items():
        if key in _UNSUPPORTED_SCHEMA_KEYS:
            continue
        if key == "minItems" and isinstance(value, int) and value > 1:
            continue
        # These dictionaries contain user-defined names, not schema keywords.
        if key in {"properties", "$defs"} and isinstance(value, dict):
            closed[key] = {name: closed_schema(child) for name, child in value.items()}
        else:
            closed[key] = closed_schema(value)
    if closed.get("type") == "object" or "properties" in closed:
        closed["additionalProperties"] = False
    return closed


def converse_request(
    contents: Contents, config: GenerationConfig | None, settings: Settings
) -> dict[str, Any]:
    """Converse parameters without ``modelId`` (added per attempt). Callers cannot raise
    ``LLM_MAX_OUTPUT_TOKENS``."""
    config = config or GenerationConfig()
    if not isinstance(config, GenerationConfig):
        raise TypeError("BedrockClient takes an llm_messages.GenerationConfig")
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
    if config.force_tools and not set(config.force_tools).issubset(t.name for t in config.tools):
        raise LLMConfigError("Forced tools must have declarations")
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
                if not config.force_tools or tool.name in config.force_tools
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


def bedrock_sdk_client(settings: Settings, service: str, read_timeout_s: float) -> Any:  # noqa: ANN401
    """Use only the configured key. Do not discover ambient developer credentials."""
    token = settings.aws_bearer_token_bedrock
    if not token:
        raise LLMConfigError("AWS_BEARER_TOKEN_BEDROCK is not set")
    config = Config(
        signature_version=botocore.UNSIGNED,
        retries={"total_max_attempts": 1, "mode": "standard"},
        read_timeout=read_timeout_s,
        connect_timeout=min(10, read_timeout_s),
        ignore_configured_endpoint_urls=True,
    )
    client = boto3.Session().client(service, region_name=settings.bedrock_region, config=config)

    def add_bearer(request: Any, **_: Any) -> None:  # noqa: ANN401
        request.headers["Authorization"] = f"Bearer {token.get_secret_value()}"

    client.meta.events.register(f"before-send.{service}.*", add_bearer)
    return client


type BedrockRequest = dict[str, Any]


class BedrockClient(LLMClient[BedrockRequest]):
    """Reuse transports across requests, with one per whole-second timeout."""

    def __init__(self, settings: Settings, **kwargs: Any) -> None:  # noqa: ANN401
        super().__init__(settings, **kwargs)
        self._client_lock = Lock()
        self._clients: dict[int, Any] = {}

    @staticmethod
    def configuration_error(settings: Settings) -> str | None:
        return None if settings.aws_bearer_token_bedrock else "AWS_BEARER_TOKEN_BEDROCK is not set"

    def _ensure_ready(self) -> None:
        if error := self.configuration_error(self.settings):
            raise LLMConfigError(error)

    def _attempt_bound(self, model: str) -> Decimal:
        # A tier or fallback can be pricier than the model the operator budgeted for.
        # Use the documented input byte ceiling as a conservative token estimate.
        configured = super()._attempt_bound(model)
        info = load_tiers().models[model]
        limit = self.settings.llm_max_input_bytes
        # Automatic caching can charge more for writes than ordinary input.
        limits = Usage(
            prompt_tokens=limit,
            cache_write_tokens=limit if info.usd_per_mtok_cache_write else 0,
            output_tokens=self.settings.llm_max_output_tokens,
        )
        estimate = attempt_cost_eur(limits, self.settings, model)
        if estimate is None:
            raise LLMConfigError("Bedrock needs model prices and API_USD_TO_EUR")
        return max(configured, estimate)

    def available_models(self) -> set[str]:
        sdk = bedrock_sdk_client(self.settings, "bedrock", int(self.settings.llm_timeout_s))
        try:
            pages = sdk.get_paginator("list_inference_profiles").paginate(
                typeEquals="SYSTEM_DEFINED"
            )
            return {
                p["inferenceProfileId"] for page in pages for p in page["inferenceProfileSummaries"]
            }
        finally:
            sdk.close()

    def _sdk(self, timeout_s: float) -> Any:  # noqa: ANN401
        seconds = int(timeout_s)
        with self._client_lock:
            if seconds not in self._clients:
                self._clients[seconds] = bedrock_sdk_client(
                    self.settings, "bedrock-runtime", seconds
                )
            return self._clients[seconds]

    def close(self) -> None:
        with self._client_lock:
            clients = list(self._clients.values())
            self._clients.clear()
        for client in clients:
            client.close()

    def _prepare(
        self, contents: Contents, config: GenerationConfig | None
    ) -> PreparedRequest[BedrockRequest]:
        request = converse_request(contents, config, self.settings)
        if config and config.force_tools and "toolConfig" in request:
            # Include tool choice in the serialized input bound, even if a model accepts "any".
            request["toolConfig"]["toolChoice"] = {"auto": {}}
        # Bedrock can return opaque bytes alongside a tool call. Count the encoded
        # bytes for the input limit and replay the original turn through the SDK.
        sized = to_jsonable_python(request, bytes_mode="base64")
        return PreparedRequest(
            payload=request,
            size_bytes=len(json.dumps(sized).encode()),
            timeout_s=config.timeout_s if config is not None else None,
        )

    def _send(
        self, prepared: PreparedRequest[BedrockRequest], model: str, timeout_s: float
    ) -> object:
        info = load_tiers().models[model]
        params = {"modelId": model, **prepared.payload}
        tools = params.get("toolConfig")
        if tools and "toolChoice" in tools and info.forced_tool_choice:
            params["toolConfig"] = {**tools, "toolChoice": {"any": {}}}
        inference = params.get("inferenceConfig")
        if not info.accepts_temperature and inference and "temperature" in inference:
            params["inferenceConfig"] = {k: v for k, v in inference.items() if k != "temperature"}
        return self._sdk(timeout_s).converse(**params)

    def _parse(self, response: object) -> tuple[Message | None, str | None, Usage]:
        data = response if isinstance(response, dict) else {}
        usage = _usage(data.get("usage"))
        reason = data.get("stopReason")
        # Only known Converse completion codes may become the neutral STOP signal.
        finish = _STOP_REASONS.get(reason) if isinstance(reason, str) else None
        if finish is None:
            return None, "INCOMPLETE", usage
        output = data.get("output")
        raw = output.get("message") if isinstance(output, dict) else None
        if not isinstance(raw, dict) or raw.get("role") != "assistant":
            return None, "INCOMPLETE", usage
        blocks = raw.get("content")
        if not isinstance(blocks, list) or not blocks:
            return None, "INCOMPLETE", usage
        calls = []
        for block in blocks:
            if not isinstance(block, dict) or not isinstance(block.get("text", ""), str):
                return None, "INCOMPLETE", usage
            if "toolUse" in block:
                try:
                    tool = _ToolUse.model_validate(block["toolUse"])
                except ValidationError:
                    return None, "INCOMPLETE", usage
                calls.append(ToolCall(tool.name, tool.input, tool.toolUseId))
        if len({c.id for c in calls}) != len(calls):
            return None, "INCOMPLETE", usage
        turn = Message(
            role="assistant",
            text="".join(b.get("text", "") for b in blocks) or None,
            tool_calls=tuple(calls),
            provider_raw=raw,
        )
        return turn, finish, usage

    def _classify_error(self, exc: Exception) -> tuple[Literal["slow", "busy", "rejected"], str]:
        label = type(exc).__name__
        if isinstance(exc, ClientError):
            code = exc.response.get("Error", {}).get("Code") or label
            status = exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode")
            label = f"HTTP {status} {code}" if status else code
            if code in (
                "AccessDeniedException",
                "ValidationException",
                "ResourceNotFoundException",
            ):
                return "rejected", label
            if code == "ModelErrorException":
                status = exc.response.get("originalStatusCode")
                if status is None:
                    # Bedrock's outer 424 alone doesn't tell us whether the failure is permanent.
                    return "busy", label
            # Gateways sometimes supply only a numeric status instead of a service code.
            if code in _SLOW_CODES or status in (408, 504):
                return "slow", label
            if code in _BUSY_CODES or status in (429, 500, 502, 503):
                return "busy", label
        if isinstance(exc, _SLOW_ERRORS):
            return "slow", label
        if isinstance(exc, _TRANSPORT_ERRORS):
            return "busy", label
        return "rejected", label
