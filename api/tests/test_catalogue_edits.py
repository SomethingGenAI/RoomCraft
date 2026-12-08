"""Development cases through the real catalogue, edit service, placement and verifier."""

import json
from collections.abc import Sequence
from decimal import Decimal

import pytest
from test_agent_loop import call
from test_catalogue_rag_flow import load_real_inputs, make_real_candidate
from test_orchestrator import LedgerModel
from test_planning_service import SETTINGS, FakeProducer, request, runtime

from roomcraft_api import planning_service
from roomcraft_api.api_cost import PlanCostLedger
from roomcraft_api.catalogue_edits import SelectionEdit
from roomcraft_api.llm_client import LLMResult, Usage
from roomcraft_api.manual_planning import check_manual_plan
from roomcraft_api.planning_service import PlanningResult, PreviousPlan, run_planning
from roomcraft_schema import Plan, SolveLimits
from roomcraft_schema.intake import WishProfile
from roomcraft_solver.placement import solve_layout


@pytest.fixture(scope="module")
def starting_plan() -> Plan:
    room, source, ctx = make_real_candidate()
    solved = solve_layout(room, source, ctx, SolveLimits(time_limit_s=10, max_candidates=20))
    assert solved.status == "verified"
    kept = {"item_bed", "item_desk", "item_chair"}
    cropped = solved.plan.model_copy(
        update={
            "verification": None,
            "delivery": None,
            "items": [i for i in solved.plan.items if i.id in kept],
            "placements": [p for p in solved.plan.placements if p.item in kept],
        }
    )
    data, _ = request()
    result = check_manual_plan(data, cropped, runtime(), now=lambda: load_real_inputs()[-1])
    assert result.outcome.released
    return result.outcome.plan


def run_command(
    source: Plan,
    message: str,
    ops: list[dict[str, str]],
    target_products: Sequence[str] = (),
    *,
    pins: frozenset[str] = frozenset({"item_bed"}),
    profile: WishProfile | None = None,
) -> PlanningResult:
    data, _ = request()
    if profile is not None:
        data.profile = profile
    data.previous = PreviousPlan(source, pins, message)
    data.user_wish += "\nChange to the current plan: " + message
    catalogue, _, _, queries, now = load_real_inputs()
    by_id = {p.id: p for p in catalogue.products}
    turns = []
    if target_products:
        turns = [
            [
                call("search_catalog", category=cat, style="scandinavian", limit=20)
                for cat in sorted({by_id[sku].category for sku in target_products})
            ],
            [
                call(
                    "propose_selection",
                    items=[
                        {"product_id": sku, "priority": n}
                        for n, sku in enumerate(target_products, 1)
                    ],
                ),
                call(
                    "set_layout_preferences",
                    preferences=[
                        {
                            "type": "against_wall",
                            "item": target_products[0],
                            "target": None,
                            "weight": 1,
                        }
                    ],
                ),
            ],
            [],  # If the proposal is rejected, end the scripted conversation.
        ]

    class Model(LedgerModel):
        def generate(self, contents: object, **kwargs: object) -> LLMResult:
            if kwargs["purpose"] == "edit":
                return LLMResult(
                    text=json.dumps({"operations": ops, "clarification_question": None}),
                    model="scripted",
                    purpose="edit",
                    usage=Usage(),
                    latency_s=0,
                    used_fallback=False,
                    finish_reason="STOP",
                )
            return super().generate(contents, **kwargs)

    return run_planning(
        data,
        Model(turns, refuse_after=len(turns)),
        runtime=runtime(),
        settings=SETTINGS,
        ledger=PlanCostLedger(Decimal("1")),
        now=lambda: now,
        producer_factory=lambda *args, **kwargs: FakeProducer(queries),
    )


@pytest.mark.parametrize(
    ("message", "ops", "removed", "added"),
    [
        (
            "Add a floor lamp",
            [{"action": "add", "category": "floor_lamp"}],
            set(),
            {"ikea_10559257"},
        ),
        (
            "Remove my chair",
            [{"action": "remove", "item_id": "item_chair"}],
            {"ikea_00457235"},
            set(),
        ),
        (
            "Add a floor lamp but keep my bed",
            [{"action": "add", "category": "floor_lamp"}, {"action": "pin", "item_id": "item_bed"}],
            set(),
            {"ikea_10559257"},
        ),
        (
            "Swap my desk for a smaller one",
            [{"action": "swap", "item_id": "item_desk", "change": "smaller"}],
            {"ikea_59417252"},
            {"ikea_69416884"},
        ),
        (
            "Use a cheaper desk and add a floor lamp",
            [
                {"action": "swap", "item_id": "item_desk", "change": "cheaper"},
                {"action": "add", "category": "floor_lamp"},
            ],
            {"ikea_59417252"},
            {"ikea_69416884", "ikea_10559257"},
        ),
    ],
)
def test_requested_selection_is_actually_delivered(
    starting_plan: Plan, message: str, ops: list[dict[str, str]], removed: set[str], added: set[str]
) -> None:
    original = {i.product_id for i in starting_plan.items}
    expected = original - removed | added
    pins = frozenset() if "keep my bed" in message else frozenset({"item_bed"})
    result = run_command(starting_plan, message, ops, sorted(expected), pins=pins)
    assert result.outcome.released, result.outcome.reason
    plan = result.outcome.plan
    assert {i.product_id for i in plan.items} == expected
    assert plan.verification.passed
    assert plan.budget_cents == starting_plan.budget_cents
    if pins:
        assert next(p for p in plan.placements if p.item == "item_bed") == next(
            p for p in starting_plan.placements if p.item == "item_bed"
        )
    assert len(result.outcome.interpretation_results) == 1


