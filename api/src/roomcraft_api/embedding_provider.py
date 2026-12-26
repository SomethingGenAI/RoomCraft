"""Bounded Gemini image/text embeddings; no generated or random-vector fallback.

One producer owns one sequential precomputation/query budget. The application must
reuse its budget for the whole operation, not construct a fresh producer per retry.
Attach the same PlanCostLedger used by generation before enabling live style queries.
Offline precomputation may omit it and retains the separate producer USD ceiling.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from decimal import Decimal
from math import inf
from pathlib import Path
from typing import Literal

from google import genai
from google.genai import types

from roomcraft_schema.catalogue import CatalogueProduct
from roomcraft_schema.embeddings import EmbeddingSpace, EmbeddingVector, ProductEmbeddingInput
from roomcraft_schema.media import ProductMedia

from .api_cost import ApiCostLimit, CostReservation, PlanCostLedger
from .config import Settings, get_settings
from .embedding_profiles import (
    ENGLISH_PROFILE_RECIPE_ID,
    IMAGE_RECIPE_ID,
    PROFILE_RECIPE_ID,
    product_embedding_input,
)
from .embeddings import ImageEmbeddingCache, content_hash
from .prompts import PROMPT_DIR

# Changing preprocessing must change this identity to invalidate cached vectors.
RECIPE_ID = IMAGE_RECIPE_ID
# Path-based on purpose: Vercel imports this package as `src.roomcraft_api`, not `roomcraft_api`.
QUERY_TEMPLATE = (PROMPT_DIR / "embedding_query_v1.txt").read_text(encoding="utf-8").strip()


# The SDK takes whole milliseconds, so a timeout can fire just before the limit it was cut to.
_TIMEOUT_MARGIN_S = 0.05


class EmbeddingFailure(Exception):
    """Sanitized failure; SDK messages/headers/inputs never enter application logs."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


@dataclass(frozen=True)
class EmbeddingCall:
    input_kind: Literal["image", "image_text", "text"]
    outcome: str
    elapsed_s: float
    input_tokens: int | None
    accounted_usd: str
    cost_basis: Literal[
        "reported_tokens", "reported_tokens_upper_bound", "conservative_reservation"
    ]


