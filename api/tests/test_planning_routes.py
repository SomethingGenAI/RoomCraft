"""POST /api/plans: the HTTP layer over run_planning. Scripted agent, fake embeddings, no API."""

from __future__ import annotations

from collections.abc import Iterator
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from test_catalogue_rag_flow import load_real_inputs, make_real_candidate
from test_orchestrator import WISH, LedgerModel, proposal
from test_planning_service import FakeProducer, runtime

from roomcraft_api.config import Settings, get_settings
from roomcraft_api.main import app
from roomcraft_api.planning_routes import (
    check_policy,
    get_catalogue,
    get_clock,
    get_plan_client,
    get_producer_factory,
)
from roomcraft_schema import PlanResponse

SETTINGS = Settings(
    _env_file=None,
    plan_time_limit_s=60,
    plan_max_candidates=20,
    llm_attempt_reserve_eur=Decimal("0.03"),
    api_usd_to_eur=Decimal("0.92"),
)


def body(**changes: object) -> dict[str, object]:
    room, _, context = make_real_candidate()
    data: dict[str, object] = {
        "room": room.model_dump(mode="json"),
        "profile": {"must_haves": ["bed", "desk"]},
        "wishes": [WISH],
        "style": "scandinavian",
        "budget_cents": 100000,
        "destination": {
            "postal_code": "80331",
            "fulfilment_mode": "self_transport",
            "pickup_store_id": "ikea_de_066",
            "bed_access_profile": "single_left",
        },
        "entrance_id": context.entrance_id,
        "feedback": [{"product_id": "ikea_00457235", "variant_id": "00457235", "vote": "like"}],
    }
    data.update(changes)
    return data


@pytest.fixture
def client() -> Iterator[tuple[TestClient, LedgerModel]]:
    _, original, _ = make_real_candidate()
    _, _, _, queries, as_of = load_real_inputs()
    products = [i.product_id for i in original.items]  # type: ignore[union-attr]
    model = LedgerModel(proposal(products), refuse_after=99)
    app.dependency_overrides[get_settings] = lambda: SETTINGS
    app.dependency_overrides[get_plan_client] = lambda: model
    app.dependency_overrides[get_catalogue] = runtime
    app.dependency_overrides[get_producer_factory] = lambda: lambda s, ledger: FakeProducer(queries)
    app.dependency_overrides[get_clock] = lambda: lambda: as_of
    yield TestClient(app), model
    app.dependency_overrides.clear()


def test_verified_plan_comes_with_measurements_shopping_list_and_code_facts(
    client: tuple[TestClient, LedgerModel],
) -> None:
    http, _ = client
    reply = http.post("/api/plans", json=body())
    assert reply.status_code == 200, reply.text
    result = PlanResponse.model_validate(reply.json())
    assert result.status == "verified", result.reason
    assert result.plan is not None and result.plan.budget_cents == 100000
    assert result.verified_against is not None and result.total_cents is not None
    assert result.total_cents <= 100000
    prices = sum(line.price_cents for line in result.shopping_list)
    assert result.delivery_cents == result.total_cents - prices
    assert {line.product_id for line in result.shopping_list} == {
        i.product_id for i in result.plan.items
    }
    assert result.explanation is not None and result.explanation.state == "verified"


def test_unsupported_must_have_needs_the_user_and_calls_no_model(
    client: tuple[TestClient, LedgerModel],
) -> None:
    http, model = client
    reply = http.post("/api/plans", json=body(profile={"must_haves": ["bed", "wardrobe"]}))
    result = PlanResponse.model_validate(reply.json())
    assert reply.status_code == 200 and result.plan is None
    assert result.status == "user_action_required"
    assert result.rejection_categories == ["wardrobe"] and model.histories == []


@pytest.mark.parametrize(
    "changes",
    [
        {"budget_cents": 0},
        {"plan": {"budget_cents": 999999}},  # unknown fields are refused, not ignored
        {"entrance_id": "no_such_door"},
        {"owned_items": {"ghost": {"category": "bed", "access_sides": ["front"]}}},
        {"destination": {"postal_code": "80331", "fulfilment_mode": "self_transport"}},
    ],
)
def test_malformed_requests_are_422(
    client: tuple[TestClient, LedgerModel], changes: dict[str, object]
) -> None:
    http, model = client
    assert http.post("/api/plans", json=body(**changes)).status_code == 422
    assert model.histories == []


def test_missing_cost_settings_are_503_before_any_model_call() -> None:
    app.dependency_overrides[get_settings] = lambda: Settings(
        _env_file=None, gemini_api_key="k", llm_attempt_reserve_eur=None
    )
    try:
        reply = TestClient(app).post("/api/plans", json=body())
    finally:
        app.dependency_overrides.clear()
    assert reply.status_code == 503 and "cost" in reply.json()["detail"]


def test_server_check_policy_loads() -> None:
    policy = check_policy()
    assert policy.walkway_width_cm == 60 and policy.allowed_rotations == [0, 90, 180, 270]
