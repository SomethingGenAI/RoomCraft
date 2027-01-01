"""Shared catalogue embedding validation, cache, attempt deadlines and cost ledger."""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from math import inf
from typing import Literal, Self

from roomcraft_schema.catalogue import CatalogueProduct
from roomcraft_schema.embeddings import EmbeddingSpace, EmbeddingVector, ProductEmbeddingInput
from roomcraft_schema.media import ProductMedia

from .api_cost import ApiCostLimit, CostReservation, PlanCostLedger
from .config import Settings
from .embedding_profiles import ENGLISH_PROFILE_RECIPE_ID, PROFILE_RECIPE_ID
from .embeddings import ImageEmbeddingCache, content_hash

type InputKind = Literal["image", "image_text", "text"]
type CostBasis = Literal[
    "reported_tokens", "reported_tokens_upper_bound", "per_image", "conservative_reservation"
]


@dataclass(frozen=True)
class EmbeddingPrice:
    max_tokens: int
    usd_per_million: Decimal
    per_image: Decimal = Decimal(0)

    @property
    def reservation(self) -> Decimal:
        return self.per_image + self.max_tokens * self.usd_per_million / 1_000_000


@dataclass(frozen=True)
class EmbeddingResult:
    # Keep usage even when the returned vector is malformed or truncated.
    tokens: int | None
    values: list[float] | None


# The SDK takes whole milliseconds, so a timeout can fire just before the limit it was cut to.
_TIMEOUT_MARGIN_S = 0.05


class EmbeddingFailure(Exception):
    """Sanitized failure; SDK messages/headers/inputs never enter application logs."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


@dataclass(frozen=True)
class EmbeddingCall:
    input_kind: InputKind
    outcome: str
    elapsed_s: float
    input_tokens: int | None
    accounted_usd: str
    cost_basis: CostBasis


class EmbeddingProducer[Request](ABC):
    """One sequential operation, including retries and any agent follow-up queries."""

    query_template: str

    def __init__(
        self,
        settings: Settings,
        cache: ImageEmbeddingCache,
        space: EmbeddingSpace,
        *,
        ledger: PlanCostLedger | None,
        deadline: float | None,
    ) -> None:
        self.space = space
        self.settings = settings
        self.cache = cache
        self.ledger = ledger
        self.deadline = deadline
        self.calls: list[EmbeddingCall] = []
        self.accounted_usd = Decimal(0)
        self._terminal_error: str | None = None

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    @abstractmethod
    def close(self) -> None: ...

    @abstractmethod
    def _image_request(self, data: bytes, mime_type: str) -> Request: ...

    @abstractmethod
    def _price(self, kind: InputKind) -> EmbeddingPrice: ...

    @abstractmethod
    def _send(
        self, kind: InputKind, contents: Request | str, remaining: float
    ) -> EmbeddingResult: ...

    @abstractmethod
    def _failure_code(self, exc: Exception) -> str: ...

    def embed_product(
        self, data: bytes, product: CatalogueProduct, media: ProductMedia | None = None
    ) -> EmbeddingVector:
        raise EmbeddingFailure("PROFILE_RECIPE_REQUIRED")

    def embed_image(self, data: bytes, *, expected_hash: str) -> EmbeddingVector:
        """Embed local catalogue bytes only when they match the recorded source hash."""
        if self.space.recipe_id in {PROFILE_RECIPE_ID, ENGLISH_PROFILE_RECIPE_ID}:
            raise EmbeddingFailure("PROFILE_REQUIRES_DOCUMENT")
        mime_type = self._image_type(data, expected_hash)
        cached = self.cache.get(self.space, expected_hash)
        if cached is not None:
            return cached
        vector = self._embed("image", data, self._image_request(data, mime_type))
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
            # This is a format gate, not a decoder; the provider must also accept the image.
            raise EmbeddingFailure("IMAGE_FORMAT")
        return mime_type

    def embed_text(self, text: str) -> EmbeddingVector:
        """Encode taste as delimited data; this cannot produce fit/budget decisions."""
        if not isinstance(text, str) or not text.strip():
            raise EmbeddingFailure("EMPTY_QUERY")
        # Escape delimiters in untrusted text rather than allowing it to close its wrapper.
        escaped = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        prepared = self.query_template.format(style_text=escaped)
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

    def _remaining(self) -> float:
        limit, code = self._limit()
        remaining = limit - time.monotonic()
        if remaining <= 0:
            raise EmbeddingFailure(code)
        return remaining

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

    def _embed(
        self,
        kind: InputKind,
        raw: bytes,
        contents: Request | str,
        *,
        product_input: ProductEmbeddingInput | None = None,
    ) -> EmbeddingVector:
        settings = self.settings
        price = self._price(kind)
        reservation = price.reservation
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
                result = self._send(kind, contents, remaining)
            except Exception as exc:
                # A call that ran until its limit timed out: say which limit, not "provider".
                late_now = time.monotonic() >= deadline - _TIMEOUT_MARGIN_S
                code = late if late_now else self._failure_code(exc)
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
            tokens = result.tokens
            if type(tokens) is not int or tokens <= 0:
                tokens = None
            charge = reservation
            basis: CostBasis = "conservative_reservation"
            if price.per_image:
                basis = "per_image"
            elif tokens is not None:
                charge = Decimal(tokens) * price.usd_per_million / 1_000_000
                basis = "reported_tokens_upper_bound" if kind == "image_text" else "reported_tokens"
            self.accounted_usd += charge - reservation
            try:
                if tokens is not None and tokens > price.max_tokens:
                    self._terminal_error = "TOKEN_BOUND_EXCEEDED"
                    raise EmbeddingFailure(self._terminal_error)
                if time.monotonic() > deadline:
                    raise EmbeddingFailure(late)
                if result.values is None:
                    raise EmbeddingFailure("INVALID_RESPONSE")
                vector = EmbeddingVector(
                    space=self.space,
                    input_kind=kind,
                    source_hash=product_input.source_hash if product_input else content_hash(raw),
                    product_input=product_input,
                    values=result.values,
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
        kind: InputKind,
        outcome: str,
        start: float,
        tokens: int | None,
        charge: Decimal,
        basis: CostBasis,
        ticket: CostReservation | None,
    ) -> None:
        overrun = False
        if self.ledger is not None and ticket is not None:
            actual = (
                self.ledger.euros_from_usd(charge) if basis != "conservative_reservation" else None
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