class GeminiEmbeddingProducer:
    """Context-managed, sequential producer. Text and style vectors are never persisted."""

    def __init__(
        self,
        settings: Settings,
        cache: ImageEmbeddingCache,
        *,
        ledger: PlanCostLedger | None = None,
        recipe_id: str = IMAGE_RECIPE_ID,
        deadline: float | None = None,
    ) -> None:
        """``deadline`` is the planning request's time budget (a ``time.monotonic()`` value).
        With it, every call's timeout is cut to the time left, and running out of that time
        fails with ``REQUEST_DEADLINE`` rather than the per-call ``DEADLINE`` (K6)."""
        if recipe_id not in {IMAGE_RECIPE_ID, PROFILE_RECIPE_ID, ENGLISH_PROFILE_RECIPE_ID}:
            raise EmbeddingFailure("UNSUPPORTED_RECIPE")
        if settings.gemini_api_key is None or not settings.gemini_api_key.get_secret_value():
            raise EmbeddingFailure("MISSING_CREDENTIAL")
        self.settings = settings
        self.cache = cache
        self.ledger = ledger
        self.deadline = deadline
        self.calls: list[EmbeddingCall] = []
        self.accounted_usd = Decimal(0)
        self._terminal_error: str | None = None
        self.space = EmbeddingSpace(
            provider="google",
            model=settings.embedding_model,
            model_revision=settings.embedding_model_revision,
            dimensions=settings.embedding_dimensions,
            recipe_id=recipe_id,
        )
        limit, code = self._limit()
        if limit <= time.monotonic():
            raise EmbeddingFailure(code)
        self._client = genai.Client(
            api_key=settings.gemini_api_key.get_secret_value(),
            http_options=self._http_options(limit - time.monotonic()),
        )
        try:
            model = self._client.models.get(model=settings.embedding_model)
            if (
                model.version != settings.embedding_model_revision
                or "embedContent" not in (model.supported_actions or [])
                or model.name != "models/" + settings.embedding_model.removeprefix("models/")
            ):
                raise EmbeddingFailure("MODEL_MISMATCH")
        except Exception as exc:
            self._client.close()
            if isinstance(exc, EmbeddingFailure):
                raise
            raise EmbeddingFailure(_failure_code(exc)) from None

    def __enter__(self) -> GeminiEmbeddingProducer:
        return self

    def __exit__(self, *_: object) -> None:
        self._client.close()

    def embed_image(self, data: bytes, *, expected_hash: str) -> EmbeddingVector:
        """Embed local catalogue bytes only when they match the recorded source hash."""
        if self.space.recipe_id != IMAGE_RECIPE_ID:
            raise EmbeddingFailure("PROFILE_REQUIRES_DOCUMENT")
        mime_type = self._image_type(data, expected_hash)
        cached = self.cache.get(self.space, expected_hash)
        if cached is not None:
            return cached
        vector = self._embed("image", data, [types.Part.from_bytes(data=data, mime_type=mime_type)])
        self.cache.put(vector)
        return vector

    def embed_product(
        self, data: bytes, product: CatalogueProduct, media: ProductMedia | None = None
    ) -> EmbeddingVector:
        """Aggregate exactly one image and one sourced descriptor in one Content."""
        if self.space.recipe_id not in {PROFILE_RECIPE_ID, ENGLISH_PROFILE_RECIPE_ID}:
            raise EmbeddingFailure("PROFILE_RECIPE_REQUIRED")
        try:
            provenance = product_embedding_input(product, media, recipe_id=self.space.recipe_id)
        except ValueError:
            raise EmbeddingFailure("INVALID_PRODUCT_DESCRIPTOR") from None
        mime_type = self._image_type(data, provenance.image_hash)
        if len(provenance.descriptor_text.encode("utf-8")) > self.settings.embedding_max_text_bytes:
            raise EmbeddingFailure("DESCRIPTOR_SIZE")
        cached = self.cache.get(self.space, provenance.source_hash)
        if cached is not None:
            if cached.product_input != provenance:
                raise EmbeddingFailure("CACHE_PROVENANCE_MISMATCH")
            return cached
        # Direct parts use the documented aggregation path; separate Content objects
        # would create separate vectors and are deliberately never constructed here.
        contents = [
            types.Part.from_text(text=provenance.descriptor_text),
            types.Part.from_bytes(data=data, mime_type=mime_type),
        ]
        vector = self._embed("image_text", b"", contents, product_input=provenance)
        self.cache.put(vector)
        return vector

    def _image_type(self, data: bytes, expected_hash: str) -> str:
        if (
            not isinstance(data, bytes)
            or not 0 < len(data) <= self.settings.embedding_max_image_bytes
        ):
            raise EmbeddingFailure("IMAGE_SIZE")
        if content_hash(data) != expected_hash:
            raise EmbeddingFailure("IMAGE_HASH_MISMATCH")
        if data.startswith(bytes.fromhex("ffd8ff")) and data.endswith(bytes.fromhex("ffd9")):
            mime_type = "image/jpeg"
        elif data.startswith(bytes.fromhex("89504e470d0a1a0a")) and data.endswith(
            bytes.fromhex("0000000049454e44ae426082")
        ):
            mime_type = "image/png"
        else:
            # This is a format gate, not a decoder; Gemini must also accept the image.
            raise EmbeddingFailure("IMAGE_FORMAT")
        return mime_type

    def embed_text(self, text: str) -> EmbeddingVector:
        """Encode taste as delimited data; this cannot produce fit/budget decisions."""
        if not isinstance(text, str) or not text.strip():
            raise EmbeddingFailure("EMPTY_QUERY")
        # Escape delimiters in untrusted text rather than allowing it to close its wrapper.
        escaped = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        prepared = QUERY_TEMPLATE.format(style_text=escaped)
        raw = prepared.encode("utf-8")
        if len(raw) > self.settings.embedding_max_text_bytes:
            raise EmbeddingFailure("QUERY_SIZE")
        return self._embed("text", raw, prepared)

    @contextmanager
    def deadline_scope(self, deadline: float) -> Iterator[None]:
        """Narrow this sequential producer's deadline without resetting cache or spend."""
        previous = self.deadline
        self.deadline = deadline if previous is None else min(previous, deadline)
        try:
            yield
        finally:
            self.deadline = previous

    def _limit(self) -> tuple[float, str]:
        """When the next call must end, and the failure code if it does not."""
        own = (
            inf
            if self.settings.preview_disable_time_limits
            else time.monotonic() + self.settings.embedding_timeout_s
        )
        if self.deadline is not None and self.deadline < own:
            return self.deadline, "REQUEST_DEADLINE"
        return own, "DEADLINE"

    def _http_options(self, timeout_s: float) -> types.HttpOptions:
        return types.HttpOptions(
            timeout=max(1, int(timeout_s * 1000)) if timeout_s != inf else None,
            # SDK retries would bypass this producer's budget/deadline accounting.
            retry_options=types.HttpRetryOptions(attempts=1),
        )

    def _embed(
        self,
        kind: Literal["image", "image_text", "text"],
        raw: bytes,
        contents: str | list[types.Part] | types.Content,
        *,
        product_input: ProductEmbeddingInput | None = None,
    ) -> EmbeddingVector:
        settings = self.settings
        rate = (
            settings.embedding_image_usd_per_million_tokens
            if kind == "image"
            else settings.embedding_text_usd_per_million_tokens
        )
        if kind == "image_text":
            # SDK reports aggregate tokens, not a modality split. Apply the higher tariff
            # to all tokens rather than undercounting images at the cheaper text rate.
            rate = max(rate, settings.embedding_image_usd_per_million_tokens)
        reservation = Decimal(settings.embedding_reservation_tokens) * rate / 1_000_000
        deadline, late = self._limit()
        for attempt in range(settings.embedding_max_retries + 1):
            if self._terminal_error:
                raise EmbeddingFailure(self._terminal_error)
            if len(self.calls) >= settings.embedding_max_requests:
                raise EmbeddingFailure("REQUEST_LIMIT")
            if self.accounted_usd + reservation > settings.embedding_spend_cap_usd:
                raise EmbeddingFailure("SPEND_LIMIT")
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise EmbeddingFailure(late)
            ticket = None
            if self.ledger is not None:
                try:
                    ticket = self.ledger.reserve(
                        "embedding", self.ledger.euros_from_usd(reservation)
                    )
                except ApiCostLimit:
                    raise EmbeddingFailure("PLAN_API_SPEND_LIMIT") from None
                except ValueError:
                    raise EmbeddingFailure("COST_CONFIGURATION") from None
            self.accounted_usd += reservation
            start = time.monotonic()
            try:
                result = self._client.models.embed_content(
                    model=settings.embedding_model,
                    contents=contents,
                    # Embedding 2 does not accept task_type; the text prefix is deliberate.
                    config=types.EmbedContentConfig(
                        output_dimensionality=self.space.dimensions,
                        http_options=self._http_options(remaining),
                    ),
                )
            except Exception as exc:
                # A call that ran until its limit timed out: say which limit, not "provider".
                late_now = time.monotonic() >= deadline - _TIMEOUT_MARGIN_S
                code = late if late_now else _failure_code(exc)
                self._record(
                    kind, code, start, None, reservation, "conservative_reservation", ticket
                )
                if code in {"CREDITS_EXHAUSTED", "AUTHENTICATION", "MODEL_UNAVAILABLE"}:
                    self._terminal_error = code
                retryable = code in {"RATE_LIMIT", "PROVIDER_UNAVAILABLE"}
                delay = settings.embedding_retry_delay_s
                if retryable and attempt < settings.embedding_max_retries:
                    if time.monotonic() + delay >= deadline:
                        raise EmbeddingFailure(late) from None
                    time.sleep(delay)
                    continue
                raise EmbeddingFailure(code) from None
            tokens = result.usage_metadata.prompt_token_count if result.usage_metadata else None
            if type(tokens) is not int or tokens <= 0:
                tokens = None
            charge = Decimal(tokens) * rate / 1_000_000 if tokens is not None else reservation
            basis = "reported_tokens" if tokens is not None else "conservative_reservation"
            if kind == "image_text" and tokens is not None:
                basis = "reported_tokens_upper_bound"
            self.accounted_usd += charge - reservation
            try:
                if tokens is not None and tokens > settings.embedding_reservation_tokens:
                    self._terminal_error = "TOKEN_BOUND_EXCEEDED"
                    raise EmbeddingFailure(self._terminal_error)
                if time.monotonic() > deadline:
                    raise EmbeddingFailure(late)
                if result.truncated or not result.embeddings or len(result.embeddings) != 1:
                    raise EmbeddingFailure("INVALID_RESPONSE")
                vector = EmbeddingVector(
                    space=self.space,
                    input_kind=kind,
                    source_hash=product_input.source_hash if product_input else content_hash(raw),
                    product_input=product_input,
                    values=result.embeddings[0].values,
                    created_at=datetime.now(UTC),
                )
            except Exception as exc:
                code = exc.code if isinstance(exc, EmbeddingFailure) else "INVALID_RESPONSE"
                self._record(kind, code, start, tokens, charge, basis, ticket)
                raise EmbeddingFailure(code) from None
            self._record(kind, "ok", start, tokens, charge, basis, ticket)
            return vector
        raise EmbeddingFailure("RETRIES_EXHAUSTED")

    def _record(
        self,
        kind: Literal["image", "image_text", "text"],
        outcome: str,
        start: float,
        tokens: int | None,
        charge: Decimal,
        basis: Literal[
            "reported_tokens", "reported_tokens_upper_bound", "conservative_reservation"
        ],
        ticket: CostReservation | None,
    ) -> None:
        overrun = False
        if self.ledger is not None and ticket is not None:
            actual = (
                self.ledger.euros_from_usd(charge)
                if basis in {"reported_tokens", "reported_tokens_upper_bound"}
                else None
            )
            try:
                self.ledger.settle(ticket, actual)
            except ApiCostLimit:
                self._terminal_error = "PLAN_API_SPEND_LIMIT"
                outcome = self._terminal_error
                overrun = True
        self.calls.append(
            EmbeddingCall(kind, outcome, time.monotonic() - start, tokens, str(charge), basis)
        )
        if overrun:
            raise EmbeddingFailure("PLAN_API_SPEND_LIMIT") from None


