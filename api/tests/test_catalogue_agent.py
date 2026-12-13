"""The real catalogue joins the existing agent interface without changing fit authority."""

from datetime import timedelta

import pytest
from test_catalogue_rag_flow import load_real_inputs
from test_catalogue_recommendations import _setup

from roomcraft_api.agent_tools import CatalogQuery, ToolDispatcher, TurnState
from roomcraft_api.catalogue_agent import AgentCatalogueSearch
from roomcraft_api.embedding_provider import EmbeddingFailure
from roomcraft_schema import CatalogueFile, CatalogueRecommendationRequest, ProductFeedback
from roomcraft_schema.intake import WishProfile


def real_search(**kwargs: object) -> AgentCatalogueSearch:
    _, media, recommender, queries, as_of = load_real_inputs()
    request = CatalogueRecommendationRequest(
        catalogue_snapshot=media.catalogue_snapshot,
        preference_revision=0,
        query=queries["scandinavian"],
    )
    return AgentCatalogueSearch(
        recommender,
        request,
        embed_query=lambda text: queries[text],
        postal_code="80331",
        fulfilment_mode="self_transport",
        pickup_store_id="ikea_de_066",
        now=lambda: as_of,
        **kwargs,
    )


def test_real_exact_variants_and_complete_costs_reach_agent() -> None:
    search = real_search()
    dispatcher = ToolDispatcher(TurnState(), search=search)
    result = dispatcher.dispatch(
        "search_catalog", {"category": "bed", "style": "scandinavian", "limit": 20}
    )
    assert result["status"] == "ok"
    neid = next(hit for hit in result["results"] if hit["product_id"] == "ikea_40395245")
    assert neid["variant_id"] == "40395245" and neid["price_cents"] == 13500
    assert neid["delivery_fee_cents"] == 0
    assert neid["configuration_note"] and neid["size_cm"]
    assert search.last_result.requires_plan_verification
    assert all(hit.photo_status == "rights_unconfirmed" for hit in search.last_result.hits)


def test_aliases_and_live_categories_preserve_unsupported_needs() -> None:
    search = real_search()
    assert search(CatalogQuery("lighting", "scandinavian", 2))
    assert all(
        hit.category == "floor_lamp"
        for hit in search(CatalogQuery("floor lamp", "scandinavian", 2))
    )
    terms = search.terms_for(WishProfile(must_haves=["wardrobe", "shelving", "lighting"]))
    assert terms.categories == ["floor_lamp"]
    assert terms.unsupported_categories == ["wardrobe", "shelving"]
    assert terms.alternative_categories == {"wardrobe": ["clothes_rail"]}
    assert search(CatalogQuery("wardrobe", "scandinavian", 2)) == []
    assert search.last_result.unsupported_categories == ["wardrobe"]


def test_feedback_and_filters_use_shared_path_once(catalogue: CatalogueFile) -> None:
    from catalogue_fixtures import NOW

    recommender, request = _setup(catalogue)
    request.feedback = [
        ProductFeedback(product_id="test_product", variant_id="test_product", vote="like"),
        ProductFeedback(product_id="dark_item", variant_id="dark_item", vote="pass"),
    ]
    calls = []

    def embed(text: str):
        calls.append(text)
        return request.query

    search = AgentCatalogueSearch(
        recommender, request, embed_query=embed, postal_code="80331", now=lambda: NOW
    )
    query = CatalogQuery("storage", "modern", 2, exclude_product_ids=("dark_item",))
    hits = search(query)
    assert [hit.product_id for hit in hits] == ["test_product", "warm_item"]
    assert all(hit.delivery_fee_cents is None for hit in hits)
    # Repeated retrieval does not amplify the Like or pay for the same text again.
    before = search.last_result
    assert search(query) == hits and search.last_result == before
    assert calls == ["modern"]
    copied = search.last_result
    copied.hits.clear()
    assert len(search.last_result.hits) == 2


