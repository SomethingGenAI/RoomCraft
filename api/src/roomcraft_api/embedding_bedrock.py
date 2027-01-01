"""Image-only catalogue embeddings and text search on Amazon Bedrock."""

from __future__ import annotations

import base64
import json
from decimal import Decimal
from math import inf
from typing import Any

from botocore.exceptions import ClientError

from .api_cost import PlanCostLedger
from .catalogue_image import image_dimensions
from .config import Settings
from .embedding_client import (
    EmbeddingFailure,
    EmbeddingPrice,
    EmbeddingProducer,
    EmbeddingResult,
    InputKind,
)
from .embeddings import ImageEmbeddingCache
from .llm_bedrock import bedrock_sdk_client
from .prompts import PROMPT_DIR

_QUERY_LIMIT = 256
_COHERE_IMAGE_LIMIT = 16384


def _tokens(value: object) -> int | None:
    if isinstance(value, str) and value.isascii() and value.isdecimal() and len(value) <= 9:
        return int(value)
    return value if type(value) is int and value > 0 else None


class BedrockEmbeddingProducer(EmbeddingProducer[dict]):
    query_template = (
        (PROMPT_DIR / "embedding_query_bedrock_v1.txt").read_text(encoding="utf-8").strip()
    )

    def __init__(
        self,
        settings: Settings,
        cache: ImageEmbeddingCache,
        *,
        ledger: PlanCostLedger | None = None,
        deadline: float | None = None,
    ) -> None:
        if not settings.aws_bearer_token_bedrock:
            raise EmbeddingFailure("MISSING_CREDENTIAL")
        if settings.bedrock_region != "eu-central-1":
            raise EmbeddingFailure("MODEL_UNAVAILABLE")
        super().__init__(
            settings, cache, settings.bedrock_embedding_space(), ledger=ledger, deadline=deadline
        )
        self._remaining()
        self._titan = settings.embedding_profile == "bedrock-titan"
        self._clients: dict[float, Any] = {}

    def close(self) -> None:
        for client in self._clients.values():
            client.close()
        self._clients.clear()

    def _price(self, kind: InputKind) -> EmbeddingPrice:
        if self._titan:
            if kind == "image":
                return EmbeddingPrice(0, Decimal(0), self.settings.titan_usd_per_image)
            return EmbeddingPrice(_QUERY_LIMIT, self.settings.titan_text_usd_per_million_tokens)
        return EmbeddingPrice(
            _COHERE_IMAGE_LIMIT if kind == "image" else _QUERY_LIMIT,
            self.settings.cohere_usd_per_million_tokens,
        )

    def _image_request(self, data: bytes, mime_type: str) -> dict:
        try:
            width, height, _ = image_dimensions(data)
        except ValueError:
            raise EmbeddingFailure("IMAGE_FORMAT") from None
        if self._titan and max(width, height) > 2048:
            raise EmbeddingFailure("IMAGE_SIZE")
        encoded = base64.b64encode(data).decode("ascii")
        if self._titan:
            return {"inputImage": encoded}
        return {"images": [f"data:{mime_type};base64,{encoded}"]}

    def _send(self, kind: InputKind, contents: dict | str, remaining: float) -> EmbeddingResult:
        if self._titan:
            payload = {"inputText": contents} if isinstance(contents, str) else contents
            payload["embeddingConfig"] = {"outputEmbeddingLength": self.space.dimensions}
        else:
            payload = {"texts": [contents]} if isinstance(contents, str) else contents
            payload.update(
                input_type="search_query" if kind == "text" else "search_document",
                output_dimension=self.space.dimensions,
                embedding_types=["float"],
                truncate="NONE",
                max_tokens=self._price(kind).max_tokens,
            )
        timeout = self.settings.embedding_timeout_s if remaining == inf else remaining
        # Round down for transport reuse, preserving subsecond planning deadlines.
        seconds = int(timeout) or timeout
        if seconds not in self._clients:
            self._clients[seconds] = bedrock_sdk_client(self.settings, "bedrock-runtime", seconds)
        response = self._clients[seconds].invoke_model(
            modelId=self.space.model,
            body=json.dumps(payload).encode(),
            contentType="application/json",
            accept="application/json",
        )
        headers = response["ResponseMetadata"]["HTTPHeaders"]
        tokens = _tokens(headers.get("x-amzn-bedrock-input-token-count"))
        try:
            data = json.loads(response["body"].read())
        except ValueError:
            return EmbeddingResult(tokens, None)
        if not isinstance(data, dict):
            return EmbeddingResult(tokens, None)
        if self._titan:
            # Image-only requests are billed once per image, independent of token headers.
            tokens = None if kind == "image" else _tokens(data.get("inputTextTokenCount")) or tokens
            values = data.get("embedding")
        else:
            matrix = data.get("embeddings")
            if isinstance(matrix, dict):
                matrix = matrix.get("float")
            values = matrix[0] if isinstance(matrix, list) and len(matrix) == 1 else None
        if data.get("truncated") or not isinstance(values, list):
            return EmbeddingResult(tokens, None)
        return EmbeddingResult(tokens, values)

    def _failure_code(self, exc: Exception) -> str:
        if not isinstance(exc, ClientError):
            return "PROVIDER_ERROR"
        return {
            "AccessDeniedException": "AUTHENTICATION",
            "UnrecognizedClientException": "AUTHENTICATION",
            "ExpiredTokenException": "AUTHENTICATION",
            "ResourceNotFoundException": "MODEL_UNAVAILABLE",
            "ValidationException": "INVALID_INPUT",
            "ThrottlingException": "RATE_LIMIT",
            "ServiceUnavailableException": "PROVIDER_UNAVAILABLE",
            "InternalServerException": "PROVIDER_UNAVAILABLE",
        }.get(exc.response.get("Error", {}).get("Code"), "PROVIDER_ERROR")
