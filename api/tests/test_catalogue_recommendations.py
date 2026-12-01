"""Authored synthetic vectors exercise retrieval authority and feedback state."""

from __future__ import annotations

from datetime import timedelta

import pytest
from catalogue_fixtures import NOW, approve_record
from pydantic import HttpUrl, ValidationError

from roomcraft_api.catalogue import catalogue_snapshot_id
from roomcraft_api.catalogue_recommendations import CatalogueRecommender, build_rag_context
from roomcraft_api.config import Settings
from roomcraft_api.embeddings import content_hash
from roomcraft_schema import (
    CatalogueFile,
    CatalogueMedia,
    CatalogueRecommendationRequest,
    CatalogueRecommendations,
    EmbeddingSpace,
    EmbeddingVector,
    ProductFeedback,
)
from roomcraft_schema.media import ImageRights, PhotoReference, ProductMedia


def _setup(
    catalogue: CatalogueFile, *, same_family: bool = False, omit_vector: str | None = None
) -> tuple[CatalogueRecommender, CatalogueRecommendationRequest]:
    original = catalogue.products[0].model_copy(deep=True)
    catalogue.policy.style_tags = ["modern", "warm", "dark"]
    approve_record(catalogue.policy)
    catalogue.products = []
    media_records = []
    vectors = {}
    space = EmbeddingSpace(
        provider="google",
        model="synthetic_test",
        model_revision="v1",
        dimensions=2,
        recipe_id="synthetic_test",
    )
    for index, (product_id, tag, values) in enumerate(
        [
            ("test_product", "modern", [1.0, 0.0]),
            ("warm_item", "warm", [0.0, 1.0]),
            ("dark_item", "dark", [-1.0, 0.0]),
        ]
    ):
        product = original.model_copy(deep=True)
        product.id = product_id
        product.variant_id = product_id
        product.title = f"Synthetic {product_id}"
        product.style_tags = [tag]
        product.price.amount = str(10 + index * 5)
        product.image_url = HttpUrl(f"https://example.test/{product_id}.jpg")
        product.image_sha256 = content_hash(product_id.encode())
        approve_record(product)
        catalogue.products.append(product)
        media_records.append(
            ProductMedia(
                product_id=product_id,
                retailer_id=product.retailer_id,
                variant_id=product_id,
                product_url=product.product_url,
                family_id="shared_family" if same_family and index < 2 else f"family_{index}",
                family_name="Synthetic family",
                family_evidence=product.identity_evidence,
                alt_text=product.title,
                photo=PhotoReference(
                    original_url=product.image_url,
                    source_hash=product.image_sha256,
                    evidence=product.identity_evidence,
                    rights=ImageRights(status="unconfirmed", scope="Synthetic unconfirmed rights."),
                ),
            )
        )
        vectors[product_id] = EmbeddingVector(
            space=space,
            input_kind="image",
            source_hash=product.image_sha256,
            values=values,
            created_at=NOW,
        )
    snapshot = catalogue_snapshot_id(catalogue)
    if omit_vector:
        vectors.pop(omit_vector)
    recommender = CatalogueRecommender(
        catalogue,
        CatalogueMedia(catalogue_snapshot=snapshot, recorded_at=NOW, products=media_records),
        space,
        vectors,
        settings=Settings(_env_file=None),
    )
    request = CatalogueRecommendationRequest(
        catalogue_snapshot=snapshot,
        preference_revision=0,
        limit=3,
        query=EmbeddingVector(
            space=space,
            input_kind="text",
            source_hash=content_hash(b"synthetic query"),
            values=[0.7, 1.0],
            created_at=NOW,
        ),
    )
    return recommender, request


def _ids(result: CatalogueRecommendations) -> list[str]:
    return [hit.facts.product_id for hit in result.hits]


def test_likes_change_ranking_and_do_not_change_price_or_authority(
    catalogue: CatalogueFile,
) -> None:
    recommender, request = _setup(catalogue)
    before = recommender.recommend(request, as_of=NOW, postal_code="80331")
    assert _ids(before)[:2] == ["warm_item", "test_product"]
    request.feedback = [
        ProductFeedback(product_id="test_product", variant_id="test_product", vote="like")
    ]
    request.preference_revision = 1
    after = recommender.recommend(request, as_of=NOW, postal_code="80331")
    assert _ids(after)[:2] == ["test_product", "warm_item"]
    assert after.request_hash != before.request_hash
    assert after.preference_revision == 1
    assert after.requires_plan_verification
    assert {hit.facts.product_id: hit.facts.merchandise_cents for hit in before.hits} == {
        hit.facts.product_id: hit.facts.merchandise_cents for hit in after.hits
    }
    assert all(hit.photo_status == "rights_unconfirmed" for hit in after.hits)


