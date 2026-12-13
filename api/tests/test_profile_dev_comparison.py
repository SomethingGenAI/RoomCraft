"""Predeclared scorer arithmetic with synthetic rankings, never actual model ranks."""

from pathlib import Path

import pytest

from roomcraft_api.embeddings import content_hash
from roomcraft_api.profile_dev_comparison import (
    DevQuery,
    DevQueryRun,
    ProfileDevRun,
    ProfileDevSet,
    score_profile_dev_run,
)
from roomcraft_schema.embeddings import EmbeddingSpace


def _spec() -> ProfileDevSet:
    return ProfileDevSet(
        version="test",
        catalogue_snapshot=content_hash(b"catalogue"),
        status="synthetic",
        scorer_version="source-relevance-v1",
        k=2,
        queries=[
            DevQuery(
                id="source_case",
                text="chair and desk",
                coverage=["category"],
                relevant_product_ids=["chair", "desk"],
                required_categories=["chair", "desk"],
                rationale="synthetic arithmetic",
            ),
            DevQuery(
                id="unlabelled",
                text="unknown material",
                coverage=["missing"],
                relevant_product_ids=[],
                rationale="unsupported material is unscorable",
            ),
        ],
    )


def _run(spec: ProfileDevSet) -> ProfileDevRun:
    return ProfileDevRun(
        dev_set_hash=spec.id,
        catalogue_snapshot=spec.catalogue_snapshot,
        bundle_id=content_hash(b"bundle"),
        space=EmbeddingSpace(
            provider="google",
            model="synthetic",
            model_revision="test",
            dimensions=2,
            recipe_id="synthetic",
        ),
        results=[
            DevQueryRun(
                query_id="source_case",
                ranked_product_ids=["chair", "wrong_desk"],
                status="ok",
                elapsed_s=1.0,
                accounted_usd=0.01,
            )
        ],
    )


def test_irrelevant_category_cannot_earn_recall_and_missing_is_visible() -> None:
    spec = _spec()
    scored = score_profile_dev_run(
        spec,
        _run(spec),
        dev_set_hash=spec.id,
        product_categories={"chair": "chair", "desk": "desk", "wrong_desk": "desk"},
    )
    assert scored["mean_precision_at_k"] == 0.5
    assert scored["mean_relevant_id_recall_at_k"] == 0.5
    assert scored["mean_required_category_recall_at_k"] == 0.5
    assert scored["successful_query_coverage"] == 0.5
    assert scored["queries"][1]["precision_at_k"] is None
    assert scored["queries"][1]["status"] == "missing"


@pytest.mark.parametrize("change", ["hash", "snapshot", "duplicate", "unknown", "duplicate_hit"])
def test_scorer_refuses_mismatched_sets_and_malformed_ranks(change: str) -> None:
    spec = _spec()
    run = _run(spec)
    if change == "hash":
        run.dev_set_hash = content_hash(b"changed")
    elif change == "snapshot":
        run.catalogue_snapshot = content_hash(b"changed")
    elif change == "duplicate":
        run.results.append(run.results[0])
    elif change == "unknown":
        run.results[0].query_id = "unknown"
    else:
        run.results[0].ranked_product_ids = ["chair", "chair"]
    with pytest.raises(ValueError):
        score_profile_dev_run(
            spec,
            run,
            dev_set_hash=spec.id,
            product_categories={"chair": "chair", "desk": "desk", "wrong_desk": "desk"},
        )


def test_failure_scores_zero_even_if_partial_ranks_present() -> None:
    spec = _spec()
    run = _run(spec)
    run.results[0].status = "provider_error"
    scored = score_profile_dev_run(
        spec,
        run,
        dev_set_hash=spec.id,
        product_categories={"chair": "chair", "desk": "desk", "wrong_desk": "desk"},
    )
    assert scored["mean_precision_at_k"] == 0
    assert scored["successful_query_coverage"] == 0
    assert scored["total_accounted_query_usd"] == 0.01


def test_registered_authored_dev_labels_are_source_bound_without_real_ranking() -> None:
    from roomcraft_api.catalogue_store import read_catalogue_file

    root = Path(__file__).resolve().parents[2] / "data/catalogue"
    raw = (root / "product-profile-dev-queries-v1.json").read_bytes()
    spec = ProfileDevSet.model_validate_json(raw)
    catalogue = read_catalogue_file(root / "expanded-beta-catalogue.json")
    run = _run(spec)
    run.dev_set_hash = spec.id
    run.results = []
    result = score_profile_dev_run(
        spec,
        run,
        dev_set_hash=spec.id,
        product_categories={p.id: p.category for p in catalogue.products},
    )
    assert result["total_queries"] == 20
    assert result["labelled_queries"] == 18
    assert all(q.label_status == "ai_authored_provisional" for q in spec.queries)
