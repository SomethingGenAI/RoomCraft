"""Real stored query/image vectors → feedback → candidates → actual independent fit checks.

These authored development inputs do not establish live B UI/agent integration or UAT.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from roomcraft_api.catalogue import validate_catalogue
from roomcraft_api.catalogue_quotes import resolve_delivery
from roomcraft_api.catalogue_recommendations import CatalogueRecommender, build_rag_context
from roomcraft_api.config import Settings
from roomcraft_api.embedding_provider import QUERY_TEMPLATE
from roomcraft_api.embeddings import content_hash
from roomcraft_schema import (
    CatalogueFile,
    CatalogueItem,
    CatalogueMedia,
    CatalogueRecommendationRequest,
    CheckPolicy,
    DoorOpening,
    EmbeddingSpace,
    EmbeddingVector,
    Plan,
    Point,
    ProductFeedback,
    Room,
    SolveLimits,
    SolveResult,
    VerificationContext,
)
from roomcraft_solver.checker import report_is_current, verify_plan
from roomcraft_solver.costing import quote_delivery
from roomcraft_solver.placement import solve_layout

DATA = Path(__file__).resolve().parents[2] / "data" / "catalogue"


def load_real_inputs() -> tuple[
    CatalogueFile, CatalogueMedia, CatalogueRecommender, dict[str, EmbeddingVector], datetime
]:
    catalogue = CatalogueFile.model_validate_json(
        (DATA / "expanded-beta-catalogue.json").read_bytes()
    )
    media = CatalogueMedia.model_validate_json((DATA / "picks-media.json").read_bytes())
    export = json.loads((DATA / "expanded-image-vectors-2026-11-30.json").read_bytes())
    space = EmbeddingSpace.model_validate(export["gemini_space"])
    vectors = {
        item["product_id"]: EmbeddingVector.model_validate(item["gemini"])
        for item in export["products"]
    }
    queries = json.loads((DATA / "picks-rag-dev-queries.json").read_bytes())
    query_vectors = {
        item["id"]: EmbeddingVector.model_validate(item["vector"]) for item in queries["queries"]
    }
    as_of = max(vector.created_at for vector in query_vectors.values()) + timedelta(seconds=1)
    recommender = CatalogueRecommender(
        catalogue, media, space, vectors, settings=Settings(_env_file=None)
    )
    return catalogue, media, recommender, query_vectors, as_of


def test_authored_query_vectors_are_real_compatible_and_bound_to_the_versioned_template() -> None:
    _, _, _, vectors, _ = load_real_inputs()
    data = json.loads((DATA / "picks-rag-dev-queries.json").read_bytes())
    assert set(vectors) == {"scandinavian", "minimal", "cosy", "industrial"}
    assert len(data["calls"]) == 4
    for query in data["queries"]:
        vector = vectors[query["id"]]
        assert vector.space.model == "gemini-embedding-2"
        assert vector.space.dimensions == 768 and vector.input_kind == "text"
        assert vector.source_hash == content_hash(
            QUERY_TEMPLATE.format(style_text=query["text"]).encode()
        )


def test_retrieval_keeps_distinct_categories_from_the_same_family() -> None:
    _, media, recommender, queries, as_of = load_real_inputs()
    request = CatalogueRecommendationRequest(
        catalogue_snapshot=media.catalogue_snapshot,
        preference_revision=0,
        query=queries["minimal"],
        categories=["shoe_storage_bench", "shoe_rack"],
        exclude_product_ids=["ikea_20585883"],
        max_unit_price_cents=15000,
        limit=10,
    )

    result = recommender.recommend(request, as_of=as_of, postal_code="80331")

    tjusig_categories = [
        hit.facts.category
        for hit in result.hits
        if hit.media and hit.media.family_id == "ikea_tjusig"
    ]
    assert sorted(tjusig_categories) == ["shoe_rack", "shoe_storage_bench"]


def test_real_picks_colour_feedback_replacement_and_furnish_share_identity() -> None:
    _, media, recommender, queries, as_of = load_real_inputs()
    request = CatalogueRecommendationRequest(
        catalogue_snapshot=media.catalogue_snapshot,
        preference_revision=0,
        query=queries["scandinavian"],
        categories=["chair"],
        limit=2,
    )
    initial = recommender.recommend(
        request,
        as_of=as_of,
        postal_code="80331",
        fulfilment_mode="self_transport",
        pickup_store_id="ikea_de_066",
    )
    assert len(initial.hits) == 2
    liked, passed = initial.hits
    assert len(liked.compatible_variant_product_ids) >= 2
    # B changes a colour by replacing that exact variant's current feedback entry.
    alternate = next(
        key for key in liked.compatible_variant_product_ids if key != liked.facts.product_id
    )
    record = next(item for item in media.products if item.product_id == alternate)
    request.feedback = [
        ProductFeedback(product_id=alternate, variant_id=record.variant_id, vote="like"),
        ProductFeedback(
            product_id=passed.facts.product_id, variant_id=passed.facts.variant_id, vote="pass"
        ),
    ]
    request.preference_revision = 1
    replacement = recommender.recommend(
        request,
        as_of=as_of,
        postal_code="80331",
        fulfilment_mode="self_transport",
        pickup_store_id="ikea_de_066",
    )
    furnish = recommender.recommend(
        request,
        as_of=as_of,
        postal_code="80331",
        fulfilment_mode="self_transport",
        pickup_store_id="ikea_de_066",
    )
    assert replacement == furnish
    assert passed.facts.product_id not in [hit.facts.product_id for hit in replacement.hits]
    assert replacement.request_hash != initial.request_hash
    for hit in furnish.hits:
        assert hit.media.variant_id == hit.facts.variant_id
        assert hit.media.product_id == hit.facts.product_id
        assert hit.photo_status == "rights_unconfirmed"
    context = build_rag_context(furnish)
    assert context.request_hash == replacement.request_hash
    assert context.delivery_cost_status == "self_transport_stock_unconfirmed"


def make_real_candidate() -> tuple[Room, Plan, VerificationContext]:
    catalogue, media, recommender, queries, as_of = load_real_inputs()
    selected = []
    feedback = [ProductFeedback(product_id="ikea_00457235", variant_id="00457235", vote="like")]
    for category in ["bed", "desk", "chair", "side_table", "clothes_rail", "floor_lamp"]:
        request = CatalogueRecommendationRequest(
            catalogue_snapshot=media.catalogue_snapshot,
            preference_revision=1,
            query=queries["scandinavian"],
            categories=[category],
            limit=1,
            feedback=feedback,
        )
        result = recommender.recommend(
            request,
            as_of=as_of,
            postal_code="80331",
            fulfilment_mode="self_transport",
            pickup_store_id="ikea_de_066",
            bed_access_profile="single_left",
        )
        assert result.status == "ready"
        selected.append(result.hits[0].facts)
    validated = validate_catalogue(
        catalogue,
        postal_code="80331",
        as_of=as_of,
        fulfilment_mode="self_transport",
        pickup_store_id="ikea_de_066",
        bed_access_profile="single_left",
    )
    products = {a.product_id: a.snapshot for a in validated.assessments if a.eligible}
    source_access = {
        assessment.product_id: assessment.access_sides
        for assessment in validated.assessments
        if assessment.eligible
    }
    room = Room(
        schema_version="1.0",
        id="authored_rag_room",
        revision=1,
        ceiling_height_cm=250,
        outline=[Point(x_cm=x, y_cm=y) for x, y in [(0, 0), (600, 0), (600, 500), (0, 500)]],
        openings=[
            DoorOpening(
                id="entry",
                kind="door",
                wall=3,
                offset_cm=20,
                width_cm=80,
                hinge="start",
                swing="inward",
            )
        ],
    )
    items = [
        CatalogueItem(
            id=f"item_{fact.category}",
            source="catalogue",
            product_id=fact.product_id,
            snapshot=products[fact.product_id],
            priority=index + 1,
            role="must_have" if fact.category in ("bed", "desk") else "optional",
        )
        for index, fact in enumerate(selected)
    ]
    candidate = Plan(
        schema_version="1.0",
        id="authored_rag_plan",
        room_id=room.id,
        room_revision=room.revision,
        budget_cents=100000,
        catalogue_snapshot=validated.snapshot_id,
        items=items,
    )
    context = VerificationContext(
        policy=CheckPolicy(
            id="authored_rag_60cm",
            walkway_width_cm=60,
            standing_headroom_cm=200,
            window_clearance_cm=60,
            radiator_clearance_cm=10,
            allowed_rotations=[0, 90, 180, 270],
        ),
        budget_cents=candidate.budget_cents,
        catalogue_snapshot=validated.snapshot_id,
        products=products,
        delivery=resolve_delivery(candidate, validated),
        required_item_ids=[item.id for item in items if item.role == "must_have"],
        access_sides={item.id: source_access[item.product_id] for item in items},
        entrance_id="entry",
    )
    return room, candidate, context


def test_real_retrieved_selection_is_independently_verified_and_pin_protected() -> None:
    room, candidate, context = make_real_candidate()
    result = solve_layout(room, candidate, context, SolveLimits(time_limit_s=15, max_candidates=20))
    assert result.status == "verified", result.reason
    assert report_is_current(result.report, room, result.plan, context)
    assert result.plan.total_cents() <= context.budget_cents
    assert len(result.plan.items) == 6
    pin = next(pose for pose in result.plan.placements if pose.item == "item_chair")
    chair = next(item for item in result.plan.items if item.id == "item_chair")
    context.pinned_placements = [pin]
    context.pinned_product_ids = {chair.id: chair.product_id}
    omitted = result.plan.model_copy(deep=True)
    omitted.items = [item for item in omitted.items if item.id != chair.id]
    omitted.placements = [pose for pose in omitted.placements if pose.item != chair.id]
    omitted.delivery = quote_delivery(omitted, context)
    rejected = verify_plan(room, omitted, context)
    assert not rejected.passed
    assert any(issue.code == "PIN_CHANGED" for issue in rejected.input_issues)


@pytest.mark.parametrize("budget", [0, 100])
def test_retrieval_cannot_authorise_an_over_budget_plan(budget: int) -> None:
    room, candidate, context = make_real_candidate()
    candidate.budget_cents = context.budget_cents = budget
    result = solve_layout(room, candidate, context, SolveLimits(time_limit_s=5, max_candidates=5))
    assert result.status != "verified" and result.plan is None


def test_committed_example_matches_source_facts_and_fresh_independent_checks() -> None:
    artifact = json.loads((DATA / "picks-rag-flow-example.json").read_bytes())
    catalogue, _, _, _, _ = load_real_inputs()
    room = Room.model_validate(artifact["room"])
    context = VerificationContext.model_validate(artifact["context"])
    result = SolveResult.model_validate(artifact["result"])
    checked = validate_catalogue(
        catalogue,
        postal_code="80331",
        as_of=datetime.fromisoformat(artifact["recorded_at"]),
        fulfilment_mode="self_transport",
        pickup_store_id="ikea_de_066",
        bed_access_profile="single_left",
    )
    assert context.catalogue_snapshot == checked.snapshot_id
    current = {
        assessment.product_id: assessment.snapshot
        for assessment in checked.assessments
        if assessment.eligible
    }
    assert all(snapshot == current[product_id] for product_id, snapshot in context.products.items())
    assert result.status == "verified" and result.plan.total_cents() == 30494
    assert report_is_current(result.report, room, result.plan, context)
    assert verify_plan(room, result.plan, context).passed
