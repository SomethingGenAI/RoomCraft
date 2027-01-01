"""Synthetic vectors test math/provenance only; these are not real model embeddings."""

from __future__ import annotations

import json
import math
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path

import pytest
from catalogue_fixtures import NOW, approve_record
from pydantic import ValidationError

from roomcraft_api.catalogue import validate_catalogue
from roomcraft_api.embeddings import (
    CatalogueVectorIndex,
    ImageEmbeddingCache,
    blend_style,
    cache_key,
    content_hash,
)
from roomcraft_schema.catalogue import CatalogueFile
from roomcraft_schema.embeddings import EmbeddingSpace, EmbeddingVector


@pytest.fixture
def space() -> EmbeddingSpace:
    return EmbeddingSpace(
        provider="google",
        model="synthetic-test-only",
        model_revision="test_v1",
        dimensions=2,
        recipe_id="test_recipe",
    )


def _vector(
    space: EmbeddingSpace, values: list[float], source: bytes = b"image-one", kind: str = "image"
) -> EmbeddingVector:
    return EmbeddingVector(
        space=space,
        values=values,
        source_hash=content_hash(source),
        input_kind=kind,
        created_at=NOW,
    )


def _indexed(
    catalogue: CatalogueFile, space: EmbeddingSpace
) -> tuple[CatalogueVectorIndex, dict[str, EmbeddingVector]]:
    product = catalogue.products[0]
    product.image_sha256 = content_hash(b"image-one")
    second = product.model_copy(
        deep=True,
        update={
            "id": "second",
            "variant_id": "synthetic-second",
            "image_sha256": content_hash(b"image-two"),
        },
    )
    second.price.amount = "59.99"
    approve_record(product)
    approve_record(second)
    catalogue.products.append(second)
    validation = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    vectors = {
        product.id: _vector(space, [1.0, 0.0]),
        second.id: _vector(space, [0.8, 0.6], b"image-two"),
    }
    return CatalogueVectorIndex(catalogue, validation, space, vectors), vectors


@pytest.mark.parametrize(
    "values", [[0.0, 0.0], [math.nan, 1.0], [math.inf, 1.0], [True, 1.0], [1.0]]
)
def test_invalid_vectors_cannot_enter_index(space: EmbeddingSpace, values: list[object]) -> None:
    with pytest.raises(ValidationError):
        _vector(space, values)


def test_cache_reuses_exact_content_and_model(space: EmbeddingSpace, tmp_path: Path) -> None:
    cache = ImageEmbeddingCache(tmp_path)
    vector = _vector(space, [2.0, 1.0])
    cache.put(vector)
    assert cache.get(space, vector.source_hash) == vector
    cache.put(vector.model_copy(update={"created_at": NOW + timedelta(seconds=1)}))
    assert cache.get(space, vector.source_hash).created_at == NOW
    assert cache.get(space, content_hash(b"changed-image")) is None
    for change in (
        {"model_revision": "test_v2"},
        {"dimensions": 3},
        {"recipe_id": "other"},
        {"model": "another-synthetic-model"},
    ):
        assert cache.get(space.model_copy(update=change), vector.source_hash) is None


def test_cache_never_persists_style_queries(space: EmbeddingSpace, tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="only catalogue image"):
        ImageEmbeddingCache(tmp_path).put(_vector(space, [1.0, 0.0], b"private query", "text"))
    assert not list(tmp_path.iterdir())


def test_cache_detects_corruption(space: EmbeddingSpace, tmp_path: Path) -> None:
    cache = ImageEmbeddingCache(tmp_path)
    vector = _vector(space, [1.0, 0.0])
    cache.put(vector)
    path = next(tmp_path.glob("*.json"))
    payload = json.loads(path.read_text())
    payload["source_hash"] = content_hash(b"wrong image")
    path.write_text(json.dumps(payload))
    with pytest.raises(ValueError, match="provenance"):
        cache.get(space, vector.source_hash)


def test_concurrent_cache_writers_do_not_overwrite(space: EmbeddingSpace, tmp_path: Path) -> None:
    cache = ImageEmbeddingCache(tmp_path)

    def write(values: list[float]) -> str:
        try:
            cache.put(_vector(space, values))
            return "saved"
        except ValueError:
            return "conflict"

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(write, [[1.0, 0.0], [0.0, 1.0]]))
    assert sorted(results) == ["conflict", "saved"]
    assert cache.get(space, content_hash(b"image-one")).values in ([1.0, 0.0], [0.0, 1.0])
    assert not list(tmp_path.glob("*.tmp"))


@pytest.mark.parametrize("bad", ["../../outside", "sha256:" + "A" * 64, "sha256:" + " " * 64])
def test_invalid_hash_is_not_a_cache_path(space: EmbeddingSpace, bad: str) -> None:
    with pytest.raises(ValueError):
        cache_key(space, bad)


def test_cosine_ranking_and_filters(catalogue: CatalogueFile, space: EmbeddingSpace) -> None:
    index, _ = _indexed(catalogue, space)
    query = _vector(space, [3.0, 0.0], b"style", "text")
    result = index.rank(query, limit=2)
    assert [h.product_id for h in result.hits] == ["test_product", "second"]
    assert [h.cosine_similarity for h in result.hits] == pytest.approx([1.0, 0.8])
    filtered = index.rank(query, limit=2, max_unit_price_cents=4999)
    assert [h.product_id for h in filtered.hits] == ["test_product"]
    assert filtered.excluded["second"] == "PRICE_FILTER"
    assert not index.rank(query, limit=2, category="chair").hits