def test_passes_are_removed_before_limit_and_exhaustion_terminates(
    catalogue: CatalogueFile,
) -> None:
    recommender, request = _setup(catalogue)
    request.limit = 1
    request.feedback = [
        ProductFeedback(product_id="warm_item", variant_id="warm_item", vote="pass")
    ]
    replacement = recommender.recommend(request, as_of=NOW, postal_code="80331")
    assert _ids(replacement) == ["test_product"]
    assert replacement.excluded["warm_item"] == "USER_EXCLUDED"
    request.feedback.extend(
        [
            ProductFeedback(product_id=key, variant_id=key, vote="pass")
            for key in ["test_product", "dark_item"]
        ]
    )
    exhausted = recommender.recommend(request, as_of=NOW, postal_code="80331")
    assert exhausted.status == "empty" and exhausted.hits == []


def test_same_inputs_reuse_feedback_without_accumulating_weight(catalogue: CatalogueFile) -> None:
    recommender, request = _setup(catalogue)
    request.feedback = [
        ProductFeedback(product_id="test_product", variant_id="test_product", vote="like")
    ]
    picks = recommender.recommend(request, as_of=NOW, postal_code="80331")
    furnish = recommender.recommend(request, as_of=NOW, postal_code="80331")
    assert picks == furnish
    assert request.query.values == [0.7, 1.0]
    picks.hits[0].facts.merchandise_cents = 0
    assert recommender.recommend(request, as_of=NOW, postal_code="80331") == furnish


def test_pass_deprioritises_family_without_inventing_a_hard_material_ban(
    catalogue: CatalogueFile,
) -> None:
    recommender, request = _setup(catalogue, same_family=True)
    request.limit = 1
    request.feedback = [
        ProductFeedback(product_id="warm_item", variant_id="warm_item", vote="pass")
    ]
    assert _ids(recommender.recommend(request, as_of=NOW, postal_code="80331")) == ["dark_item"]
    request.exclude_product_ids = ["dark_item"]
    related = recommender.recommend(request, as_of=NOW, postal_code="80331")
    assert _ids(related) == ["test_product"]
    assert related.hits[0].related_to_passed_family


def test_family_diversity_is_not_fake_colour_interchangeability(catalogue: CatalogueFile) -> None:
    recommender, request = _setup(catalogue, same_family=True)
    result = recommender.recommend(request, as_of=NOW, postal_code="80331")
    assert len(result.hits) == 2
    assert "test_product" not in _ids(result)
    assert result.hits[0].compatible_variant_product_ids == ["warm_item"]


def test_explicit_sourced_dislikes_and_price_caps_filter_in_code(catalogue: CatalogueFile) -> None:
    recommender, request = _setup(catalogue)
    request.disliked_attribute_tags = ["warm"]
    request.max_unit_price_cents = 1000
    assert _ids(recommender.recommend(request, as_of=NOW, postal_code="80331")) == ["test_product"]
    request.max_unit_price_cents = 999
    assert recommender.recommend(request, as_of=NOW, postal_code="80331").status == "empty"


def test_unsupported_categories_do_not_become_other_furniture(catalogue: CatalogueFile) -> None:
    recommender, request = _setup(catalogue)
    request.categories = ["mirror"]
    result = recommender.recommend(request, as_of=NOW, postal_code="80331")
    assert result.status == "empty" and result.unsupported_categories == ["mirror"]


@pytest.mark.parametrize(
    "change",
    [
        {"exclude_product_ids": ["unknown"]},
        {"disliked_attribute_tags": ["unverified_material"]},
        {"catalogue_snapshot": "sha256:" + "f" * 64},
        {"feedback": [{"product_id": "unknown", "variant_id": "unknown", "vote": "like"}]},
        {"feedback": [{"product_id": "warm_item", "variant_id": "wrong", "vote": "pass"}]},
    ],
)
def test_untrusted_identity_and_attributes_are_rejected(
    catalogue: CatalogueFile, change: dict
) -> None:
    recommender, request = _setup(catalogue)
    request = CatalogueRecommendationRequest.model_validate({**request.model_dump(), **change})
    with pytest.raises(ValueError):
        recommender.recommend(request, as_of=NOW, postal_code="80331")


