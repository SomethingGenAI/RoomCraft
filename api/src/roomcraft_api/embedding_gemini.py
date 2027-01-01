"""Gemini Embedding 2 adapter for the existing image and sourced-profile recipes."""

from __future__ import annotations

from math import inf

from google import genai
from google.genai import types

from roomcraft_schema.catalogue import CatalogueProduct
from roomcraft_schema.embeddings import EmbeddingSpace, EmbeddingVector
from roomcraft_schema.media import ProductMedia

from .api_cost import PlanCostLedger
from .config import Settings
from .embedding_client import (
    EmbeddingFailure,
    EmbeddingPrice,
    EmbeddingProducer,
    EmbeddingResult,
    InputKind,
)
from .embedding_profiles import (
    ENGLISH_PROFILE_RECIPE_ID,
    IMAGE_RECIPE_ID,
    PROFILE_RECIPE_ID,
    product_embedding_input,
)
from .embeddings import ImageEmbeddingCache
from .prompts import PROMPT_DIR

# Changing preprocessing must change this identity to invalidate cached vectors.
RECIPE_ID = IMAGE_RECIPE_ID
# Path-based on purpose: Vercel imports this package as `src.roomcraft_api`, not `roomcraft_api`.
QUERY_TEMPLATE = (PROMPT_DIR / "embedding_query_v1.txt").read_text(encoding="utf-8").strip()


class GeminiEmbeddingProducer(EmbeddingProducer[list[types.Part]]):
    query_template = QUERY_TEMPLATE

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
        space = EmbeddingSpace(
            provider="google",
            model=settings.embedding_model,
            model_revision=settings.embedding_model_revision,
            dimensions=settings.embedding_dimensions,
            recipe_id=recipe_id,
        )
        super().__init__(settings, cache, space, ledger=ledger, deadline=deadline)
        remaining = self._remaining()
        self._client = genai.Client(
            api_key=settings.gemini_api_key.get_secret_value(),
            http_options=self._http_options(remaining),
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
            raise EmbeddingFailure(self._failure_code(exc)) from None

    def close(self) -> None:
        self._client.close()

    def _image_request(self, data: bytes, mime_type: str) -> list[types.Part]:
        return [types.Part.from_bytes(data=data, mime_type=mime_type)]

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

    def _http_options(self, timeout_s: float) -> types.HttpOptions:
        return types.HttpOptions(
            timeout=max(1, int(timeout_s * 1000)) if timeout_s != inf else None,
            # SDK retries would bypass this producer's budget/deadline accounting.
            retry_options=types.HttpRetryOptions(attempts=1),
        )

    def _price(self, kind: InputKind) -> EmbeddingPrice:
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
        return EmbeddingPrice(settings.embedding_reservation_tokens, rate)

    def _send(
        self, kind: InputKind, contents: list[types.Part] | str, remaining: float
    ) -> EmbeddingResult:
        result = self._client.models.embed_content(
            model=self.settings.embedding_model,
            contents=contents,
            config=types.EmbedContentConfig(
                output_dimensionality=self.space.dimensions,
                http_options=self._http_options(remaining),
            ),
        )
        tokens = result.usage_metadata.prompt_token_count if result.usage_metadata else None
        if result.truncated or not result.embeddings or len(result.embeddings) != 1:
            return EmbeddingResult(tokens, None)
        return EmbeddingResult(tokens, result.embeddings[0].values)

    def _failure_code(self, exc: Exception) -> str:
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