def test_invalid_snapshot_fails_before_provider(catalogue: CatalogueFile) -> None:
    from catalogue_fixtures import NOW

    recommender, request = _setup(catalogue)
    request.catalogue_snapshot = "sha256:" + "0" * 64
    calls = []
    search = AgentCatalogueSearch(
        recommender,
        request,
        embed_query=lambda text: calls.append(text),
        postal_code="80331",
        now=lambda: NOW,
    )
    with pytest.raises(ValueError, match="another catalogue snapshot"):
        search(CatalogQuery("storage", "modern", 2))
    assert calls == []
    with pytest.raises(LookupError):
        _ = search.last_result


def test_failed_provider_cannot_reuse_previous_result(catalogue: CatalogueFile) -> None:
    from catalogue_fixtures import NOW

    recommender, request = _setup(catalogue)

    def embed(text: str):
        if text == "fail":
            raise EmbeddingFailure("DEADLINE_OR_UNAVAILABLE")
        return request.query

    search = AgentCatalogueSearch(
        recommender, request, embed_query=embed, postal_code="80331", now=lambda: NOW
    )
    assert search(CatalogQuery("storage", "modern", 2))
    with pytest.raises(EmbeddingFailure):
        search(CatalogQuery("storage", "fail", 2))
    with pytest.raises(LookupError):
        _ = search.last_result


def test_expiry_during_embedding_rechecks_sources(catalogue: CatalogueFile) -> None:
    from catalogue_fixtures import NOW

    recommender, request = _setup(catalogue)
    clock = [NOW]

    def embed(_: str):
        clock[0] += timedelta(days=365)
        return request.query

    search = AgentCatalogueSearch(
        recommender, request, embed_query=embed, postal_code="80331", now=lambda: clock[0]
    )
    assert search(CatalogQuery("storage", "modern", 2)) == []
    assert search.last_result.status == "empty" and search.last_result.excluded


def test_query_cannot_broaden_category_or_relax_caller_exclusion(catalogue: CatalogueFile) -> None:
    from catalogue_fixtures import NOW

    recommender, request = _setup(catalogue)
    request.categories = ["storage"]
    request.exclude_product_ids = ["test_product"]
    search = AgentCatalogueSearch(
        recommender,
        request,
        embed_query=lambda _: request.query,
        postal_code="80331",
        now=lambda: NOW,
    )
    assert "test_product" not in [
        hit.product_id for hit in search(CatalogQuery("storage", "modern", 2))
    ]
    with pytest.raises(ValueError, match="cannot broaden"):
        search(CatalogQuery("bed", "modern", 2))
    dispatcher = ToolDispatcher(TurnState(), search=search)
    rejected = dispatcher.dispatch("search_catalog", {"category": "bed", "style": "modern"})
    assert rejected["status"] == "rejected" and rejected["reason"] == "invalid_catalogue_query"


def test_incompatible_embedding_is_rejected(catalogue: CatalogueFile) -> None:
    from catalogue_fixtures import NOW

    recommender, request = _setup(catalogue)
    vector = request.query.model_copy(deep=True)
    vector.space.model_revision = "wrong"
    search = AgentCatalogueSearch(
        recommender, request, embed_query=lambda _: vector, postal_code="80331", now=lambda: NOW
    )
    with pytest.raises(ValueError, match="exact current"):
        search(CatalogQuery("storage", "modern", 2))
    dispatcher = ToolDispatcher(TurnState(), search=search)
    result = dispatcher.dispatch("search_catalog", {"category": "storage", "style": "modern"})
    assert result["reason"] == "catalogue_unavailable"


@pytest.mark.parametrize("code", ["PLAN_API_SPEND_LIMIT", "SPEND_LIMIT", "DEADLINE"])
def test_embedding_failure_reaches_orchestrator_without_agent_retry(code: str) -> None:
    failure = EmbeddingFailure(code)

    def unavailable(_: CatalogQuery) -> list:
        raise failure

    dispatcher = ToolDispatcher(TurnState(), search=unavailable)
    with pytest.raises(EmbeddingFailure) as raised:
        dispatcher.dispatch("search_catalog", {"category": "desk", "style": "modern"})
    assert raised.value is failure
    assert dispatcher.state.seen_product_ids == set()
