"""Offline integration regressions across the real planning HTTP/service boundary."""

from __future__ import annotations

from decimal import Decimal
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from google.genai import types
from pydantic import SecretStr
from test_catalogue_rag_flow import load_real_inputs, make_real_candidate
from test_orchestrator import LedgerModel, proposal
from test_planning_routes import body
from test_planning_service import SETTINGS, FakeProducer, request, runtime

from roomcraft_api.api_cost import PlanCostLedger
from roomcraft_api.config import get_settings
from roomcraft_api.main import app
from roomcraft_api.planning_routes import get_catalogue, get_clock, get_producer_factory
from roomcraft_api.planning_service import PreviousPlan, run_planning
from roomcraft_schema import ProductFeedback
from roomcraft_schema.intake import WishProfile
from roomcraft_schema.plan import ItemPlacement

# End-to-end planning flow (real catalogue + solver); deselect with -m 'not slow'.
pytestmark = pytest.mark.slow


@pytest.mark.parametrize(
    "failure", ["unsupported", "owned", "feedback_id", "feedback_variant", "pin_pass"]
)
def test_known_invalid_input_never_constructs_a_producer(
    failure: str, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level("INFO", logger="roomcraft_api.orchestrator")
    data, products = request()
    if failure == "unsupported":
        data.profile = WishProfile(must_haves=["wardrobe"])
        reason, status = "unsupported_must_have", "user_action_required"
    elif failure == "owned":
        data.owned_item_categories = {"not_measured": "bed"}
        reason, status = "owned_item_not_retained", "invalid_input"
    elif failure.startswith("feedback"):
        data.feedback = [
            ProductFeedback(
                product_id="ghost" if failure == "feedback_id" else "ikea_00457235",
                variant_id="wrong",
                vote="like",
            )
        ]
        # #56 refuses unknown products/variants first, before catalogue validation.
        reason, status = "unknown_feedback_product", "invalid_input"
    else:
        _, old, _ = make_real_candidate()
        item = old.items[0]
        old.placements = [ItemPlacement(item=item.id, x_cm=0, y_cm=0, rotation=0)]
        data.previous = PreviousPlan(old, frozenset({item.id}))
        product = next(p for p in runtime().catalogue.products if p.id == item.product_id)
        data.feedback = [
            ProductFeedback(product_id=product.id, variant_id=product.variant_id, vote="pass")
        ]
        reason, status = "pin_pass_conflict", "user_action_required"
    calls = []

    def forbidden(settings: object, ledger: object, **_: object) -> FakeProducer:
        calls.append(True)
        raise AssertionError("producer must not be constructed for known invalid input")

    model = LedgerModel(proposal(products), refuse_after=99)
    _, _, _, _, as_of = load_real_inputs()
    ledger = PlanCostLedger(Decimal("1"))
    result = run_planning(
        data,
        model,
        runtime=runtime(),
        settings=SETTINGS,
        ledger=ledger,
        producer_factory=forbidden,
        now=lambda: as_of,
    )
    assert (result.outcome.reason, result.outcome.status) == (reason, status)
    assert result.outcome.plan is None and result.outcome.rejection
    assert calls == [] and model.histories == [] and ledger.accounted_eur == 0
    assert "planning status=" in caplog.text and f"input_rejection={reason}" in caplog.text


@pytest.mark.parametrize("unavailable", [False, True])
def test_default_http_dependency_constructs_cold_client_and_closes_it(
    monkeypatch: pytest.MonkeyPatch,
    unavailable: bool,
) -> None:
    """No get_plan_client override: exercise the production dependency and lazy SDK client."""
    _, products = request()
    _, _, _, queries, as_of = load_real_inputs()
    model = LedgerModel(proposal(products), refuse_after=99)
    created, closed = [], []

    def generate(**kwargs: object) -> object:
        if unavailable:
            raise TimeoutError()
        response = model.generate(
            kwargs["contents"], purpose="agent", config=kwargs["config"]
        ).response
        for candidate in response.candidates:
            candidate.finish_reason = types.FinishReason.STOP
        return response

    def sdk_client(**kwargs: object) -> object:
        created.append(kwargs)
        models = SimpleNamespace(generate_content=generate)
        return SimpleNamespace(models=models, close=lambda: closed.append(True))

    monkeypatch.setattr("roomcraft_api.llm_client.genai.Client", sdk_client)
    settings = SETTINGS.model_copy(
        update={
            "gemini_api_key": SecretStr("offline-key"),
            "llm_attempt_reserve_eur": Decimal("0.04"),
            "api_usd_to_eur": Decimal("1"),
        }
    )
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_catalogue] = runtime
    app.dependency_overrides[get_clock] = lambda: lambda: as_of
    app.dependency_overrides[get_producer_factory] = lambda: (
        lambda s, ledger, deadline=None: FakeProducer(queries)
    )
    try:
        with TestClient(app) as http:
            reply = http.post("/api/plans", json=body())
            assert reply.status_code == 200, reply.text
            assert reply.json()["status"] == ("agent_unavailable" if unavailable else "verified"), (
                reply.json()
            )
            assert len(created) == 1 and closed == []
        assert closed == [True]
    finally:
        app.dependency_overrides.clear()


