"""Database → HTTP catalogue contracts; fake embedding calls are not model evidence."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import datetime, tzinfo

import pytest
from catalogue_fixtures import NOW, OBSERVED, approve_record
from fastapi import HTTPException
from fastapi.testclient import TestClient
from test_catalogue_bundle import bundle as bundle
from test_catalogue_store import Database
from test_catalogue_store import database as database

from roomcraft_api import catalogue_routes
from roomcraft_api.api_cost import PlanCostLedger
from roomcraft_api.catalogue import catalogue_snapshot_id, validate_catalogue
from roomcraft_api.catalogue_bundle import CatalogueBundleStore, RetrievalBundle
from roomcraft_api.config import Settings, get_settings
from roomcraft_api.embedding_profiles import PROFILE_RECIPE_ID, product_embedding_input
from roomcraft_api.embedding_provider import EmbeddingFailure
from roomcraft_api.main import app
from roomcraft_schema import CatalogueFile, CatalogueProductView, EmbeddingSpace, EmbeddingVector
from roomcraft_schema.media import PlanFinish, PlanFinishOverride

HttpFixture = tuple[TestClient, list[str], RetrievalBundle]


@pytest.fixture
def client(
    database: Database,
    catalogue: CatalogueFile,
    bundle: RetrievalBundle,
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[HttpFixture]:
    class FixtureClock(datetime):
        @classmethod
        def now(cls, tz: tzinfo | None = None) -> datetime:
            return NOW

    monkeypatch.setattr(catalogue_routes, "datetime", FixtureClock)
    with database.connect() as connection:
        CatalogueBundleStore(connection).import_bundle(
            catalogue, bundle, expected_current=None, expected_bundle=None
        )

    def load() -> catalogue_routes.CatalogueData:
        with database.connect() as connection:
            return CatalogueBundleStore(connection).current()

    calls = []

    def embed(text: str, ledger: PlanCostLedger) -> EmbeddingVector:
        calls.append(text)
        vector = next(iter(bundle.vectors.values())).model_copy(deep=True)
        vector.input_kind = "text"
        return vector

    app.dependency_overrides[catalogue_routes.get_current_catalogue] = load
    app.dependency_overrides[catalogue_routes.get_style_embedder] = lambda: embed
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None)
    try:
        with TestClient(app) as http:
            yield http, calls, bundle
    finally:
        app.dependency_overrides.clear()


def payload(bundle: RetrievalBundle) -> dict:
    return {
        "catalogue_snapshot": bundle.catalogue_snapshot,
        "preference_revision": 2,
        "style_text": "A modern wooden shelf",
        "budget_cents": 50000,
    }


def test_browse_reads_source_bound_facts_and_honest_photo_status(client: HttpFixture) -> None:
    http, calls, bundle = client
    response = http.get("/api/catalogue")
    assert response.status_code == 200
    result = response.json()
    assert result["bundle_id"] == bundle.id and result["products"]
    assert result["products"][0]["facts"]["product_id"] == "test_product"
    assert result["products"][0]["photo_status"] == "rights_unconfirmed"
    assert result["products"][0]["image_url"] is None
    assert result["products"][0]["planning_snapshot"]["front_clearance_cm"] == 6
    assert result["products"][0]["planning_snapshot"]["left_clearance_cm"] == 0
    assert calls == []


def test_plan_finish_round_trip_preserves_photos_facts_and_ranking_inputs(
    database: Database, catalogue: CatalogueFile, bundle: RetrievalBundle
) -> None:
    changed = bundle.model_copy(deep=True)
    record = changed.media.products[0]
    colours = PlanFinish(frame="#dec199", surface="#aaa59f")
    record.plan_finish = PlanFinishOverride(
        product_id=record.product_id, source_hash=record.photo.source_hash, colours=colours
    )
    with database.connect() as connection:
        store = CatalogueBundleStore(connection)
        first = store.import_bundle(catalogue, bundle, expected_current=None, expected_bundle=None)
        store.import_bundle(
            catalogue, changed, expected_current=bundle.catalogue_snapshot, expected_bundle=first
        )
    with database.connect() as connection:
        _, reloaded = CatalogueBundleStore(connection).current()
    assert reloaded.id != first
    assert reloaded.vectors == bundle.vectors
    validation = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    for mode in ("licensed_only", "classroom_demo"):
        before, after = (
            catalogue_routes.product_views(
                catalogue, data, validation, as_of=NOW, photo_display=mode
            )[0]
            for data in (bundle, reloaded)
        )
        assert before.plan_finish is None
        assert after == before.model_copy(update={"plan_finish": colours})
        assert (after.image_url is None) == (mode == "licensed_only")


def test_complete_product_view_uses_oldest_included_price_observation(
    catalogue: CatalogueFile, bundle: RetrievalBundle
) -> None:
    from test_catalogue_assembly import make_assembly

    image_hash = catalogue.products[0].image_sha256
    make_assembly(catalogue)
    product = catalogue.products[0]
    product.image_sha256 = image_hash
    product.price.evidence.observed_at = OBSERVED.replace(minute=1)
    approve_record(product)
    # Rebind only this synthetic fixture's media to its changed catalogue.
    bundle.catalogue_snapshot = catalogue_snapshot_id(catalogue)
    bundle.media.catalogue_snapshot = bundle.catalogue_snapshot
    validation = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    assert validation.assessments[0].eligible, validation.assessments[0].issues
    view = catalogue_routes.product_views(catalogue, bundle, validation, as_of=NOW)[0]
    assert view.facts.merchandise_cents == 4999 + 2 * 2000
    assert view.price_checked_at == OBSERVED
    assert view.planning_snapshot == validation.assessments[0].snapshot


def test_preview_snapshot_retains_validated_directional_clearances_only(
    catalogue: CatalogueFile, bundle: RetrievalBundle
) -> None:
    product = catalogue.products[0]
    product.clearance.other_sides_cm = {"left": 20, "back": 30, "right": 40}
    approve_record(product)
    bundle.media.catalogue_snapshot = catalogue_snapshot_id(catalogue)
    validation = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    view = catalogue_routes.product_views(catalogue, bundle, validation, as_of=NOW)[0]
    assert view.planning_snapshot == validation.assessments[0].snapshot
    assert view.planning_snapshot.model_dump(
        include={
            "front_clearance_cm",
            "left_clearance_cm",
            "back_clearance_cm",
            "right_clearance_cm",
        }
    ) == {
        "front_clearance_cm": 6,
        "left_clearance_cm": 20,
        "back_clearance_cm": 30,
        "right_clearance_cm": 40,
    }
    product.clearance.other_sides_cm.pop("left")
    approve_record(product)
    bundle.media.catalogue_snapshot = catalogue_snapshot_id(catalogue)
    missing = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    assert not missing.assessments[0].eligible
    assert catalogue_routes.product_views(catalogue, bundle, missing, as_of=NOW) == []


@pytest.mark.parametrize("field", ["w_cm", "d_cm", "height_cm", "price_cents"])
def test_preview_snapshot_rejects_forged_product_facts(
    catalogue: CatalogueFile, bundle: RetrievalBundle, field: str
) -> None:
    validation = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    raw = catalogue_routes.product_views(catalogue, bundle, validation, as_of=NOW)[0].model_dump()
    raw["planning_snapshot"][field] += 1
    with pytest.raises(ValueError, match="exact displayed product facts"):
        CatalogueProductView.model_validate(raw)


def test_preview_snapshot_rejects_another_assembly_base(
    catalogue: CatalogueFile, bundle: RetrievalBundle
) -> None:
    from test_catalogue_assembly import make_assembly

    image_hash = catalogue.products[0].image_sha256
    make_assembly(catalogue)
    catalogue.products[0].image_sha256 = image_hash
    approve_record(catalogue.products[0])
    bundle.media.catalogue_snapshot = catalogue_snapshot_id(catalogue)
    validation = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    raw = catalogue_routes.product_views(catalogue, bundle, validation, as_of=NOW)[0].model_dump()
    raw["planning_snapshot"]["purchase_lines"][0]["product_id"] = "other_product"
    with pytest.raises(ValueError, match="exact base product"):
        CatalogueProductView.model_validate(raw)


def test_style_request_reuses_real_catalogue_contract_without_numeric_authority(
    client: HttpFixture,
) -> None:
    http, calls, bundle = client
    response = http.post("/api/catalogue/recommendations", json=payload(bundle))
    assert response.status_code == 200
    result = response.json()
    assert result["ranking"]["preference_revision"] == 2
    assert result["ranking"]["requires_plan_verification"] is True
    assert result["products"][0]["facts"]["product_id"] == "test_product"
    assert calls == ["A modern wooden shelf"]
    assert "plan" not in result


def test_browse_rejects_invalid_destination_without_model_calls(client: HttpFixture) -> None:
    http, calls, _ = client
    assert http.get("/api/catalogue?postal_code=Munich").status_code == 422
    assert calls == []


def test_model_space_mismatch_stops_before_any_provider_request(
    client: HttpFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    http, _, bundle = client
    app.dependency_overrides.pop(catalogue_routes.get_style_embedder)

    def unexpected(*args: object, **kwargs: object) -> None:
        raise AssertionError("wrong-space query must never construct a provider")

    monkeypatch.setattr(catalogue_routes, "make_embedding_producer", unexpected)
    response = http.post("/api/catalogue/recommendations", json=payload(bundle))
    assert response.status_code == 503
    assert "configuration" in response.json()["detail"]


def test_query_producer_uses_the_current_profile_bundle_recipe(
    client: HttpFixture, catalogue: CatalogueFile, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Valid sourced fixture records plus invented vectors test HTTP wiring, not model quality.
    http, _, legacy = client
    settings = Settings(_env_file=None)
    space = EmbeddingSpace(
        provider="google",
        model=settings.embedding_model,
        model_revision=settings.embedding_model_revision,
        dimensions=settings.embedding_dimensions,
        recipe_id=PROFILE_RECIPE_ID,
    )
    vectors = {
        product.id: EmbeddingVector(
            space=space,
            input_kind="image_text",
            source_hash=(
                provenance := product_embedding_input(product, legacy.media.products[0])
            ).source_hash,
            product_input=provenance,
            values=[1.0] * space.dimensions,
            created_at=NOW,
        )
        for product in catalogue.products
    }
    bundle = RetrievalBundle(
        catalogue_snapshot=legacy.catalogue_snapshot,
        media=legacy.media,
        space=space,
        vectors=vectors,
    )
    bundle.validate_against(catalogue)
    recipes = []

    class FixtureProducer:
        def __init__(self, *args: object, recipe_id: str, **kwargs: object) -> None:
            recipes.append(recipe_id)

        def __enter__(self) -> FixtureProducer:
            return self

        def __exit__(self, *args: object) -> None:
            pass

        def embed_text(self, text: str) -> EmbeddingVector:
            return EmbeddingVector(
                space=space,
                input_kind="text",
                source_hash="sha256:" + "a" * 64,
                values=[1.0] * space.dimensions,
                created_at=NOW,
            )

    app.dependency_overrides[catalogue_routes.get_current_catalogue] = lambda: (catalogue, bundle)
    app.dependency_overrides.pop(catalogue_routes.get_style_embedder)
    monkeypatch.setattr("roomcraft_api.embedding_provider.GeminiEmbeddingProducer", FixtureProducer)
    response = http.post("/api/catalogue/recommendations", json=payload(bundle))
    assert response.status_code == 200
    assert response.json()["ranking"]["space"]["recipe_id"] == PROFILE_RECIPE_ID
    assert recipes == [PROFILE_RECIPE_ID]


@pytest.mark.parametrize("field,value", [("query", {}), ("price_cents", 1), ("verified", True)])
def test_public_requests_cannot_supply_vectors_prices_or_verification(
    client: HttpFixture, field: str, value: object
) -> None:
    http, calls, bundle = client
    request = {**payload(bundle), field: value}
    assert http.post("/api/catalogue/recommendations", json=request).status_code == 422
    assert calls == []


def test_stale_snapshot_stops_before_embedding(client: HttpFixture) -> None:
    http, calls, bundle = client
    request = payload(bundle)
    request["catalogue_snapshot"] = "sha256:" + "0" * 64
    assert http.post("/api/catalogue/recommendations", json=request).status_code == 409
    assert calls == []


def test_unknown_feedback_stops_before_embedding(client: HttpFixture) -> None:
    http, calls, bundle = client
    request = payload(bundle)
    request["feedback"] = [{"product_id": "unknown", "variant_id": "unknown", "vote": "like"}]
    assert http.post("/api/catalogue/recommendations", json=request).status_code == 422
    assert calls == []


@pytest.mark.parametrize(
    "code,status", [("PLAN_API_SPEND_LIMIT", 429), ("MISSING_CREDENTIAL", 503)]
)
def test_provider_failure_is_recoverable_without_fake_suggestions(
    client: HttpFixture, code: str, status: int
) -> None:
    http, _, bundle = client

    def fail(text: str, ledger: PlanCostLedger) -> EmbeddingVector:
        raise EmbeddingFailure(code)

    app.dependency_overrides[catalogue_routes.get_style_embedder] = lambda: fail
    response = http.post("/api/catalogue/recommendations", json=payload(bundle))
    assert response.status_code == status
    assert "ranking" not in response.json()


def test_current_pointer_and_defensive_copies_prevent_cached_stale_facts(
    database: Database,
    catalogue: CatalogueFile,
    bundle: RetrievalBundle,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class TestPool:
        def connection(self, *, timeout: int):
            return database.connect()

    monkeypatch.setattr(catalogue_routes, "get_pool", lambda: TestPool())
    catalogue_routes._immutable_catalogue.cache_clear()
    try:
        with database.connect() as connection:
            store = CatalogueBundleStore(connection)
            store.import_bundle(catalogue, bundle, expected_current=None, expected_bundle=None)
        _, first = catalogue_routes.get_current_catalogue()
        first.media.products[0].alt_text = "Caller mutation"
        assert (
            catalogue_routes.get_current_catalogue()[1].media.products[0].alt_text
            != "Caller mutation"
        )
        changed = bundle.model_copy(deep=True)
        changed.media.products[0].alt_text = "Updated source text"
        with database.connect() as connection:
            CatalogueBundleStore(connection).import_bundle(
                catalogue,
                changed,
                expected_current=bundle.catalogue_snapshot,
                expected_bundle=bundle.id,
            )
        assert (
            catalogue_routes.get_current_catalogue()[1].media.products[0].alt_text
            == "Updated source text"
        )
        altered = catalogue.model_copy(deep=True)
        altered.products[0].price.amount = "12.34"
        with database.connect() as connection:
            CatalogueBundleStore(connection).catalogues.import_catalogue(
                altered, expected_current=bundle.catalogue_snapshot
            )
        with pytest.raises(HTTPException) as error:
            catalogue_routes.get_current_catalogue()
        assert error.value.status_code == 503
    finally:
        catalogue_routes._immutable_catalogue.cache_clear()


def test_staging_and_switching_never_publish_an_alternative(
    database: Database,
    catalogue: CatalogueFile,
    bundle: RetrievalBundle,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from roomcraft_api.catalogue_store import CatalogueStoreError, ConcurrentCatalogueUpdate
    from roomcraft_api.planning_routes import get_catalogue

    class TestPool:
        def connection(self, *, timeout: int):
            return database.connect()

    monkeypatch.setattr(catalogue_routes, "get_pool", lambda: TestPool())
    cfg = Settings(_env_file=None, embedding_profile="bedrock-titan")
    monkeypatch.setattr(catalogue_routes, "get_settings", lambda: cfg)
    alternative = bundle.model_copy(deep=True)
    alternative.space = cfg.bedrock_embedding_space()
    for vector in alternative.vectors.values():
        vector.space = alternative.space
        vector.values = [1.0] * alternative.space.dimensions
    options = dict(expected_bundle=bundle.id, expected_space=alternative.space)
    catalogue_routes._immutable_catalogue.cache_clear()
    try:
        with database.connect() as connection:
            store = CatalogueBundleStore(connection)
            store.import_bundle(catalogue, bundle, expected_current=None, expected_bundle=None)
            with pytest.raises(CatalogueStoreError, match="REQUIRES_STAGING"):
                store.import_bundle(
                    catalogue,
                    alternative,
                    expected_current=bundle.catalogue_snapshot,
                    expected_bundle=bundle.id,
                )
            with pytest.raises(ConcurrentCatalogueUpdate):
                store.stage_bundle(
                    alternative, expected_bundle=alternative.id, expected_space=alternative.space
                )
            for change in ["vectors", "media"]:
                bad = alternative.model_copy(deep=True)
                if change == "media":
                    bad.media.products[0].alt_text = "Other photo metadata"
                else:
                    bad.vectors.clear()
                with pytest.raises(CatalogueStoreError, match="INCOMPATIBLE"):
                    store.stage_bundle(bad, **options)
            with pytest.raises(HTTPException) as missing:
                catalogue_routes.get_current_catalogue()
            assert missing.value.status_code == 503
            for _ in range(2):
                assert store.stage_bundle(alternative, **options) == alternative.id
            assert store.current() == (catalogue, bundle)
            assert (
                connection.execute("SELECT count(*) FROM catalogue_retrieval_bundles").fetchone()[0]
                == 2
            )
        cfg.titan_bundle_id = alternative.id
        selected = catalogue_routes.get_current_catalogue()
        assert selected == (catalogue, alternative)
        assert get_catalogue(selected, cfg).recommender.embedding_space == alternative.space
        cfg.embedding_profile = "bedrock-cohere"
        cfg.cohere_bundle_id = alternative.id
        with pytest.raises(HTTPException) as mismatch:
            catalogue_routes.get_current_catalogue()
        assert mismatch.value.status_code == 503
        cfg.embedding_profile = "gemini"
        assert catalogue_routes.get_current_catalogue() == (catalogue, bundle)
    finally:
        catalogue_routes._immutable_catalogue.cache_clear()
