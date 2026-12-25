"""Real catalogue facts, synthetic manual positions, no model/embedding/database calls."""

from __future__ import annotations

from functools import lru_cache

import pytest
from fastapi.testclient import TestClient
from test_catalogue_rag_flow import load_real_inputs, make_real_candidate
from test_planning_routes import body
from test_planning_service import runtime

from roomcraft_api.config import Settings, get_settings
from roomcraft_api.main import app
from roomcraft_api.planning_routes import (
    get_catalogue,
    get_clock,
    get_plan_client,
    get_producer_factory,
)
from roomcraft_schema import (
    ManualPlanRequest,
    OwnedItem,
    OwnedRef,
    Plan,
    PlanResponse,
)
from roomcraft_schema.plan import ItemPlacement

# End-to-end planning flow (real catalogue + solver); deselect with -m 'not slow'.
pytestmark = pytest.mark.slow


@lru_cache(maxsize=1)
def base() -> Plan:
    _, plan, _ = make_real_candidate()
    return plan


def candidate(item_id: str = "item_desk") -> Plan:
    plan = base().model_copy(deep=True)
    plan.items = [i for i in plan.items if i.id == item_id]
    plan.placements = [ItemPlacement(item=item_id, x_cm=220, y_cm=135, rotation=0)]
    return Plan.model_validate(plan.model_dump())


@pytest.fixture
def http(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    def forbidden(*args: object, **kwargs: object) -> object:
        raise AssertionError("manual check must not construct/call model or embedding providers")

    monkeypatch.setattr("roomcraft_api.llm_gemini.genai.Client", forbidden)
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None)
    app.dependency_overrides[get_plan_client] = forbidden
    app.dependency_overrides[get_producer_factory] = forbidden
    app.dependency_overrides[get_catalogue] = runtime
    _, _, _, _, as_of = load_real_inputs()
    app.dependency_overrides[get_clock] = lambda: lambda: as_of
    yield TestClient(app)
    app.dependency_overrides.clear()


def check(http: TestClient, plan: Plan, **changes: object) -> PlanResponse:
    request = body(profile={"must_haves": ["desk"]}, **changes)
    reply = http.post(
        "/api/plans/check", json={"request": request, "candidate": plan.model_dump(mode="json")}
    )
    assert reply.status_code == 200, reply.text
    return PlanResponse.model_validate(reply.json())


@pytest.mark.parametrize(
    "wishes,allowed",
    [
        (["Bed access: left."], False),
        (["Bed access: right."], True),
        (["Bed access: either."], True),
        (["Bed access: both."], False),
        (["Bed access: either.", "Actually, I need access on both sides of the bed."], False),
        (["Bed access: right.", "Please leave both sides of the bed accessible."], False),
        (["Bed access: either.", "Actually, I need access on both sides."], False),
        (["Bed access: right.", "I'm not sure about bed access anymore."], False),
        (["Bed access: right.", "Put the bed against the left wall."], True),
    ],
)
def test_manual_bed_access_rechecks_exact_pose(
    http: TestClient, monkeypatch: pytest.MonkeyPatch, wishes: list[str], allowed: bool
) -> None:
    from roomcraft_api.planning_routes import check_policy

    policy = check_policy().model_copy(update={"include_catalogue_use_clearance": True})
    monkeypatch.setattr("roomcraft_api.planning_routes.check_policy", lambda: policy)
    plan = candidate("item_bed")
    plan.placements[0].x_cm = 0  # At rotation zero only the right side is accessible.
    request = body(
        profile={"must_haves": ["bed"]},
        wishes=wishes,
        destination={"postal_code": "80331"},
    )
    reply = http.post(
        "/api/plans/check", json={"request": request, "candidate": plan.model_dump(mode="json")}
    )
    result = PlanResponse.model_validate(reply.json())
    assert (result.status == "verified") == allowed
    if allowed:
        assert result.plan and result.plan.placements == plan.placements
        bed = result.plan.items[0].snapshot
        assert (bed.left_clearance_cm, bed.right_clearance_cm) == (0, 80)
    else:
        assert result.plan is None and result.reason == "CLEARANCE_BLOCKED"


