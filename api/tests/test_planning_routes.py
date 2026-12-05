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
from roomcraft_api.llm_tasks import LLMResult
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
    paid = sum(line.quantity * line.unit_price_cents for line in result.shopping_list)
    assert result.delivery_cents == result.total_cents - paid
    assert {line.item_id for line in result.shopping_list} == {i.id for i in result.plan.items}
    # A bed sold as frame, slats and mattress lists every part to buy.
    assert len(result.shopping_list) > len(result.plan.items)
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


def test_changed_vote_sent_twice_is_invalid_input_not_a_500(
    client: tuple[TestClient, LedgerModel],
) -> None:
    # Post-merge review of #44: this request raised an uncaught ValidationError (HTTP 500)
    # after the style embedding was paid for.
    http, model = client
    like = {"product_id": "ikea_00457235", "variant_id": "00457235", "vote": "like"}
    reply = http.post("/api/plans", json=body(feedback=[like, {**like, "vote": "pass"}]))
    assert reply.status_code == 200, reply.text
    result = PlanResponse.model_validate(reply.json())
    assert (result.status, result.plan) == ("invalid_input", None)
    assert result.rejection_reason == "duplicate_feedback"
    assert result.rejection_ids == ["ikea_00457235"] and model.histories == []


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


# --- Edits: the browser sends the last verified plan back; the server trusts none of it ----


def first_plan(http: TestClient) -> dict[str, object]:
    reply = http.post("/api/plans", json=body())
    assert reply.json()["status"] == "verified", reply.json()["reason"]
    return reply.json()["plan"]  # type: ignore[no-any-return]


def edit(
    http: TestClient, plan: dict[str, object], pinned: list[str], **changes: object
) -> dict[str, object]:
    previous = {"plan": plan, "pinned_item_ids": pinned, "change_request": "a calmer look"}
    return http.post("/api/plans", json=body(previous=previous, **changes)).json()  # type: ignore[no-any-return]


class RecordingLedgerModel(LedgerModel):
    def __init__(self, turns: list[list[object]]) -> None:
        super().__init__(turns, refuse_after=99)
        self.system_prompts: list[str] = []

    def generate(self, contents: object, **kwargs: object) -> LLMResult:
        config = kwargs.get("config")
        self.system_prompts.append(str(getattr(config, "system_instruction", "")))
        return super().generate(contents, **kwargs)


def rescript(products: list[str], *, search: bool) -> RecordingLedgerModel:
    model = RecordingLedgerModel(proposal(products, search=search))
    app.dependency_overrides[get_plan_client] = lambda: model
    return model


def test_edit_keeps_the_pinned_position_and_reoffers_earlier_products(
    client: tuple[TestClient, LedgerModel],
) -> None:
    http, _ = client
    plan = first_plan(http)
    products = [i["product_id"] for i in plan["items"]]  # type: ignore[index]
    pin = plan["items"][0]["id"]  # type: ignore[index]
    model = rescript(products, search=False)  # keeps earlier products without searching
    result = PlanResponse.model_validate(edit(http, plan, [pin]))
    assert result.status == "verified", result.reason
    before = next(p for p in plan["placements"] if p["item"] == pin)  # type: ignore[union-attr]
    after = next(p for p in result.plan.placements if p.item == pin)  # type: ignore[union-attr]
    assert after.model_dump(mode="json") == before
    assert next(i for i in result.plan.items if i.id == pin).pinned  # type: ignore[union-attr]
    prompt = model.system_prompts[0]
    assert "Change to the current plan: a calmer look" in prompt and '"earlier": true' in prompt


def test_edit_takes_prices_from_the_catalogue_not_from_the_browser(
    client: tuple[TestClient, LedgerModel],
) -> None:
    http, _ = client
    plan = first_plan(http)
    snapshot = plan["items"][0]["snapshot"]  # type: ignore[index]
    real = snapshot["price_cents"]
    # A consistent forgery (passes the schema): 50 € off the first part and the total.
    snapshot["price_cents"] -= 5000
    snapshot["purchase_lines"][0]["unit_price_cents"] -= 5000
    plan["delivery"]["product_subtotal_cents"] -= 5000  # type: ignore[index]
    plan["verification"]["total_cents"] -= 5000  # type: ignore[index]
    rescript([i["product_id"] for i in plan["items"]], search=False)  # type: ignore[index]
    result = PlanResponse.model_validate(edit(http, plan, [plan["items"][0]["id"]]))  # type: ignore[index]
    assert result.status == "verified", result.reason
    pinned = next(i for i in result.plan.items if i.id == plan["items"][0]["id"])  # type: ignore[union-attr,index]
    assert pinned.snapshot.price_cents == real  # type: ignore[union-attr]


