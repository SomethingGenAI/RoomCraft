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

pytestmark = pytest.mark.slow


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
    ops: list[dict[str, str]] | str,
    target_products: Sequence[str] = (),
    *,
    pins: frozenset[str] = frozenset({"item_bed"}),
    profile: WishProfile | None = None,
) -> PlanningResult:
    """``ops`` is the interpreter's operations, or raw (possibly invalid) edit output."""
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
                    text=ops
                    if isinstance(ops, str)
                    else json.dumps({"operations": ops, "clarification_question": None}),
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


# --- PR #68 review regressions -----------------------------------------------------------


def edit_for(
    source: Plan,
    message: str,
    ops: list[dict[str, str]],
    *,
    pins: frozenset[str] = frozenset(),
    excluded: frozenset[str] = frozenset(),
) -> SelectionEdit:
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
    parsed = EditCommand.model_validate({"operations": ops})
    return selection_edit(
        EditDecision(parsed, (), ()),
        message,
        source,
        pins,
        loaded.catalogue,
        validation,
        excluded,
    )


PLAN_CATEGORIES = {"bed", "desk", "chair"}


@pytest.mark.parametrize(
    ("message", "signal"),
    [
        ("Put the desk next to the window", "none"),
        ("Try a different arrangement", "none"),
        ("not cheaper, just move chair", "none"),
        ("Never mind the wardrobe, move the desk", "none"),
        ("Rotate the bed", "none"),
        ("Move the desk without moving the bed", "none"),
        ("A layout without a desk", "strong"),
        ("Put a lamp by the bed", "weak"),
        ("Add a floor lamp", "strong"),
        ("Use a cheaper desk", "strong"),
        ("I'd like another desk", "strong"),
        ("Get rid of the chair", "strong"),
    ],
)
def test_edit_routing_is_decided_in_code(message: str, signal: str) -> None:
    from roomcraft_api.catalogue_edits import edit_signal

    categories = set(runtime().recommender.catalogue_categories)
    assert edit_signal(message, PLAN_CATEGORIES, categories) == signal


@pytest.mark.parametrize(
    "message", ["not cheaper, just move chair", "Put the desk next to the window"]
)
def test_layout_edits_reach_the_planner_without_an_interpreter_call(
    starting_plan: Plan, message: str
) -> None:
    kept = sorted(i.product_id for i in starting_plan.items)
    # Scripted interpreter output would be refused; it must never be requested.
    result = run_command(starting_plan, message, "not json", kept)
    assert result.outcome.released, result.outcome.reason
    assert result.outcome.interpretation_results == []
    assert result.outcome.failed_interpretation_requests == 0
    assert result.outcome.agent_rounds
    plan = result.outcome.plan
    assert next(p for p in plan.placements if p.item == "item_bed") == next(
        p for p in starting_plan.placements if p.item == "item_bed"
    )


def test_failed_interpretation_of_a_weak_signal_falls_back_and_is_counted(
    starting_plan: Plan,
) -> None:
    kept = sorted(i.product_id for i in starting_plan.items)
    outcome = run_command(starting_plan, "Put a lamp by the bed", "not json", kept).outcome
    assert outcome.released, outcome.reason
    assert outcome.agent_rounds
    assert outcome.interpretation_results or outcome.failed_interpretation_requests


def test_failed_interpretation_of_an_explicit_change_stays_blocked(starting_plan: Plan) -> None:
    outcome = run_command(starting_plan, "Add a floor lamp", "not json").outcome
    assert not outcome.released and outcome.plan is None
    assert outcome.agent_rounds == []


@pytest.mark.parametrize(
    ("message", "ops"),
    [
        ("Add a floor lamp next to the bed", [{"action": "add", "category": "floor_lamp"}]),
        ("Add a lamp beside my desk", [{"action": "add", "category": "floor_lamp"}]),
        ("Remove the desk chair", [{"action": "remove", "item_id": "item_chair"}]),
        ("Remove the chair next to the desk", [{"action": "remove", "item_id": "item_chair"}]),
        (
            "Replace my chair with a cheaper desk chair",
            [{"action": "swap", "item_id": "item_chair", "change": "cheaper"}],
        ),
        ("Add a cheaper floor lamp", [{"action": "add", "category": "floor_lamp"}]),
        ("Add a smaller floor lamp", [{"action": "add", "category": "floor_lamp"}]),
        ("Add a floor lamp with 3 settings", [{"action": "add", "category": "floor_lamp"}]),
        (
            "Add two floor lamps",
            [
                {"action": "add", "category": "floor_lamp"},
                {"action": "add", "category": "floor_lamp"},
            ],
        ),
        (
            "Add floor lamps",
            [
                {"action": "add", "category": "floor_lamp"},
                {"action": "add", "category": "floor_lamp"},
            ],
        ),
    ],
)
def test_locations_compound_names_and_comparatives_are_not_extra_requests(
    starting_plan: Plan, message: str, ops: list[dict[str, str]]
) -> None:
    edit = edit_for(starting_plan, message, ops)
    assert len(edit.choices) == sum(op["action"] != "remove" for op in ops)


