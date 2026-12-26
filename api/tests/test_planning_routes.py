"""POST /api/plans: the HTTP layer over run_planning. Scripted agent, fake embeddings, no API."""

from __future__ import annotations

import json
from collections.abc import Iterator
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from test_agent_loop import call
from test_catalogue_rag_flow import load_real_inputs, make_real_candidate
from test_orchestrator import WISH, LedgerModel, proposal
from test_planning_service import FakeProducer, runtime

from roomcraft_api.api_cost import PlanCostLedger
from roomcraft_api.catalogue import validate_catalogue
from roomcraft_api.catalogue_quotes import resolve_delivery
from roomcraft_api.config import Settings, get_settings
from roomcraft_api.llm_client import LLMRequestError, Usage
from roomcraft_api.llm_tasks import LLMResult
from roomcraft_api.main import app
from roomcraft_api.planning_routes import (
    check_policy,
    get_catalogue,
    get_clock,
    get_plan_client,
    get_producer_factory,
    request_data,
)
from roomcraft_schema import (
    CatalogueItem,
    Plan,
    PlanRequest,
    PlanResponse,
    SolveLimits,
    SolveResult,
)
from roomcraft_solver.placement import solve_layout

# End-to-end planning flow (real catalogue + solver); deselect with -m 'not slow'.
pytestmark = pytest.mark.slow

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


@pytest.mark.parametrize(
    "wish,profile",
    [
        ("I want a desk and a bed with access only on the left side.", "single_left"),
        ("I need access to the bed from the right.", "single_right"),
        ("I only need access to one side of my bed.", "single_left"),
        ("Put the bed on the right wall.", "catalogue_default"),
        ("Don't change bed access to left.", "catalogue_default"),
        ("Is bed access: left possible?", "catalogue_default"),
    ],
)
def test_only_explicit_bed_access_selects_a_profile(wish: str, profile: str) -> None:
    request = PlanRequest.model_validate(body(wishes=[wish], destination={"postal_code": "80331"}))
    assert request_data(request, check_policy()).destination.bed_access_profile == profile


def test_bed_access_edit_and_explicit_destination_precedence() -> None:
    _, plan, _ = make_real_candidate()
    request = PlanRequest.model_validate(
        body(
            wishes=["Bed access: left."],
            destination={"postal_code": "80331"},
            previous={"plan": plan, "change_request": "Bed access: right."},
        )
    )
    assert request_data(request, check_policy()).destination.bed_access_profile == "single_right"
    request.previous.change_request = "Bed access: both."
    assert (
        request_data(request, check_policy()).destination.bed_access_profile == "catalogue_default"
    )
    request.destination.bed_access_profile = "single_right"
    assert request_data(request, check_policy()).destination.bed_access_profile == "single_right"


@pytest.fixture
def client() -> Iterator[tuple[TestClient, LedgerModel]]:
    _, original, _ = make_real_candidate()
    _, _, _, queries, as_of = load_real_inputs()
    products = [i.product_id for i in original.items]  # type: ignore[union-attr]
    model = LedgerModel(proposal(products), refuse_after=99)
    app.dependency_overrides[get_settings] = lambda: SETTINGS
    app.dependency_overrides[get_plan_client] = lambda: model
    app.dependency_overrides[get_catalogue] = runtime
    app.dependency_overrides[get_producer_factory] = lambda: (
        lambda s, ledger, deadline: FakeProducer(queries)
    )
    app.dependency_overrides[get_clock] = lambda: lambda: as_of
    yield TestClient(app), model
    app.dependency_overrides.clear()


def test_doorless_generation_and_manual_verification_keep_the_room_exact(
    client: tuple[TestClient, LedgerModel],
) -> None:
    http, _ = client
    room, _, _ = make_real_candidate()
    room.openings = []
    request = body(room=room.model_dump(mode="json"))
    del request["entrance_id"]
    reply = http.post("/api/plans", json=request)
    assert reply.status_code == 200, reply.text
    result = PlanResponse.model_validate(reply.json())
    assert result.status == "verified", result.reason
    assert result.verified_against == room and result.plan is not None

    draft = result.plan.model_dump(include={"id", "room_id", "room_revision", "placements"})
    draft["items"] = [
        item.model_dump(include={"id", "source", "product_id", "priority"})
        for item in result.plan.items
    ]
    checked = http.post("/api/plans/check", json={"request": request, "candidate": draft})
    assert checked.status_code == 200, checked.text
    manual = PlanResponse.model_validate(checked.json())
    assert manual.status == "verified", manual.reason
    assert manual.verified_against == room