@pytest.mark.parametrize("profile", [False, True])
def test_default_query_producer_uses_runtime_space_and_recipe(
    profile: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    from roomcraft_api.embedding_profiles import PROFILE_RECIPE_ID
    from roomcraft_api.planning_service import gemini_producer

    space = runtime().recommender.embedding_space
    if profile:
        space.recipe_id = PROFILE_RECIPE_ID
    space.dimensions = 1536
    closed, constructions = [], []

    def sdk_client(**kwargs: object) -> object:
        constructions.append(kwargs)
        return SimpleNamespace(
            models=SimpleNamespace(
                get=lambda **kw: SimpleNamespace(
                    version=space.model_revision,
                    name="models/" + space.model,
                    supported_actions=["embedContent"],
                )
            ),
            close=lambda: closed.append(True),
        )

    monkeypatch.setattr("roomcraft_api.embedding_provider.genai.Client", sdk_client)
    settings = SETTINGS.model_copy(
        update={
            "gemini_api_key": SecretStr("offline"),
            "embedding_model": "wrong_alias",
            "embedding_dimensions": 768,
        }
    )
    with gemini_producer(settings, PlanCostLedger(Decimal("1")), space=space) as producer:
        assert producer.space == space
    assert len(constructions) == 1 and closed == [True]
    assert settings.embedding_model == "wrong_alias" and settings.embedding_dimensions == 768


def test_runtime_embedding_space_accessor_is_defensive() -> None:
    recommender = runtime().recommender
    original = recommender.embedding_space
    exposed = recommender.embedding_space
    exposed.dimensions = 1
    assert recommender.embedding_space == original


def test_unverified_previous_pin_position_cannot_release_a_plan() -> None:
    """Stateless previous positions are user constraints, not earlier acceptance proof."""
    data, products = request()
    _, old, _ = make_real_candidate()
    old.placements = [ItemPlacement(item=old.items[0].id, x_cm=9000, y_cm=9000, rotation=0)]
    assert old.verification is None
    data.previous = PreviousPlan(old, frozenset({old.items[0].id}))
    _, _, _, queries, as_of = load_real_inputs()
    result = run_planning(
        data,
        LedgerModel([*proposal(products, search=False), []], refuse_after=99),
        runtime=runtime(),
        settings=SETTINGS,
        producer_factory=lambda s, ledger, deadline=None: FakeProducer(queries),
        now=lambda: as_of,
    )
    assert result.outcome.status == "not_verified" and result.outcome.plan is None
    assert result.outcome.recovery and result.outcome.recovery.attempts


def test_expired_previous_product_stops_before_producer_construction() -> None:
    from datetime import timedelta

    data, products = request()
    _, old, _ = make_real_candidate()
    old.placements = [ItemPlacement(item=old.items[0].id, x_cm=0, y_cm=0, rotation=0)]
    data.previous = PreviousPlan(old, frozenset({old.items[0].id}))
    _, _, _, _, as_of = load_real_inputs()
    calls = []

    def forbidden(s: object, ledger: object, **_: object) -> FakeProducer:
        calls.append(True)
        raise AssertionError("expired pinned product must not construct a producer")

    result = run_planning(
        data,
        LedgerModel(proposal(products), refuse_after=0),
        runtime=runtime(),
        settings=SETTINGS,
        producer_factory=forbidden,
        now=lambda: as_of + timedelta(days=90),
    )
    assert (result.outcome.status, result.outcome.reason) == (
        "user_action_required",
        "pinned_product_unavailable",
    )
    assert result.outcome.plan is None and calls == []


def test_previous_pin_cannot_reuse_a_retained_owned_item_id() -> None:
    from roomcraft_schema import OwnedItem

    data, products = request()
    _, old, _ = make_real_candidate()
    pin = old.items[0]
    old.placements = [ItemPlacement(item=pin.id, x_cm=0, y_cm=0, rotation=0)]
    data.previous = PreviousPlan(old, frozenset({pin.id}))
    data.room.owned_items = [
        OwnedItem(id=pin.id, label="My bed", w_cm=90, d_cm=200, height_cm=40, mode="place_anywhere")
    ]
    data.owned_access_sides = {pin.id: ["front"]}
    data.owned_item_categories = {pin.id: "bed"}
    calls = []

    def forbidden(s: object, ledger: object, **_: object) -> FakeProducer:
        calls.append(True)
        raise AssertionError("conflicting item IDs must not construct a producer")

    _, _, _, _, as_of = load_real_inputs()
    result = run_planning(
        data,
        LedgerModel(proposal(products), refuse_after=0),
        runtime=runtime(),
        settings=SETTINGS,
        producer_factory=forbidden,
        now=lambda: as_of,
    )
    assert (result.outcome.status, result.outcome.reason) == (
        "invalid_input",
        "pinned_owned_id_conflict",
    )
    assert result.outcome.plan is None and calls == []