def test_valid_manual_positions_are_held_exactly_without_model_configuration(
    http: TestClient,
) -> None:
    plan = candidate()
    result = check(http, plan)
    assert result.status == "verified", result.reason
    assert result.plan is not None and result.plan.placements == plan.placements
    assert result.verified_against is not None and result.explanation.state == "verified"
    assert not result.plan.items[0].pinned  # checking exact poses must not turn them into pins
    assert result.total_cents == result.plan.items[0].snapshot.price_cents


@pytest.mark.parametrize("penetration", [0, 1])
def test_wall_and_budget_boundary(http: TestClient, penetration: int) -> None:
    plan = candidate()
    plan.placements[0].x_cm = 600 - plan.items[0].snapshot.w_cm + penetration
    total = plan.items[0].snapshot.price_cents
    result = check(http, plan, budget_cents=total)
    assert (result.status == "verified") == (penetration == 0)
    if penetration:
        assert result.plan is None and "OUT_OF_ROOM" in {f.code for f in result.explanation.facts}
    plan = candidate()
    result = check(http, plan, budget_cents=total - penetration)
    assert (result.status == "verified") == (penetration == 0)
    if penetration:
        deficit = next(f for f in result.explanation.facts if f.code == "OVER_BUDGET")
        assert (deficit.value, deficit.unit) == (1, "cents")


@pytest.mark.parametrize("penetration", [0, 1])
def test_removed_use_margin_does_not_remove_furniture_collision(
    http: TestClient, penetration: int
) -> None:
    plan = candidate("item_clothes_rail")
    p, item = plan.placements[0], plan.items[0]
    room = body()["room"]
    room["obstacles"] = [
        {
            "id": "block",
            "kind": "pillar",
            "x_cm": p.x_cm,
            "y_cm": p.y_cm + item.snapshot.d_cm - penetration,
            "w_cm": 10,
            "d_cm": 10,
            "height_cm": 100,
        }
    ]
    request = body(room=room, profile={"must_haves": []})
    reply = http.post(
        "/api/plans/check", json={"request": request, "candidate": plan.model_dump(mode="json")}
    )
    result = PlanResponse.model_validate(reply.json())
    assert (result.status == "verified") == (penetration == 0), reply.text
    if penetration:
        assert "OBSTACLE_OVERLAP" in {f.code for f in result.explanation.facts}
    else:
        assert result.plan.items[0].snapshot.front_clearance_cm == 0


@pytest.mark.parametrize("penetration", [0, 1])
def test_sloped_roof_boundary(http: TestClient, penetration: int) -> None:
    plan = candidate("item_clothes_rail")
    plan.placements[0].y_cm = 100 - penetration
    room = body()["room"]
    room["sloped_zones"] = [
        {"id": "roof", "wall": 0, "low_height_cm": 12, "full_height_at_cm": 170}
    ]
    request = body(room=room, profile={"must_haves": []})
    result = PlanResponse.model_validate(
        http.post(
            "/api/plans/check", json={"request": request, "candidate": plan.model_dump(mode="json")}
        ).json()
    )
    assert (result.status == "verified") == (penetration == 0), result.reason
    if penetration:
        assert "CEILING_TOO_LOW" in {f.code for f in result.explanation.facts}