def test_ineligible_products_cannot_rank(catalogue: CatalogueFile, space: EmbeddingSpace) -> None:
    _, vectors = _indexed(catalogue, space)
    catalogue.products[0].approval = None
    validated = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    result = CatalogueVectorIndex(catalogue, validated, space, vectors).rank(
        _vector(space, [1.0, 0.0]), limit=3
    )
    assert [h.product_id for h in result.hits] == ["second"]
    assert result.excluded["test_product"] == "INELIGIBLE"


@pytest.mark.parametrize(
    "failure,reason",
    [
        ("absent", "MISSING_EMBEDDING"),
        ("image", "STALE_IMAGE"),
        ("kind", "WRONG_INPUT_KIND"),
        ("hash", "MISSING_IMAGE_HASH"),
    ],
)
def test_missing_or_stale_vectors_are_explicitly_excluded(
    catalogue: CatalogueFile, space: EmbeddingSpace, failure: str, reason: str
) -> None:
    _, vectors = _indexed(catalogue, space)
    if failure == "absent":
        vectors.pop("test_product")
    elif failure == "image":
        vectors["test_product"].source_hash = content_hash(b"older-image")
    elif failure == "kind":
        vectors["test_product"].input_kind = "text"
    else:
        catalogue.products[0].image_sha256 = None
        approve_record(catalogue.products[0])
    validation = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    index = CatalogueVectorIndex(catalogue, validation, space, vectors)
    result = index.rank(_vector(space, [1.0, 0.0]), limit=3)
    assert result.excluded["test_product"] == reason
    assert [h.product_id for h in result.hits] == ["second"]


@pytest.mark.parametrize(
    "change",
    [
        {"provider": "bedrock"},
        {"model": "other"},
        {"model_revision": "older"},
        {"recipe_id": "other-recipe"},
        {"dimensions": 3},
    ],
)
@pytest.mark.parametrize("row", ["eligible", "ineligible", "extra"])
def test_index_rejects_mixed_spaces_before_filtering(
    catalogue: CatalogueFile, space: EmbeddingSpace, change: dict, row: str
) -> None:
    _, vectors = _indexed(catalogue, space)
    if row == "ineligible":
        catalogue.products[0].approval = None
    other = space.model_copy(update=change)
    key = "extra" if row == "extra" else "test_product"
    vectors[key] = _vector(other, [1.0] * other.dimensions)
    validation = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    with pytest.raises(ValueError, match="same embedding space"):
        CatalogueVectorIndex(catalogue, validation, space, vectors)


def test_cannot_reuse_validation_for_changed_catalogue(
    catalogue: CatalogueFile, space: EmbeddingSpace
) -> None:
    validation = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    catalogue.products[0].price.amount = "1.00"
    with pytest.raises(ValueError, match="different catalogue"):
        CatalogueVectorIndex(catalogue, validation, space, {})


def test_query_space_must_match(catalogue: CatalogueFile, space: EmbeddingSpace) -> None:
    index, _ = _indexed(catalogue, space)
    query = _vector(space.model_copy(update={"model_revision": "other"}), [1.0, 0.0])
    with pytest.raises(ValueError, match="same embedding space"):
        index.rank(query, limit=3)


def test_provider_alone_separates_cache_query_and_feedback(
    catalogue: CatalogueFile, space: EmbeddingSpace, tmp_path: Path
) -> None:
    index, vectors = _indexed(catalogue, space)
    image = vectors["test_product"]
    other = EmbeddingSpace.model_validate({**space.model_dump(), "provider": "bedrock"})
    query = _vector(other, [1.0, 0.0], b"style", "text")
    cache = ImageEmbeddingCache(tmp_path)
    cache.put(image)
    assert cache.get(other, image.source_hash) is None
    with pytest.raises(ValueError, match="same embedding space"):
        index.rank(query, limit=1)
    with pytest.raises(ValueError, match="same embedding space"):
        blend_style(
            query, liked=[image], disliked=[], like_weight=1, dislike_weight=0, created_at=NOW
        )


def test_style_feedback_moves_direction(space: EmbeddingSpace) -> None:
    base = _vector(space, [1.0, 0.0], b"base", "text")
    liked = _vector(space, [0.0, 1.0], b"liked")
    shifted = blend_style(
        base, liked=[liked], disliked=[], like_weight=1.0, dislike_weight=0.0, created_at=NOW
    )
    assert shifted.values == pytest.approx([2**-0.5, 2**-0.5])
    negative = blend_style(
        base, liked=[], disliked=[liked], like_weight=0.0, dislike_weight=1.0, created_at=NOW
    )
    assert negative.values[1] < 0 and negative.input_kind == "style_mix"
    assert base.values == [1.0, 0.0]


def test_cancelled_style_direction_is_not_fabricated(space: EmbeddingSpace) -> None:
    base = _vector(space, [1.0, 0.0])
    with pytest.raises(ValueError, match="nonzero"):
        blend_style(
            base, liked=[], disliked=[base], like_weight=0.0, dislike_weight=1.0, created_at=NOW
        )


def test_large_finite_vectors_normalize_without_overflow(space: EmbeddingSpace) -> None:
    result = blend_style(
        _vector(space, [1e308, 1e308]),
        liked=[],
        disliked=[],
        like_weight=0.0,
        dislike_weight=0.0,
        created_at=NOW,
    )
    assert result.values == pytest.approx([2**-0.5, 2**-0.5])