def test_strict_route_rejects_a_doorless_request(
    client: tuple[TestClient, LedgerModel], monkeypatch: pytest.MonkeyPatch
) -> None:
    http, _ = client
    strict = check_policy().model_copy(update={"require_walkway": True})
    monkeypatch.setattr("roomcraft_api.planning_routes.check_policy", lambda: strict)
    room, _, _ = make_real_candidate()
    room.openings = []
    request = body(room=room.model_dump(mode="json"), entrance_id=None)
    reply = http.post("/api/plans", json=request)
    assert reply.status_code == 422
    assert "walking route" in reply.json()["detail"]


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
    expected_dates = {
        (item.id, line.product_id): line.price_checked_at
        for item in result.plan.items
        for line in item.snapshot.purchase_lines
    }
    assert expected_dates
    expected_dates.update(
        ((item.id, item.product_id), item.snapshot.price_checked_at)
        for item in result.plan.items
        if not item.snapshot.purchase_lines
    )
    for line in result.shopping_list:
        assert line.price_checked_at == expected_dates[(line.item_id, line.product_id)]
    assert result.explanation is not None and result.explanation.state == "verified"


@pytest.mark.parametrize("with_rationale", [True, False])
def test_furnish_releases_rationale_without_discretionary_clearance(
    client: tuple[TestClient, LedgerModel],
    with_rationale: bool,
) -> None:
    http, model = client
    app.dependency_overrides[get_settings] = lambda: SETTINGS.model_copy(
        update={"agent_prompt_version": 7}
    )
    rationale = "Pair the desk with its own work area to leave the sleeping area separate."
    if with_rationale:
        for turn in model.turns:
            for action in turn:
                if action.name == "set_layout_preferences":
                    action.args["design_rationale"] = rationale
    reply = http.post("/api/plans", json=body())
    assert reply.status_code == 200, reply.text
    result = PlanResponse.model_validate(reply.json())
    assert result.status == "verified", result.reason
    if with_rationale:
        assert result.design_rationale == rationale
    else:
        assert result.design_rationale
        assert "along a wall" in result.design_rationale
    assert result.plan is not None
    assert result.plan.verification is not None and result.plan.verification.passed
    for item in result.plan.items:
        assert item.source == "catalogue"
        assert (
            item.snapshot.front_clearance_cm,
            item.snapshot.left_clearance_cm,
            item.snapshot.back_clearance_cm,
            item.snapshot.right_clearance_cm,
        ) == (0, 0, 0, 0)


@pytest.mark.parametrize("review_reply", ["improve", "unknown_target", "keep", "unavailable"])
def test_preview_reviews_the_verified_layout_once(
    client: tuple[TestClient, LedgerModel],
    monkeypatch: pytest.MonkeyPatch,
    review_reply: str,
) -> None:
    http, model = client
    app.dependency_overrides[get_settings] = lambda: SETTINGS.model_copy(
        update={"agent_prompt_version": 7, "preview_review_layout": True}
    )
    _, initial, _ = make_real_candidate()
    bed, desk, *_ = [item.product_id for item in initial.items if isinstance(item, CatalogueItem)]
    for turn in model.turns:
        for action in turn:
            if action.name == "set_layout_preferences":
                action.args["preferences"] = [
                    {"type": "far_from", "item": desk, "target": bed, "weight": 1}
                ]
    review_prompts: list[str] = []
    generate = model.generate
    rationale = "Bringing the desk closer to the bed leaves the far side open for other activities."

    def review(contents: object, **kwargs: object) -> LLMResult:
        if kwargs["purpose"] != "layout_review":
            return generate(contents, **kwargs)
        review_prompts.append(str(contents))
        if review_reply == "unavailable":
            raise LLMRequestError("Synthetic review rejection.")
        preference = None
        if review_reply != "keep":
            preference = {
                "type": "near",
                "item": desk,
                "target": bed if review_reply == "improve" else "unknown_item",
                "weight": 3,
            }
        return LLMResult(
            text=json.dumps({"preference": preference, "rationale": rationale}),
            model="scripted",
            purpose="layout_review",
            usage=Usage(),
            latency_s=0,
            used_fallback=False,
            finish_reason="STOP",
        )

    monkeypatch.setattr(model, "generate", review)
    reply = http.post("/api/plans", json=body())
    assert reply.status_code == 200
    result = PlanResponse.model_validate(reply.json())
    assert result.status == "verified", result.reason
    assert result.plan is not None and result.plan.verification is not None
    assert result.plan.verification.passed
    assert len(review_prompts) == 1
    assert '"placements"' in review_prompts[0] and '"rotation"' in review_prompts[0]
    assert any(p.type == "near" for p in result.plan.preferences) is (review_reply == "improve")
    assert (result.design_rationale == rationale) is (review_reply in {"improve", "keep"})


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
    assert policy.window_clearance_cm == 60 and policy.allowed_rotations == [0, 90, 180, 270]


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
        if kwargs.get("purpose") == "edit":
            return LLMResult(
                text=json.dumps({"operations": [], "clarification_question": "Which item?"}),
                model="scripted",
                purpose="edit",
                usage=Usage(),
                latency_s=0,
                used_fallback=False,
                finish_reason="STOP",
            )
        config = kwargs.get("config")
        self.system_prompts.append(str(getattr(config, "system", "")))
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