def test_forged_facts_budget_snapshot_and_verification_have_no_authority(http: TestClient) -> None:
    plan = candidate()
    result = check(http, plan)
    forged = result.plan.model_copy(deep=True)
    forged.delivery = None
    forged.verification = None
    forged.budget_cents = 99999999
    forged.catalogue_snapshot = "forged_snapshot"
    snapshot = forged.items[0].snapshot
    snapshot.w_cm = snapshot.d_cm = snapshot.height_cm = 1
    snapshot.price_cents = 1
    for index, part in enumerate(snapshot.purchase_lines):
        part.unit_price_cents = 1 if index == 0 else 0
    # Structurally valid counterfeit facts must be overwritten, not used as acceptance.
    forged = Plan.model_validate(forged.model_dump())
    result = check(http, forged)
    assert result.status == "verified"
    assert (
        result.plan.budget_cents == 100000
        and result.plan.items[0].snapshot == plan.items[0].snapshot
    )
    forged.placements[0].x_cm = 599  # fits the counterfeit one-cm footprint only
    result = check(http, forged)
    assert result.status == "not_verified" and result.plan is None


@pytest.mark.parametrize("change", ["move", "rotate", "variant", "remove"])
def test_previous_declared_pin_cannot_be_changed(http: TestClient, change: str) -> None:
    old = check(http, candidate()).plan
    pin = old.items[0].id
    edited = old.model_copy(deep=True)
    edited.delivery = edited.verification = None
    edited.preferences = []
    if change == "move":
        edited.placements[0].x_cm += 1
    elif change == "rotate":
        edited.placements[0].rotation = 90
    elif change == "variant":
        edited.items[0].product_id = "ikea_00457235"
    else:
        edited.items = []
        edited.placements = []
    result = check(
        http, edited, previous={"plan": old.model_dump(mode="json"), "pinned_item_ids": [pin]}
    )
    assert (result.status, result.reason, result.plan) == (
        "user_action_required",
        "pin_changed",
        None,
    )


def test_new_user_pin_and_existing_pin_bind_only_actual_pin_context(http: TestClient) -> None:
    plan = candidate()
    plan.items[0].pinned = True
    result = check(http, plan)
    assert result.status == "verified" and result.plan.items[0].pinned
    from roomcraft_api.manual_planning import check_manual_plan
    from roomcraft_api.planning_routes import check_policy, request_data
    from roomcraft_schema import PlanRequest

    _, _, _, _, as_of = load_real_inputs()
    raw = PlanRequest.model_validate(body(profile={"must_haves": ["desk"]}))
    checked = check_manual_plan(
        request_data(raw, check_policy()), plan, runtime(), now=lambda: as_of
    )
    assert set(checked.outcome.context.pinned_product_ids) == {plan.items[0].id}
    assert checked.outcome.plan.verification.context_hash == checked.outcome.report.context_hash


@pytest.mark.parametrize("change", ["remove", "move", "rotate"])
def test_retained_fixed_owned_furniture_is_protected(http: TestClient, change: str) -> None:
    plan = candidate()
    room = body()["room"]
    own = OwnedItem(
        id="own_desk",
        label="My desk",
        w_cm=40,
        d_cm=40,
        height_cm=60,
        mode="fixed",
        placement={"x_cm": 400, "y_cm": 300, "rotation": 0},
    )
    room["owned_items"] = [own.model_dump(mode="json")]
    if change != "remove":
        plan.items.append(OwnedRef(id=own.id, source="owned", owned_item_id=own.id))
        plan.placements.append(
            ItemPlacement(
                item=own.id,
                x_cm=401 if change == "move" else 400,
                y_cm=300,
                rotation=90 if change == "rotate" else 0,
            )
        )
    result = check(
        http, plan, room=room, owned_items={own.id: {"category": "desk", "access_sides": ["front"]}}
    )
    assert result.status == "invalid_input" and result.plan is None


def test_missing_required_category_and_unknown_colour_variant_are_rejected(
    http: TestClient,
) -> None:
    plan = candidate("item_chair")
    result = check(http, plan)
    assert (result.status, result.reason) == ("selection_rejected", "missing_must_have")
    plan.items[0].product_id = "ikea_99999999"
    result = check(http, plan)
    assert result.reason == "product_unavailable" and result.plan is None


