"""Authored metric/provenance adversaries, independent of downloaded model availability."""

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from evaluation.style import StylePair, score_pair, summarize
from evaluation.style_clip import (
    ASSETS,
    ClipSpace,
    ClipSpec,
    ClipVector,
    LocalClip,
    VectorCache,
    cosine,
    digest,
    unit,
    verify_bundle,
)


@pytest.fixture
def space() -> ClipSpace:
    return ClipSpace(
        repository="fixture/clip",
        revision="a" * 40,
        bundle_hash=digest(b"weights"),
        runtime={"fixture": "authored_not_model_inference"},
    )


def vector(
    space: ClipSpace, kind: str, source: bytes, first: float, second: float = 0
) -> ClipVector:
    return ClipVector(
        space=space,
        kind=kind,
        source_hash=digest(source),
        values=unit([first, second] + [0.0] * 510),
    )


@pytest.fixture
def pair() -> StylePair:
    return StylePair(
        id="authored",
        partition="dev",
        purpose="authored_smoke",
        style_text="cozy",
        language="en",
        catalogue_snapshot=digest(b"snapshot"),
        ranking_space={
            "provider": "google",
            "model": "gemini-embedding-2",
            "model_revision": "2",
            "dimensions": 768,
            "recipe_id": "image",
        },
        images={"positive": digest(b"positive"), "negative": digest(b"negative")},
        allowed_products={"desk": ["positive", "negative"], "chair": ["positive", "negative"]},
        required_slots=["desk"],
        roomcraft={"desk": "positive"},
        llm_only={"desk": "negative"},
        roomcraft_evidence=digest(b"a"),
        llm_only_evidence=digest(b"b"),
    )


def vectors(space: ClipSpace) -> dict[str, ClipVector]:
    return {
        "positive": vector(space, "image", b"positive", 1),
        "negative": vector(space, "image", b"negative", -1),
    }


def test_negative_cosine_is_preserved_and_not_softmaxed(pair: StylePair, space: ClipSpace) -> None:
    result = score_pair(pair, vector(space, "text", b"cozy", 1), vectors(space))
    assert result.roomcraft.mean_cosine == 1
    assert result.llm_only.mean_cosine == -1
    assert result.delta == 2
    assert result.scope == "automatic_style_only_no_fit_or_human_claim"


def test_repeated_products_count_as_items_not_unique_ids(pair: StylePair, space: ClipSpace) -> None:
    pair.allowed_products["table"] = ["positive", "negative"]
    pair.roomcraft = {"desk": "positive", "chair": "positive", "table": "negative"}
    result = score_pair(pair, vector(space, "text", b"cozy", 1), vectors(space))
    assert result.roomcraft.mean_cosine == pytest.approx(1 / 3)
    assert result.roomcraft.selected_item_count == 3
    assert result.llm_only.selected_item_count == 1


@pytest.mark.parametrize(
    "change",
    [
        {"partition": "test"},
        {"language": "de"},
        {"style_text": "  "},
        {"required_slots": ["desk", "desk"]},
        {"required_slots": ["missing"]},
        {"llm_only": {}},
        {"llm_only": {"chair": "positive"}},
        {"llm_only": {"desk": "unknown"}},
        {"llm_only": {"other": "positive"}},
        {"allowed_products": {"desk": ["unknown"]}},
        {"allowed_products": {"desk": ["positive", "positive"]}},
        {"images": {"positive": "not-a-hash"}},
        {"roomcraft_evidence": "unretained"},
    ],
)
def test_invalid_or_incomparable_experiment_is_rejected(pair: StylePair, change: dict) -> None:
    with pytest.raises(ValidationError):
        StylePair.model_validate({**pair.model_dump(), **change})


@pytest.mark.parametrize("failure", ["missing", "stale", "other_model", "wrong_kind"])
def test_no_silent_product_exclusion(pair: StylePair, space: ClipSpace, failure: str) -> None:
    images = vectors(space)
    if failure == "missing":
        del images["negative"]
    elif failure == "stale":
        images["negative"].source_hash = digest(b"other-photo")
    elif failure == "other_model":
        images["negative"].space = space.model_copy(update={"revision": "b" * 40})
    else:
        images["negative"].kind = "text"
    with pytest.raises(ValueError):
        score_pair(pair, vector(space, "text", b"cozy", 1), images)