def test_new_plan_keeps_explicit_products_without_pinning_their_positions(
    client: tuple[TestClient, LedgerModel],
) -> None:
    http, _ = client
    _, original, _ = make_real_candidate()
    products = [item.product_id for item in original.items if isinstance(item, CatalogueItem)]
    turns = proposal(products, search=False)
    turns.insert(0, [call("propose_selection", items=[{"product_id": products[0], "priority": 1}])])
    model = RecordingLedgerModel(turns)
    app.dependency_overrides[get_plan_client] = lambda: model

    reply = http.post("/api/plans", json=body(retained_product_ids=products))

    assert reply.status_code == 200, reply.text
    result = PlanResponse.model_validate(reply.json())
    assert result.status == "verified", result.reason
    assert result.plan is not None
    assert len(model.system_prompts) == 2  # the first incomplete product selection was refused
    assert '"retained_product_ids"' in model.system_prompts[0]
    assert {
        item.product_id for item in result.plan.items if isinstance(item, CatalogueItem)
    } == set(products)
    assert all(
        item.role == "must_have" and not item.pinned
        for item in result.plan.items
        if isinstance(item, CatalogueItem)
    )


def test_either_side_keeps_a_pinned_right_access_bed(
    client: tuple[TestClient, LedgerModel],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    policy = check_policy().model_copy(update={"include_catalogue_use_clearance": True})
    monkeypatch.setattr("roomcraft_api.planning_routes.check_policy", lambda: policy)
    http, _ = client
    destination = {
        "postal_code": "80331",
        "fulfilment_mode": "self_transport",
        "pickup_store_id": "ikea_de_066",
    }
    request = body(destination=destination, wishes=["Bed access: right."])
    plan = PlanResponse.model_validate(http.post("/api/plans", json=request).json()).plan
    assert plan
    items = [i for i in plan.items if isinstance(i, CatalogueItem)]
    bed = next(
        i for i in items if i.snapshot.right_clearance_cm == 80 and not i.snapshot.left_clearance_cm
    )
    rescript([i.product_id for i in items], search=False)
    result = PlanResponse.model_validate(
        edit(
            http,
            plan.model_dump(mode="json"),
            [bed.id],
            destination=destination,
            wishes=["Bed access: either."],
        )
    )
    assert result.plan
    pinned = next(i for i in result.plan.items if i.id == bed.id)
    assert isinstance(pinned, CatalogueItem) and pinned.pinned and pinned.snapshot == bed.snapshot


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
    assert "Planning ran out of time" in result["explanation"]["message"]


def test_full_redesign_with_a_pin_uses_the_planning_window_only_for_redesign(
    client: tuple[TestClient, LedgerModel],
) -> None:
    http, _ = client
    prior = first_plan(http)
    previous = Plan.model_validate(prior)
    products = [i for i in previous.items if isinstance(i, CatalogueItem)]
    pin = products[0].id
    app.dependency_overrides[get_settings] = lambda: SETTINGS.model_copy(
        update={"plan_edit_time_limit_s": 0.000001}
    )
    rescript([i.product_id for i in products], search=False)
    request = body(previous={"plan": prior, "pinned_item_ids": [pin]})
    result = PlanResponse.model_validate(http.post("/api/plans", json=request).json())
    assert result.status == "verified" and result.plan is not None
    before = next(p for p in previous.placements if p.item == pin)
    assert next(p for p in result.plan.placements if p.item == pin) == before
    # An actual change to a pinned plan still has the shorter edit deadline.
    changed = edit(http, prior, [pin])
    assert (changed["status"], changed["reason"]) == ("agent_incomplete", "time_limit")


def test_preview_plans_without_a_roomcraft_deadline(client: tuple[TestClient, LedgerModel]) -> None:
    http, model = client
    app.dependency_overrides[get_settings] = lambda: SETTINGS.model_copy(
        update={"preview_disable_time_limits": True, "plan_time_limit_s": 0.000001}
    )

    result = PlanResponse.model_validate(http.post("/api/plans", json=body()).json())

    assert result.status == "verified", result.reason
    assert model.deadlines and all(deadline is None for deadline in model.deadlines)


@pytest.mark.parametrize(
    ("during_revision", "expected"),
    [
        (False, "The model rejected the initial planning request"),
        (True, "The solver ran out of time"),
    ],
)
def test_gemini_request_error_explains_which_stage_failed(
    client: tuple[TestClient, LedgerModel],
    monkeypatch: pytest.MonkeyPatch,
    during_revision: bool,
    expected: str,
) -> None:
    http, model = client
    scripted_generate = model.generate
    remaining = len(model.turns) if during_revision else 0

    def reject(contents: object, **kwargs: object) -> LLMResult:
        if len(model.histories) >= remaining:
            raise LLMRequestError("Synthetic provider-only details.")
        return scripted_generate(contents, **kwargs)

    monkeypatch.setattr(model, "generate", reject)
    if during_revision:
        monkeypatch.setattr(
            "roomcraft_solver.placement.solve_layout",
            lambda *args, **kwargs: SolveResult(
                status="timeout", reason="Synthetic solve timeout.", attempts=1, elapsed_s=0
            ),
        )

    reply = http.post("/api/plans", json=body())

    assert reply.status_code == 200
    result = PlanResponse.model_validate(reply.json())
    assert result.status == "agent_unavailable" and result.reason == "LLMRequestError"
    assert result.plan is None and result.explanation is not None
    assert expected in result.explanation.message
    assert "provider-only details" not in reply.text


@pytest.mark.parametrize(
    ("edit_limit", "expected_status", "attempts_ms"),
    [(25, "not_verified", [25_000]), (None, "agent_unavailable", [30_000, 22_500])],
    ids=["short-window-skips-substitution", "default-window-sends-substitution"],
)
def test_timed_out_edit_only_sends_substitution_with_a_usable_window(
    client: tuple[TestClient, LedgerModel],
    monkeypatch: pytest.MonkeyPatch,
    edit_limit: int | None,
    expected_status: str,
    attempts_ms: list[int],
) -> None:
    from types import SimpleNamespace
    from unittest.mock import Mock

    from google.genai import types
    from test_llm_client import PRIMARY, Clock, api_error, make, priced

    from roomcraft_api import agent_loop, orchestrator, planning_service
    from roomcraft_solver import placement, recovery

    http, _ = client
    plan = first_plan(http)
    required = [
        i.product_id
        for i in Plan.model_validate(plan).items
        if isinstance(i, CatalogueItem) and i.role == "must_have"
    ]
    clock = Clock()
    if edit_limit is not None:
        settings = SETTINGS.model_copy(update={"plan_edit_time_limit_s": edit_limit})
        monkeypatch.setitem(app.dependency_overrides, get_settings, lambda: settings)
    for module in (planning_service, orchestrator, agent_loop):
        monkeypatch.setattr(module, "time", SimpleNamespace(monotonic=clock))
    monkeypatch.setattr(recovery, "monotonic", clock)

    # The initial solve consumes its scheduled slice; only must-haves remain to substitute.
    def timeout(
        room: object, selection: Plan, context: object, limits: SolveLimits, **kwargs: object
    ) -> SolveResult:
        clock.now += limits.time_limit_s
        return SolveResult(
            status="timeout", reason="Search timed out.", attempts=1, elapsed_s=limits.time_limit_s
        )

    monkeypatch.setattr(placement, "solve_layout", timeout)
    calls = proposal(required, search=False)[0]
    content = types.Content(role="model", parts=[types.Part(function_call=c) for c in calls])
    answer = types.GenerateContentResponse(
        candidates=[types.Candidate(content=content, finish_reason=types.FinishReason.STOP)]
    )
    model, sdk = make({PRIMARY: [answer, api_error(400, "INVALID_ARGUMENT")]}, clock=clock)
    priced(model)
    generate = Mock(wraps=model.generate)
    monkeypatch.setattr(model, "generate", generate)
    monkeypatch.setitem(app.dependency_overrides, get_plan_client, lambda: model)

    result = PlanResponse.model_validate(edit(http, plan, []))
    assert (result.status, result.plan, result.verified_against) == (expected_status, None, None)
    assert result.explanation is not None and result.explanation.state == "timeout"
    assert "unknown" in result.explanation.message
    assert generate.call_count == 2  # initial proposal and the actual recovery adapter
    if edit_limit is None:
        assert result.reason == "LLMRequestError"
    else:
        assert 0 < generate.call_args.kwargs["deadline"] - clock.now < 10
    ledger = generate.call_args.kwargs["ledger"]
    assert [cfg.http_options.timeout for cfg in sdk.configs] == attempts_ms
    assert len(ledger.entries) == len(attempts_ms)
    assert ledger.accounted_eur == Decimal("0.01") * len(attempts_ms)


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
    # Keep B44's real-dependency regression; the app owns its lazy shared transport.
    from fastapi import FastAPI, Request
    from pydantic import SecretStr

    from roomcraft_api import planning_routes
    from roomcraft_api.llm_gemini import GeminiClient

    settings = SETTINGS.model_copy(update={"gemini_api_key": SecretStr("test-key")})
    application = FastAPI()
    request = Request({"type": "http", "app": application})
    client = planning_routes.get_plan_client(request, settings)
    assert isinstance(client, GeminiClient)
    assert planning_routes.get_plan_client(request, settings) is client
    closed = []
    original_close = client.close

    def close() -> None:
        closed.append(True)
        original_close()

    monkeypatch.setattr(client, "close", close)
    planning_routes.close_plan_client(application)
    planning_routes.close_plan_client(application)
    assert closed == [True]


class CheaperDeskInterpreter:
    def __init__(self, item_id: str) -> None:
        self.item_id = item_id

    def with_ledger(self, ledger: PlanCostLedger) -> CheaperDeskInterpreter:
        return self

    def generate(self, contents: object, *, purpose: str, **kwargs: object) -> LLMResult:
        assert purpose == "edit" and "cheaper desk" in str(contents)
        return LLMResult(
            text=json.dumps(
                {
                    "operations": [
                        {"action": "swap", "item_id": self.item_id, "change": "cheaper"}
                    ],
                    "clarification_question": None,
                }
            ),
            model="scripted",
            purpose=purpose,
            usage=Usage(),
            latency_s=0,
            used_fallback=False,
            finish_reason="STOP",
        )


def test_cheaper_desk_preserves_unpinned_bed_access_after_manual_check(
    client: tuple[TestClient, LedgerModel],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    policy = check_policy().model_copy(update={"include_catalogue_use_clearance": True})
    monkeypatch.setattr("roomcraft_api.planning_routes.check_policy", lambda: policy)
    http, _ = client
    request = body(wishes=["Bed access: either."], destination={"postal_code": "80331"})
    _, source, _ = make_real_candidate()
    draft = source.model_dump(include={"id", "room_id", "room_revision"})
    draft["items"] = [
        dict(id="bed", source="catalogue", product_id="ikea_40395245", priority=1),
        dict(id="desk", source="catalogue", product_id="ikea_69416884", priority=2),
    ]
    draft["placements"] = [
        dict(item="bed", x_cm=0, y_cm=135, rotation=0),
        dict(item="desk", x_cm=280, y_cm=40, rotation=0),
    ]
    checked = http.post("/api/plans/check", json={"request": request, "candidate": draft})
    before = PlanResponse.model_validate(checked.json()).plan
    assert before
    bed = next(i for i in before.items if i.id == "bed")
    assert isinstance(bed, CatalogueItem) and not bed.pinned
    assert (bed.snapshot.left_clearance_cm, bed.snapshot.right_clearance_cm) == (0, 80)

    app.dependency_overrides[get_plan_client] = lambda: CheaperDeskInterpreter("desk")
    request["previous"] = {
        "plan": before.model_dump(mode="json"),
        "change_request": "a cheaper desk",
    }
    result = PlanResponse.model_validate(http.post("/api/plans", json=request).json())
    assert result.status == "verified" and result.plan, result.reason
    after = {i.id: i for i in result.plan.items if isinstance(i, CatalogueItem)}
    assert after["bed"] == bed
    assert after["desk"].product_id == "ikea_90493955"


@pytest.mark.parametrize("blocked", [None, "pinned", "passed", "forged_price", "wrong_item"])
def test_cheaper_edit_respects_item_price_and_keeps_other_furniture(
    client: tuple[TestClient, LedgerModel],
    blocked: str | None,
) -> None:
    http, _ = client
    room, source, context = make_real_candidate()
    catalogue, _, _, _, as_of = load_real_inputs()
    context.policy = check_policy()
    validation = validate_catalogue(
        catalogue,
        postal_code="80331",
        as_of=as_of,
        fulfilment_mode="self_transport",
        pickup_store_id="ikea_de_066",
        bed_access_profile="single_left",
        include_catalogue_use_clearance=context.policy.include_catalogue_use_clearance,
    )
    context.products = {
        assessment.product_id: assessment.snapshot
        for assessment in validation.assessments
        if assessment.eligible
    }
    desk = next(item for item in source.items if item.id == "item_desk")
    desk.product_id = "ikea_69416884"
    for item in source.items:
        item.snapshot = context.products[item.product_id]
    assert desk.snapshot.price_cents == 3999
    context.delivery = resolve_delivery(source, validation)
    before = solve_layout(room, source, context, SolveLimits(time_limit_s=10, max_candidates=20))
    assert before.status == "verified" and before.plan is not None
    original = {item.id: item for item in before.plan.items if isinstance(item, CatalogueItem)}
    bed = original["item_bed"]
    previous = before.plan.model_dump(mode="json")
    if blocked == "forged_price":
        next(item for item in previous["items"] if item["id"] == desk.id)["snapshot"][
            "price_cents"
        ] = 10000
        previous["delivery"]["product_subtotal_cents"] += 6001
        previous["verification"]["total_cents"] += 6001
    pins = [bed.id, desk.id] if blocked == "pinned" else [bed.id]
    changed = (
        {"feedback": [{"product_id": "ikea_90493955", "variant_id": "90493955", "vote": "pass"}]}
        if blocked == "passed"
        else {}
    )
    target = bed.id if blocked == "wrong_item" else desk.id
    app.dependency_overrides[get_plan_client] = lambda: CheaperDeskInterpreter(target)
    reply = http.post(
        "/api/plans",
        json=body(
            previous={
                "plan": previous,
                "pinned_item_ids": pins,
                "change_request": "a cheaper desk",
            },
            **changed,
        ),
    )
    assert reply.status_code == 200, reply.text
    result = PlanResponse.model_validate(reply.json())
    if blocked:
        assert result.status == ("not_verified" if blocked == "passed" else "user_action_required")
        assert result.plan is None
        return
    assert result.status == "verified" and result.plan is not None, result.reason
    assert result.reason == "Verified a cheaper replacement."
    assert result.total_cents is not None and result.total_cents < before.plan.total_cents()
    after = {item.id: item for item in result.plan.items if isinstance(item, CatalogueItem)}
    assert after.keys() == original.keys()
    assert after[desk.id].product_id == "ikea_90493955"
    assert after[desk.id].snapshot.price_cents == 2000
    assert all(after[key].product_id == original[key].product_id for key in after if key != desk.id)
    assert after[bed.id].pinned
    assert next(p for p in before.plan.placements if p.item == bed.id) == next(
        p for p in result.plan.placements if p.item == bed.id
    )


def test_a_budget_below_the_cheapest_must_haves_is_named_without_a_model_call(
    client: tuple[TestClient, LedgerModel],
) -> None:
    http, model = client
    response = PlanResponse.model_validate(
        http.post("/api/plans", json=body(budget_cents=1)).json()
    )
    assert response.status == "user_action_required" and response.plan is None
    assert response.rejection_reason == "budget_below_must_have_minimum"
    assert response.rejection_categories == ["bed", "desk"]
    assert model.histories == []