def test_real_colour_variant_is_rebuilt_from_its_exact_source_id(http: TestClient) -> None:
    plan = candidate("item_chair")
    plan.items[0].product_id = "ikea_60446786"  # real black LISABO, with the ash SKU's old facts
    request = body(profile={"must_haves": ["chair"]}, feedback=[])
    result = PlanResponse.model_validate(
        http.post(
            "/api/plans/check", json={"request": request, "candidate": plan.model_dump(mode="json")}
        ).json()
    )
    assert result.status == "verified", result.reason
    assert result.plan.items[0].product_id == "ikea_60446786"
    assert result.shopping_list[0].product_id == "ikea_60446786"
    assert "60446786" in str(result.shopping_list[0].product_url)


def test_stale_manual_room_identity_is_422(http: TestClient) -> None:
    plan = candidate()
    plan.room_revision += 1
    reply = http.post(
        "/api/plans/check", json={"request": body(), "candidate": plan.model_dump(mode="json")}
    )
    assert reply.status_code == 422
    with pytest.raises(ValueError):
        ManualPlanRequest.model_validate(
            {"request": body(), "candidate": plan.model_dump(mode="json")}
        )


def test_id_only_initial_manual_draft_needs_no_catalogue_snapshots(http: TestClient) -> None:
    plan = candidate()
    draft = {
        "id": "manual_draft",
        "room_id": plan.room_id,
        "room_revision": plan.room_revision,
        "items": [
            {
                "id": plan.items[0].id,
                "source": "catalogue",
                "product_id": plan.items[0].product_id,
                "priority": 1,
            }
        ],
        "placements": [p.model_dump(mode="json") for p in plan.placements],
    }
    result = PlanResponse.model_validate(
        http.post(
            "/api/plans/check",
            json={"request": body(profile={"must_haves": ["desk"]}), "candidate": draft},
        ).json()
    )
    assert result.status == "verified" and result.plan.id == "manual_draft"
    assert result.plan.items[0].snapshot == plan.items[0].snapshot
    assert result.plan.placements == plan.placements


def test_stale_passed_verification_cannot_accept_a_changed_manual_position(
    http: TestClient,
) -> None:
    accepted = check(http, candidate()).plan
    accepted.placements[0].x_cm = 599
    assert accepted.verification.passed
    result = check(http, accepted)
    assert result.status == "not_verified" and result.plan is None


def test_missing_manual_position_is_reported_and_never_arranged_automatically(
    http: TestClient,
) -> None:
    plan = candidate()
    plan.placements = []
    result = check(http, plan)
    assert result.plan is None and result.status == "not_verified"
    assert result.reason == "UNPLACED_ITEM" and result.explanation.state == "incomplete"
    assert not result.explanation.facts


def test_valid_owned_only_id_draft_keeps_measured_furniture_and_has_no_purchases(
    http: TestClient,
) -> None:
    room = body()["room"]
    owned = OwnedItem(
        id="own_desk",
        label="Owned desk",
        w_cm=40,
        d_cm=40,
        height_cm=60,
        mode="fixed",
        placement={"x_cm": 400, "y_cm": 300, "rotation": 0},
    )
    room["owned_items"] = [owned.model_dump(mode="json")]
    draft = {
        "id": "manual_owned",
        "room_id": base().room_id,
        "room_revision": base().room_revision,
        "items": [{"id": owned.id, "source": "owned", "owned_item_id": owned.id}],
        "placements": [{"item": owned.id, "x_cm": 400, "y_cm": 300, "rotation": 0}],
    }
    request = body(
        room=room,
        profile={"must_haves": ["desk"]},
        owned_items={owned.id: {"category": "desk", "access_sides": ["front"]}},
    )
    result = PlanResponse.model_validate(
        http.post("/api/plans/check", json={"request": request, "candidate": draft}).json()
    )
    assert result.status == "verified" and result.total_cents == 0 and result.shopping_list == []