def test_changed_brief_and_ranking_model_are_rejected(pair: StylePair, space: ClipSpace) -> None:
    with pytest.raises(ValueError, match="exact common brief"):
        score_pair(pair, vector(space, "text", b"different", 1), vectors(space))
    pair.ranking_space.model = space.repository
    with pytest.raises(ValueError, match="independent"):
        score_pair(pair, vector(space, "text", b"cozy", 1), vectors(space))


@pytest.mark.parametrize(
    "values", [[0.0] * 512, [float("nan")] * 512, [float("inf")] * 512, [1.0] * 768]
)
def test_invalid_inference_never_becomes_a_vector(values: list[float]) -> None:
    with pytest.raises(ValueError):
        unit(values)


def test_mutated_vector_is_revalidated(space: ClipSpace) -> None:
    text = vector(space, "text", b"cozy", 1)
    text.values = [0.0] * 512
    with pytest.raises(ValueError):
        cosine(text, vector(space, "image", b"positive", 1))


def test_equal_case_weight_and_failure_denominators(pair: StylePair, space: ClipSpace) -> None:
    result = score_pair(pair, vector(space, "text", b"cozy", 1), vectors(space))
    partial = summarize([result], [{"case_id": "failed"}], 2)
    assert partial["higher_mean_all_requested"] is None
    assert not partial["comparison_complete"]
    assert partial["scored_pairs"] == 1
    assert partial["k4_satisfied"] is None
    empty = summarize([], [{"case_id": "failed"}], 1)
    assert empty["mean_paired_delta_scored_pairs"] is None
    with pytest.raises(ValueError):
        summarize([result], [], 2)


def test_cache_separates_model_revision_and_rejects_corruption(
    tmp_path: Path, space: ClipSpace
) -> None:
    cache = VectorCache(tmp_path)
    image = vector(space, "image", b"positive", 1)
    cache.put(image)
    cache.put(image)
    assert cache.get(space, image.source_hash) == image
    assert cache.get(space.model_copy(update={"revision": "b" * 40}), image.source_hash) is None
    with pytest.raises(ValueError, match="conflicting"):
        cache.put(vector(space, "image", b"positive", -1))
    with pytest.raises(ValueError, match="style text"):
        cache.put(vector(space, "text", b"cozy", 1))
    path = cache.path(space, image.source_hash)
    data = json.loads(path.read_text())
    data["source_hash"] = digest(b"other")
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="provenance"):
        cache.get(space, image.source_hash)


def test_cached_images_still_check_actual_source_bytes(tmp_path: Path, space: ClipSpace) -> None:
    model = LocalClip.__new__(LocalClip)
    model.space = space
    model.cache = VectorCache(tmp_path / "cache")
    image = vector(space, "image", b"positive", 1)
    model.cache.put(image)
    path = tmp_path / "image"
    path.write_bytes(b"positive")
    assert model.image(path, image.source_hash) == image
    path.write_bytes(b"changed")
    with pytest.raises(ValueError, match="bytes"):
        model.image(path, image.source_hash)


def test_bundle_pins_all_assets_including_preprocessing(tmp_path: Path) -> None:
    content = b"authored-test-bundle-not-weights"
    spec = ClipSpec(
        repository="fixture/clip",
        revision="a" * 40,
        license="mit",
        dimensions=512,
        language="en",
        files={name: digest(content)[7:] for name in ASSETS},
    )
    for name in ASSETS:
        (tmp_path / name).write_bytes(content)
    assert verify_bundle(tmp_path, spec).startswith("sha256:")
    (tmp_path / "preprocessor_config.json").write_bytes(b"altered")
    with pytest.raises(ValueError, match="hash mismatch"):
        verify_bundle(tmp_path, spec)
    spec.files["../unsafe.py"] = digest(content)[7:]
    with pytest.raises(ValidationError):
        ClipSpec.model_validate(spec.model_dump())