def _failure_code(exc: Exception) -> str:
    # Never expose the original message: it may contain a credential, URL or user text.
    code = getattr(exc, "code", None)
    return {
        400: "INVALID_INPUT",
        401: "AUTHENTICATION",
        402: "CREDITS_EXHAUSTED",
        403: "AUTHENTICATION",
        404: "MODEL_UNAVAILABLE",
        429: "RATE_LIMIT",
        500: "PROVIDER_UNAVAILABLE",
        502: "PROVIDER_UNAVAILABLE",
        503: "PROVIDER_UNAVAILABLE",
        504: "PROVIDER_UNAVAILABLE",
    }.get(code, "PROVIDER_ERROR")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "image", type=Path, help="Local PNG/JPEG already acquired from a known source"
    )
    parser.add_argument("--sha256", required=True, help="Recorded sha256:... of the image bytes")
    parser.add_argument("--cache", type=Path, default=Path(".roomcraft-cache/embeddings"))
    args = parser.parse_args()
    producer = None
    try:
        settings = get_settings()
        with args.image.open("rb") as handle:
            data = handle.read(settings.embedding_max_image_bytes + 1)
        with GeminiEmbeddingProducer(settings, ImageEmbeddingCache(args.cache)) as producer:
            vector = producer.embed_image(data, expected_hash=args.sha256)
        print(json.dumps({"status": "ok", "space": vector.space.model_dump()}))
        return 0
    except (EmbeddingFailure, OSError, ValueError) as exc:
        code = exc.code if isinstance(exc, EmbeddingFailure) else "LOCAL_INPUT_OR_CACHE_ERROR"
        print(json.dumps({"status": "error", "code": code}))
        return 1
    finally:
        if producer is not None:
            print(json.dumps({"calls": [asdict(call) for call in producer.calls]}))


if __name__ == "__main__":
    sys.exit(main())
