"""Provider-independent cache, style arithmetic and small in-memory catalogue ranking.

There is no fake embedding fallback. A confirmed producer must supply actual image/text
vectors. Test vectors stay in tests. Ranking never returns placement or fit acceptance.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import tempfile
from collections.abc import Mapping, Sequence
from datetime import datetime
from pathlib import Path

from roomcraft_schema.catalogue import CatalogueFile, CatalogueValidation
from roomcraft_schema.embeddings import (
    EmbeddingSpace,
    EmbeddingVector,
    RankedProduct,
    RankingResult,
)
from roomcraft_schema.media import ProductMedia

from .catalogue import catalogue_snapshot_id
from .embedding_profiles import ENGLISH_PROFILE_RECIPE_ID, PROFILE_RECIPE_ID, product_vector_issue


def content_hash(content: bytes) -> str:
    """Hash actual image bytes or encoded query content, not a mutable image URL."""
    return "sha256:" + hashlib.sha256(content).hexdigest()


def cache_key(space: EmbeddingSpace, image_hash: str) -> str:
    """Changes in bytes, model revision, dimensions or preprocessing invalidate reuse."""
    # Revalidate public inputs before turning them into a path component.
    space = EmbeddingSpace.model_validate(space.model_dump())
    if not isinstance(image_hash, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", image_hash):
        raise ValueError("invalid source hash")
    payload = {"space": space.model_dump(), "image_hash": image_hash}
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


class ImageEmbeddingCache:
    """Content-addressed local cache. No text/style queries are persisted here.

    PostgreSQL storage is still the production integration target. This local cache
    supports reproducible precomputation without making the solve path call a provider.
    """

    def __init__(self, directory: Path) -> None:
        self.directory = directory

    def get(self, space: EmbeddingSpace, image_hash: str) -> EmbeddingVector | None:
        path = self.directory / (cache_key(space, image_hash) + ".json")
        if not path.exists():
            return None
        if path.stat().st_size > 1_000_000:
            raise ValueError("embedding cache entry exceeds its size limit")
        vector = EmbeddingVector.model_validate_json(path.read_bytes())
        if (
            vector.space != space
            or vector.source_hash != image_hash
            or vector.input_kind
            != (
                "image_text"
                if space.recipe_id in {PROFILE_RECIPE_ID, ENGLISH_PROFILE_RECIPE_ID}
                else "image"
            )
        ):
            raise ValueError("embedding cache provenance does not match its key")
        return vector

    def put(self, vector: EmbeddingVector) -> None:
        vector = EmbeddingVector.model_validate(vector.model_dump())
        if vector.input_kind not in {"image", "image_text"}:
            raise ValueError("only catalogue image vectors may be persisted in this cache")
        expected_kind = (
            "image_text"
            if vector.space.recipe_id in {PROFILE_RECIPE_ID, ENGLISH_PROFILE_RECIPE_ID}
            else "image"
        )
        if vector.input_kind != expected_kind:
            raise ValueError("catalogue vector kind must match its preprocessing recipe")
        existing = self.get(vector.space, vector.source_hash)
        if existing is not None:
            if existing.values != vector.values or existing.product_input != vector.product_input:
                raise ValueError("conflicting vectors for the same content and model revision")
            return
        self.directory.mkdir(parents=True, exist_ok=True)
        target = self.directory / (cache_key(vector.space, vector.source_hash) + ".json")
        descriptor, name = tempfile.mkstemp(prefix="embedding-", suffix=".tmp", dir=self.directory)
        temporary = Path(name)
        try:
            with os.fdopen(descriptor, "w") as handle:
                handle.write(vector.model_dump_json())
                handle.flush()
                os.fsync(handle.fileno())
            # Hard linking publishes atomically without overwriting a concurrent result.
            try:
                os.link(temporary, target)
            except FileExistsError:
                other = self.get(vector.space, vector.source_hash)
                if (
                    other is None
                    or other.values != vector.values
                    or other.product_input != vector.product_input
                ):
                    raise ValueError("concurrent embedding cache conflict") from None
        finally:
            temporary.unlink(missing_ok=True)


def blend_style(
    base: EmbeddingVector,
    *,
    liked: Sequence[EmbeddingVector],
    disliked: Sequence[EmbeddingVector],
    like_weight: float,
    dislike_weight: float,
    created_at: datetime,
) -> EmbeddingVector:
    """Shift a style direction using mean liked/disliked directions, with explicit weights."""
    base = EmbeddingVector.model_validate(base.model_dump())
    groups = [list(liked), list(disliked)]
    weights = [like_weight, dislike_weight]
    if any(isinstance(w, bool) or not math.isfinite(w) or w < 0 for w in weights):
        raise ValueError("style weights must be finite and nonnegative")
    combined = _unit(base.values)
    provenance = {"base": base.source_hash, "liked": [], "disliked": [], "weights": weights}
    for vectors, weight, sign, key in zip(
        groups, weights, (1, -1), ("liked", "disliked"), strict=True
    ):
        for raw in vectors:
            vector = EmbeddingVector.model_validate(raw.model_dump())
            if vector.space != base.space:
                raise ValueError("style feedback vectors must use the same embedding space")
            unit = _unit(vector.values)
            combined = [
                x + sign * weight * value / len(vectors)
                for x, value in zip(combined, unit, strict=True)
            ]
            provenance[key].append(vector.source_hash)
    return EmbeddingVector(
        space=base.space,
        input_kind="style_mix",
        source_hash=content_hash(json.dumps(provenance, sort_keys=True).encode()),
        values=_unit(combined),
        created_at=created_at,
    )


class CatalogueVectorIndex:
    """An in-memory cosine index over currently eligible products, with explicit omissions."""

    def __init__(
        self,
        catalogue: CatalogueFile,
        validation: CatalogueValidation,
        space: EmbeddingSpace,
        vectors: Mapping[str, EmbeddingVector],
        *,
        media: Mapping[str, ProductMedia] | None = None,
    ) -> None:
        catalogue = CatalogueFile.model_validate(catalogue.model_dump())
        validation = CatalogueValidation.model_validate(validation.model_dump())
        self.space = EmbeddingSpace.model_validate(space.model_dump())
        self.snapshot_id = catalogue_snapshot_id(catalogue)
        if validation.snapshot_id != self.snapshot_id:
            raise ValueError("eligibility results refer to a different catalogue snapshot")
        # A mixed export is invalid even if today's filters would hide the mismatched rows.
        if any(vector.space != self.space for vector in vectors.values()):
            raise ValueError("all catalogue vectors must use exactly the same embedding space")
        assessments = {a.product_id: a for a in validation.assessments}
        self._excluded: dict[str, str] = {}
        self._entries: list[tuple[str, str, int, list[float]]] = []
        for product in catalogue.products:
            assessment = assessments.get(product.id)
            vector = vectors.get(product.id)
            reason = None
            if assessment is None or not assessment.eligible:
                reason = "INELIGIBLE"
            elif product.image_sha256 is None:
                reason = "MISSING_IMAGE_HASH"
            elif vector is None:
                reason = "MISSING_EMBEDDING"
            else:
                vector = EmbeddingVector.model_validate(vector.model_dump())
                reason = product_vector_issue(
                    product, vector, self.space, media.get(product.id) if media else None
                )
            if reason:
                self._excluded[product.id] = reason
                continue
            self._entries.append(
                (
                    product.id,
                    product.category,
                    assessment.snapshot.price_cents,
                    _unit(vector.values),
                )
            )

    def rank(
        self,
        query: EmbeddingVector,
        *,
        limit: int,
        category: str | None = None,
        max_unit_price_cents: int | None = None,
        exclude_product_ids: Sequence[str] = (),
    ) -> RankingResult:
        """Rank candidates only; unit-price filtering does not claim cheaper delivered fit."""
        query = EmbeddingVector.model_validate(query.model_dump())
        if query.space != self.space:
            raise ValueError(
                "query and catalogue vectors must use exactly the same embedding space"
            )
        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
            raise ValueError("ranking limit must be a positive integer")
        if max_unit_price_cents is not None and (
            isinstance(max_unit_price_cents, bool)
            or not isinstance(max_unit_price_cents, int)
            or max_unit_price_cents < 0
        ):
            raise ValueError("price filter must be whole nonnegative cents")
        direction = _unit(query.values)
        excluded = dict(self._excluded)
        hits = []
        for product_id, product_category, price, unit in self._entries:
            if product_id in exclude_product_ids:
                excluded[product_id] = "USER_EXCLUDED"
            elif category is not None and product_category != category:
                excluded[product_id] = "CATEGORY_FILTER"
            elif max_unit_price_cents is not None and price > max_unit_price_cents:
                excluded[product_id] = "PRICE_FILTER"
            else:
                score = max(
                    -1.0, min(1.0, math.fsum(x * y for x, y in zip(direction, unit, strict=True)))
                )
                hits.append(
                    RankedProduct(
                        product_id=product_id, cosine_similarity=score, unit_price_cents=price
                    )
                )
        hits.sort(key=lambda hit: (-hit.cosine_similarity, hit.product_id))
        return RankingResult(
            catalogue_snapshot=self.snapshot_id,
            space=self.space,
            hits=hits[:limit],
            excluded=excluded,
        )


def _unit(values: Sequence[float]) -> list[float]:
    scale = max(abs(value) for value in values)
    if not math.isfinite(scale) or scale == 0:
        raise ValueError("style vector has no finite nonzero direction")
    scaled = [value / scale for value in values]
    norm = math.sqrt(math.fsum(value * value for value in scaled))
    return [value / norm for value in scaled]