def test_current_delivered_basket_cost_overwrites_claimed_free_delivery(http: TestClient) -> None:
    plan = candidate()
    destination = {
        "postal_code": "80331",
        "fulfilment_mode": "delivery",
        "bed_access_profile": "catalogue_default",
    }
    accepted = check(http, plan, destination=destination)
    assert accepted.status == "verified", accepted.reason
    assert accepted.delivery_cents > 0
    forged = accepted.plan.model_copy(deep=True)
    forged.verification = None
    for order in forged.delivery.orders:
        order.fee_cents = 0
    result = check(http, forged, destination=destination, budget_cents=accepted.total_cents - 1)
    assert result.status == "not_verified" and result.plan is None
    assert next(f.value for f in result.explanation.facts if f.code == "OVER_BUDGET") == 1


@pytest.mark.parametrize("penetration", [0, 1])
def test_catalogue_use_clearance_boundary_when_enabled(
    http: TestClient, monkeypatch: pytest.MonkeyPatch, penetration: int
) -> None:
    from roomcraft_api.planning_routes import check_policy

    # This fixed clothes rail has a human-use margin, not a moving mechanism.
    policy = check_policy().model_copy(update={"include_catalogue_use_clearance": True})
    monkeypatch.setattr("roomcraft_api.planning_routes.check_policy", lambda: policy)
    plan = candidate("item_clothes_rail")
    p, item = plan.placements[0], plan.items[0]
    room = body()["room"]
    room["obstacles"] = [
        {
            "id": "block",
            "kind": "pillar",
            "x_cm": p.x_cm,
            "y_cm": p.y_cm + item.snapshot.d_cm + item.snapshot.front_clearance_cm - penetration,
            "w_cm": 10,
            "d_cm": 10,
            "height_cm": 100,
        }
    ]
    request = body(room=room, profile={"must_haves": []})
    reply = http.post(
        "/api/plans/check", json={"request": request, "candidate": plan.model_dump(mode="json")}
    )
    result = PlanResponse.model_validate(reply.json())
    assert (result.status == "verified") == (penetration == 0), reply.text
    if penetration:
        assert "CLEARANCE_BLOCKED" in {f.code for f in result.explanation.facts}


@pytest.mark.parametrize(
    ("gap", "require_walkway", "passes"),
    [(60, True, True), (59, True, False), (59, False, True)],
)
def test_walkway_boundary(
    http: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    gap: int,
    require_walkway: bool,
    passes: bool,
) -> None:
    from roomcraft_api.planning_routes import check_policy

    assert not check_policy().require_walkway
    if require_walkway:
        policy = check_policy().model_copy(update={"require_walkway": True})
        monkeypatch.setattr("roomcraft_api.planning_routes.check_policy", lambda: policy)
    room = body()["room"]
    room["obstacles"] = [
        {
            "id": "top",
            "kind": "pillar",
            "x_cm": 100,
            "y_cm": 0,
            "w_cm": 20,
            "d_cm": 350 - gap,
            "height_cm": 100,
        },
        {
            "id": "bottom",
            "kind": "pillar",
            "x_cm": 100,
            "y_cm": 350,
            "w_cm": 20,
            "d_cm": 150,
            "height_cm": 100,
        },
    ]
    result = check(http, candidate(), room=room)
    assert (result.status == "verified") == passes, result.reason
    if not passes:
        assert "NO_WALKWAY" in {f.code for f in result.explanation.facts}


def test_incomplete_manual_check_withholds_plan_and_numeric_acceptance(
    http: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    from roomcraft_api.planning_routes import check_policy

    policy = check_policy().model_copy(update={"max_grid_nodes": 1, "require_walkway": True})
    monkeypatch.setattr("roomcraft_api.planning_routes.check_policy", lambda: policy)
    result = check(http, candidate())
    assert result.plan is None and result.total_cents is None and result.reason == "GRID_LIMIT"
    assert not result.explanation.facts