@pytest.mark.parametrize(
    ("message", "ops"),
    [
        ("Remove my chair", [{"action": "remove", "item_id": "item_desk"}]),
        ("Remove my desk", [{"action": "remove", "item_id": "item_desk"}]),
        (
            "Replace my bed with a smaller one",
            [{"action": "swap", "item_id": "item_bed", "change": "smaller"}],
        ),
        (
            "Swap the desk for a smaller one",
            [{"action": "swap", "item_id": "item_desk", "change": "larger"}],
        ),
        ("Add a chair", [{"action": "add", "category": "bed"}]),
        ("Add two lamps", [{"action": "add", "category": "floor_lamp"}]),
        (
            "Replace my desk with a smaller floor lamp",
            [{"action": "swap", "item_id": "item_desk", "change": "smaller"}],
        ),
        (
            "Replace my desk with a cheaper floor lamp",
            [{"action": "swap", "item_id": "item_desk", "change": "cheaper"}],
        ),
    ],
)
def test_wrong_target_operation_or_protected_item_never_releases(
    starting_plan: Plan, message: str, ops: list[dict[str, str]]
) -> None:
    outcome = run_command(starting_plan, message, ops).outcome
    assert outcome.status == "user_action_required" and outcome.plan is None


def test_agent_cannot_propose_original_basket_for_an_add(starting_plan: Plan) -> None:
    outcome = run_command(
        starting_plan,
        "Add a floor lamp",
        [{"action": "add", "category": "floor_lamp"}],
        [i.product_id for i in starting_plan.items],
    ).outcome
    assert not outcome.released
    assert any("edit_not_applied" in turn.rejections for turn in outcome.agent_rounds)


def test_recovery_cannot_release_source_layout_after_losing_the_edit(
    starting_plan: Plan, monkeypatch: pytest.MonkeyPatch
) -> None:
    data, _ = request()
    known = check_manual_plan(data, starting_plan, runtime(), now=lambda: load_real_inputs()[-1])
    assert known.outcome.released
    monkeypatch.setattr(planning_service, "plan_room", lambda *args, **kwargs: known.outcome)
    result = run_command(
        starting_plan, "Add a floor lamp", [{"action": "add", "category": "floor_lamp"}]
    )
    assert result.outcome.status == "not_verified"
    assert result.outcome.plan is result.explanation is None


def test_each_new_product_satisfies_only_one_requested_operation() -> None:
    edit = SelectionEdit(
        frozenset({"bed"}), (frozenset({"desk_a", "desk_b"}), frozenset({"desk_a"}))
    )
    assert edit.matches({"bed", "desk_a", "desk_b"})
    assert not edit.matches({"bed", "desk_a"})
    assert not edit.matches({"bed", "desk_a", "chair"})
    assert not edit.matches({"desk_a", "desk_b"})


def test_smaller_swap_never_accepts_same_or_larger_desk(starting_plan: Plan) -> None:
    from roomcraft_api.catalogue import validate_catalogue
    from roomcraft_api.catalogue_edits import selection_edit
    from roomcraft_api.llm_tasks import EditCommand, EditDecision

    loaded = runtime()
    validation = validate_catalogue(
        loaded.catalogue,
        postal_code="80331",
        as_of=load_real_inputs()[-1],
        fulfilment_mode="self_transport",
        pickup_store_id="ikea_de_066",
        bed_access_profile="single_left",
    )
    parsed = EditCommand.model_validate(
        {"operations": [{"action": "swap", "change": "smaller", "item_id": "item_desk"}]}
    )
    edit = selection_edit(
        EditDecision(parsed, (), ()),
        "swap my desk for a smaller one",
        starting_plan,
        frozenset(),
        loaded.catalogue,
        validation,
    )
    assert edit.choices[0] >= {"ikea_69416884", "ikea_90493955"}
    assert not edit.choices[0].intersection({"ikea_59417252", "ikea_10571532"})


def test_removing_last_optional_product_returns_verified_empty_basket(starting_plan: Plan) -> None:
    data, _ = request()
    data.profile = WishProfile()
    chair_only = starting_plan.model_copy(
        update={
            "verification": None,
            "delivery": None,
            "items": [i for i in starting_plan.items if i.id == "item_chair"],
            "placements": [p for p in starting_plan.placements if p.item == "item_chair"],
        }
    )
    before = check_manual_plan(data, chair_only, runtime(), now=lambda: load_real_inputs()[-1])
    assert before.outcome.released
    after = run_command(
        before.outcome.plan,
        "remove my chair",
        [{"action": "remove", "item_id": "item_chair"}],
        pins=frozenset(),
        profile=data.profile,
    ).outcome
    assert after.released, after.reason
    assert not after.plan.items and after.plan.verification.total_cents == 0