@pytest.mark.parametrize(
    ("message", "count"),
    [
        ("Add a floor lamp", 2),
        ("Add an armchair", 2),
        ("Add one floor lamp", 2),
        ("Add two floor lamps", 1),
    ],
)
def test_add_count_follows_the_request(starting_plan: Plan, message: str, count: int) -> None:
    from roomcraft_api.catalogue_edits import UnclearEdit

    category = "armchair" if "armchair" in message else "floor_lamp"
    with pytest.raises(UnclearEdit, match="how many"):
        edit_for(starting_plan, message, [{"action": "add", "category": category}] * count)


def test_edit_choices_skip_products_the_user_passed_on(starting_plan: Plan) -> None:
    from roomcraft_api.catalogue_edits import UnclearEdit

    swap = [{"action": "swap", "item_id": "item_desk", "change": "smaller"}]
    choices = edit_for(starting_plan, "Swap my desk for a smaller one", swap).choices[0]
    passed = edit_for(
        starting_plan, "Swap my desk for a smaller one", swap, excluded=frozenset({"ikea_69416884"})
    ).choices[0]
    assert passed == choices - {"ikea_69416884"}
    with pytest.raises(UnclearEdit, match="No eligible"):
        edit_for(starting_plan, "Swap my desk for a smaller one", swap, excluded=choices)


def test_kept_product_the_user_passed_on_stops_before_the_agent(starting_plan: Plan) -> None:
    from roomcraft_api.catalogue_edits import UnclearEdit

    chair = next(i.product_id for i in starting_plan.items if i.id == "item_chair")
    add = [{"action": "add", "category": "floor_lamp"}]
    with pytest.raises(UnclearEdit, match="passed on"):
        edit_for(starting_plan, "Add a floor lamp", add, excluded=frozenset({chair}))
    # A pinned product stays in the starting plan, so it needs no proposal.
    edit_for(
        starting_plan,
        "Add a floor lamp",
        add,
        pins=frozenset({"item_chair"}),
        excluded=frozenset({chair}),
    )


def test_a_verified_edit_finishing_after_the_deadline_is_released(
    starting_plan: Plan, monkeypatch: pytest.MonkeyPatch
) -> None:
    import time
    from types import SimpleNamespace

    data, _ = request()
    without_chair = starting_plan.model_copy(
        update={
            "verification": None,
            "delivery": None,
            "items": [i for i in starting_plan.items if i.id != "item_chair"],
            "placements": [p for p in starting_plan.placements if p.item != "item_chair"],
        }
    )
    known = check_manual_plan(data, without_chair, runtime(), now=lambda: load_real_inputs()[-1])
    assert known.outcome.released

    def late_plan(*args: object, **kwargs: object) -> object:
        # The solver used its whole time limit; release checks run after the deadline.
        later = time.monotonic() + 3600
        monkeypatch.setattr(planning_service, "time", SimpleNamespace(monotonic=lambda: later))
        return known.outcome

    monkeypatch.setattr(planning_service, "plan_room", late_plan)
    result = run_command(
        starting_plan, "Remove my chair", [{"action": "remove", "item_id": "item_chair"}]
    )
    assert result.outcome.released, result.outcome.reason


def test_a_wrong_target_without_an_action_verb_is_never_released(starting_plan: Plan) -> None:
    # Nam's review probe on #68: "different desk" is a strong signal without a listed verb.
    bed_desk = [i.product_id for i in starting_plan.items if i.id in {"item_bed", "item_desk"}]
    outcome = run_command(
        starting_plan,
        "Get me a different desk",
        [{"action": "remove", "item_id": "item_chair"}],
        bed_desk,
    ).outcome
    assert outcome.status == "user_action_required" and outcome.plan is None
    assert outcome.agent_rounds == []


@pytest.mark.parametrize(
    ("message", "ops", "accepted"),
    [
        (
            "Get me a different desk",
            [{"action": "swap", "item_id": "item_desk", "change": "different_style"}],
            True,
        ),
        ("Put a lamp by the bed", [{"action": "add", "category": "floor_lamp"}], True),
        # The bed is only named as a location, never as the piece to change.
        ("Put a lamp by the bed", [{"action": "remove", "item_id": "item_bed"}], False),
        ("Get me a different desk", [{"action": "add", "category": "floor_lamp"}], False),
    ],
)
def test_operations_without_an_action_verb_must_name_their_target(
    starting_plan: Plan, message: str, ops: list[dict[str, str]], accepted: bool
) -> None:
    from roomcraft_api.catalogue_edits import UnclearEdit

    if accepted:
        edit_for(starting_plan, message, ops)
    else:
        with pytest.raises(UnclearEdit, match="Confirm each requested"):
            edit_for(starting_plan, message, ops)