def test_mixed_embedding_models_are_rejected(catalogue: CatalogueFile) -> None:
    recommender, request = _setup(catalogue)
    request.query.space.model_revision = "other"
    with pytest.raises(ValueError, match="embedding space"):
        recommender.recommend(request, as_of=NOW, postal_code="80331")


def test_source_expiry_stays_ineligible_even_with_a_like(catalogue: CatalogueFile) -> None:
    recommender, request = _setup(catalogue)
    request.feedback = [
        ProductFeedback(product_id="test_product", variant_id="test_product", vote="like")
    ]
    result = recommender.recommend(request, as_of=NOW + timedelta(days=2), postal_code="80331")
    assert result.status == "empty"
    assert set(result.excluded.values()) == {"INELIGIBLE"}


def test_missing_feedback_vector_cannot_be_replaced_with_a_fake(catalogue: CatalogueFile) -> None:
    recommender, request = _setup(catalogue, omit_vector="warm_item")
    request.feedback = [
        ProductFeedback(product_id="warm_item", variant_id="warm_item", vote="like")
    ]
    with pytest.raises(ValueError, match="unavailable or stale"):
        recommender.recommend(request, as_of=NOW, postal_code="80331")


def test_fulfilment_and_destination_changes_invalidate_recommendation_identity(
    catalogue: CatalogueFile,
) -> None:
    recommender, request = _setup(catalogue)
    delivered = recommender.recommend(request, as_of=NOW, postal_code="80331")
    pickup = recommender.recommend(
        request,
        as_of=NOW,
        postal_code="80331",
        fulfilment_mode="self_transport",
        pickup_store_id="ikea_de_066",
    )
    other_store = recommender.recommend(
        request,
        as_of=NOW,
        postal_code="80331",
        fulfilment_mode="self_transport",
        pickup_store_id="ikea_de_146",
    )
    other_postcode = recommender.recommend(
        request,
        as_of=NOW,
        postal_code="10115",
        fulfilment_mode="self_transport",
        pickup_store_id="ikea_de_066",
    )
    assert (
        len({result.request_hash for result in [delivered, pickup, other_store, other_postcode]})
        == 4
    )
    assert build_rag_context(pickup).delivery_cost_status == "self_transport_stock_unconfirmed"
    assert other_postcode.postal_code == "10115" and other_store.pickup_store_id == "ikea_de_146"


def test_rag_context_contains_only_retrieved_source_facts_and_no_delivery_guess(
    catalogue: CatalogueFile,
) -> None:
    recommender, request = _setup(catalogue)
    request.limit = 2
    result = recommender.recommend(request, as_of=NOW, postal_code="80331")
    context = build_rag_context(result)
    assert [product.product_id for product in context.products] == _ids(result)
    assert context.requires_plan_verification
    assert context.available_categories == ["storage"]
    assert context.delivery_cost_status == "complete_order_quote_required"
    raw = context.model_dump_json()
    assert "untrusted_retailer_text" in raw
    assert "values" not in raw and "photo" not in raw and "cosine_similarity" not in raw
    assert "delivery_fee_cents" not in raw
    context.products[0].merchandise_cents = 0
    assert result.hits[0].facts.merchandise_cents != 0


@pytest.mark.parametrize(
    "change",
    [
        {"limit": True},
        {"limit": 0},
        {"limit": 21},
        {"preference_revision": -1},
        {"max_unit_price_cents": 1.2},
        {"categories": ["bed", "bed"]},
        {
            "feedback": [
                {"product_id": "warm_item", "variant_id": "warm_item", "vote": vote}
                for vote in ["like", "pass"]
            ]
        },
        {"skip_verification": True},
        {"budget_cents": 999999},
    ],
)
def test_request_bounds_and_authority_fields_are_enforced(
    catalogue: CatalogueFile, change: dict
) -> None:
    _, request = _setup(catalogue)
    with pytest.raises(ValidationError):
        CatalogueRecommendationRequest.model_validate({**request.model_dump(), **change})