def test_pinned_product_no_longer_offered_needs_the_user(
    client: tuple[TestClient, LedgerModel],
) -> None:
    http, _ = client
    plan = first_plan(http)
    plan["items"][0]["product_id"] = "ikea_99999999"  # type: ignore[index]
    model = client[1]
    calls = len(model.histories)
    result = edit(http, plan, [plan["items"][0]["id"]])  # type: ignore[index]
    assert (result["status"], result["rejection_reason"]) == (
        "user_action_required",
        "pinned_product_unavailable",
    )
    assert result["rejection_ids"] == ["ikea_99999999"] and len(model.histories) == calls


def test_passing_on_a_pinned_product_needs_the_user(
    client: tuple[TestClient, LedgerModel],
) -> None:
    http, _ = client
    plan = first_plan(http)
    item = plan["items"][0]  # type: ignore[index]
    vote = {"product_id": item["product_id"], "variant_id": item["product_id"][5:], "vote": "pass"}
    result = edit(http, plan, [item["id"]], feedback=[vote])
    assert result["status"] == "user_action_required" and result["plan"] is None


@pytest.mark.parametrize(
    "forge",
    [
        lambda p: p.update(room_revision=p["room_revision"] + 1),  # other measurements
        lambda p: p.update(placements=[]),  # pin without a verified position
    ],
)
def test_stale_or_forged_previous_plan_is_422(
    client: tuple[TestClient, LedgerModel], forge: object
) -> None:
    http, _ = client
    plan = first_plan(http)
    forge(plan)  # type: ignore[operator]
    previous = {"plan": plan, "pinned_item_ids": [plan["items"][0]["id"]]}  # type: ignore[index]
    assert http.post("/api/plans", json=body(previous=previous)).status_code == 422


def test_an_edit_uses_the_edit_time_limit(client: tuple[TestClient, LedgerModel]) -> None:
    http, _ = client
    plan = first_plan(http)
    app.dependency_overrides[get_settings] = lambda: SETTINGS.model_copy(
        update={"plan_edit_time_limit_s": 0.000001}
    )
    rescript([i["product_id"] for i in plan["items"]], search=False)  # type: ignore[index]
    result = edit(http, plan, [])
    assert (result["status"], result["reason"]) == ("agent_incomplete", "time_limit")


def test_planning_catalogue_comes_from_the_current_database_bundle() -> None:
    # Same source as Picks (#45): the route builds its runtime from get_current_catalogue.
    from fastapi import HTTPException

    from roomcraft_api.catalogue_bundle import read_bundle
    from roomcraft_api.catalogue_routes import get_current_catalogue
    from roomcraft_api.config import REPO_ROOT

    settings = Settings(_env_file=None)
    catalogue = runtime().catalogue
    bundle = read_bundle(
        catalogue,
        REPO_ROOT / settings.catalogue_media_path,
        REPO_ROOT / settings.catalogue_vectors_path,
    )
    built = get_catalogue((catalogue, bundle), settings)
    assert built.catalogue is catalogue and built.media == bundle.media

    def unavailable() -> object:
        raise HTTPException(503, "The furniture catalogue is unavailable. Try again later.")

    app.dependency_overrides[get_current_catalogue] = unavailable
    app.dependency_overrides[get_settings] = lambda: SETTINGS
    app.dependency_overrides[get_plan_client] = lambda: LedgerModel([], refuse_after=0)
    try:
        reply = TestClient(app).post("/api/plans", json=body())
    finally:
        app.dependency_overrides.clear()
    assert reply.status_code == 503


def test_real_client_dependency_builds_a_gemini_client(monkeypatch: pytest.MonkeyPatch) -> None:
    # Local HTTP run 2026-12-03: the route tests replaced this dependency, so a cache keyed on
    # the unhashable Settings object reached production code and answered 500.
    from roomcraft_api import planning_routes

    settings = SETTINGS.model_copy(update={"gemini_api_key": "test-key"})
    monkeypatch.setattr(planning_routes, "get_settings", lambda: settings)
    monkeypatch.setattr(planning_routes, "GeminiClient", lambda s: ("client", s))
    planning_routes._gemini.cache_clear()
    try:
        assert planning_routes.get_plan_client(settings) == ("client", settings)
    finally:
        planning_routes._gemini.cache_clear()
