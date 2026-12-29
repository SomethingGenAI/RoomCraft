"""Planning orchestrator: scripted agent -> real catalogue -> solve/recovery -> release check.

The agent turns are authored tool calls (dev fixtures), not live model selections or prompt
quality measurements. Catalogue, vectors and solver are the real ones from the A stack.
"""

import json
import logging
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import replace
from decimal import Decimal

import pytest
from test_agent_loop import ScriptedModel, call
from test_catalogue_rag_flow import load_real_inputs, make_real_candidate

from roomcraft_api import orchestrator
from roomcraft_api.agent_tools import ToolDispatcher, TurnStateError
from roomcraft_api.api_cost import PlanCostLedger
from roomcraft_api.catalogue import validate_catalogue
from roomcraft_api.catalogue_agent import AgentCatalogueSearch
from roomcraft_api.config import Settings
from roomcraft_api.embedding_provider import EmbeddingFailure
from roomcraft_api.llm_client import LLMResult, LLMSpendLimitError, LLMUnavailableError
from roomcraft_api.orchestrator import PlanningInputs, build_context, plan_room
from roomcraft_schema import (
    CatalogueRecommendationRequest,
    KeepFreeZone,
    Obstacle,
    OwnedItem,
    OwnedRef,
    Placement,
    ProductFeedback,
    RecoveryFeedback,
    WindowOpening,
)
from roomcraft_schema.common import footprint
from roomcraft_schema.embeddings import EmbeddingVector
from roomcraft_schema.intake import WishProfile
from roomcraft_solver.checker import report_is_current

# End-to-end planning flow (real catalogue + solver); deselect with -m 'not slow'.
pytestmark = pytest.mark.slow

WISH = "Ein ruhiger Platz zum Lernen, bitte skandinavisch"  # must never reach the request log


class RecordingModel(ScriptedModel):
    """ScriptedModel that also keeps each system prompt it was sent."""

    def __init__(self, turns: list[list[object]]) -> None:
        super().__init__(turns)  # type: ignore[arg-type]
        self.system_prompts: list[str] = []

    def generate(self, contents: object, **kwargs: object) -> LLMResult:
        config = kwargs.get("config")
        self.system_prompts.append(str(getattr(config, "system", "")))
        return super().generate(contents, **kwargs)  # type: ignore[arg-type]


SETTINGS = Settings(_env_file=None, plan_time_limit_s=60, plan_max_candidates=20)


def setup(
    budget_cents: int | None = None,
    embed_query: Callable[[str], EmbeddingVector] | None = None,
) -> tuple[ToolDispatcher, PlanningInputs, list[str]]:
    catalogue, media, recommender, queries, as_of = load_real_inputs()
    room, original, context = make_real_candidate()
    if budget_cents is not None:
        original.budget_cents = budget_cents
    search = AgentCatalogueSearch(
        recommender,
        CatalogueRecommendationRequest(
            catalogue_snapshot=media.catalogue_snapshot,
            preference_revision=1,
            query=queries["scandinavian"],
            feedback=[
                ProductFeedback(product_id="ikea_00457235", variant_id="00457235", vote="like")
            ],
        ),
        embed_query=embed_query or (lambda text: queries[text]),
        postal_code="80331",
        fulfilment_mode="self_transport",
        pickup_store_id="ikea_de_066",
        bed_access_profile="single_left",
        now=lambda: as_of,
    )
    state = search.turn_state_for(WishProfile(must_haves=["bed", "desk"]), room)
    validation = validate_catalogue(
        catalogue,
        as_of=as_of,
        postal_code="80331",
        fulfilment_mode="self_transport",
        pickup_store_id="ikea_de_066",
        bed_access_profile="single_left",
    )
    inputs = PlanningInputs(
        room=room,
        original=original,
        catalogue=catalogue,
        validation=validation,
        policy=context.policy,
        entrance_id=context.entrance_id,
        user_wish=WISH,
    )
    return ToolDispatcher(state, search=search), inputs, [i.product_id for i in original.items]


@pytest.mark.parametrize("version", [2, 7])
def test_measured_room_in_designer_prompt(version: int) -> None:
    dispatcher, inputs, _ = setup()
    placement = Placement(x_cm=120, y_cm=40, rotation=90)
    fixed = OwnedItem(
        id="cupboard",
        label="Cupboard",
        w_cm=80,
        d_cm=45,
        height_cm=150,
        mode="fixed",
        placement=placement,
    )
    movable = fixed.model_copy(update={"id": "movable", "mode": "place_anywhere"})
    unplaced = movable.model_copy(update={"id": "unplaced", "placement": None})
    replaced = fixed.model_copy(update={"id": "replaced", "mode": "replace"})
    window = WindowOpening(
        id="window", kind="window", wall=0, offset_cm=60, width_cm=100, sill_height_cm=90
    )
    radiator = Obstacle(
        id="radiator", kind="radiator", x_cm=60, y_cm=0, w_cm=90, d_cm=10, height_cm=60
    )
    free = KeepFreeZone(id="free", x_cm=30, y_cm=280, w_cm=75, d_cm=160)
    inputs = replace(
        inputs,
        room=inputs.room.model_copy(
            update={
                "owned_items": [fixed, movable, unplaced, replaced],
                "openings": [*inputs.room.openings, window],
                "obstacles": [radiator],
                "keep_free_zones": [free],
            }
        ),
        owned_item_categories={"cupboard": "wardrobe"},
        owned_access_sides={"cupboard": ["front", "right"]},
    )
    model = RecordingModel([])
    planner = orchestrator._Planner(
        model, dispatcher, inputs, SETTINGS.model_copy(update={"agent_prompt_version": version})
    )

    planner.agent_round(inputs.original, 0, None)

    room_data = model.system_prompts[0].split("<room>\n", 1)[1].split("\n</room>", 1)[0]
    room = json.loads(room_data)
    owned = {item["id"]: item for item in room["owned_items"]}
    assert set(owned) == {"cupboard", "movable", "unplaced"}
    assert "placement" not in owned["unplaced"]
    if version == 2:
        assert set(room) == {"openings", "obstacles", "owned_items"}
        assert all(set(item) == {"id", "label", "mode"} for item in owned.values())
        assert room["openings"] == [
            {"id": "entry", "kind": "door"},
            {"id": "window", "kind": "window"},
        ]
        assert room["obstacles"] == [{"id": "radiator", "kind": "radiator"}]
        return

    assert room["outline"] == [point.model_dump() for point in inputs.room.outline]
    assert room["ceiling_height_cm"] == 250
    assert room["entrance_id"] == "entry"
    assert room["openings"] == [opening.model_dump() for opening in inputs.room.openings]
    assert room["obstacles"] == [radiator.model_dump(exclude={"label"})]
    assert room["keep_free_zones"] == [free.model_dump(exclude_none=True)]
    assert owned["cupboard"] == {
        "id": "cupboard",
        "label": "Cupboard",
        "mode": "fixed",
        "placement": {"x_cm": 120, "y_cm": 40, "rotation": 90},
        "w_cm": 80,
        "d_cm": 45,
        "height_cm": 150,
        "category": "wardrobe",
        "access_sides": ["front", "right"],
    }
    assert owned["movable"]["placement"] == owned["cupboard"]["placement"]


def proposal(products: list[str], *, search: bool = True) -> list[list[object]]:
    by_category = {p.id: p.category for p in load_real_inputs()[0].products}
    turns: list[list[object]] = []
    if search:
        turns.append(
            [
                call("search_catalog", category=by_category[key], style="scandinavian", limit=1)
                for key in products
            ]
        )
    turns.append(
        [
            call(
                "propose_selection",
                items=[{"product_id": key, "priority": n + 1} for n, key in enumerate(products)],
            ),
            call(
                "set_layout_preferences",
                preferences=[
                    {"type": "against_wall", "item": products[0], "target": None, "weight": 1}
                ],
            ),
        ]
    )
    return turns


def test_agent_proposal_is_solved_verified_and_released(caplog: pytest.LogCaptureFixture) -> None:
    dispatcher, inputs, products = setup()
    with caplog.at_level(logging.INFO, logger="roomcraft_api.orchestrator"):
        model = ScriptedModel(proposal(products))
        outcome = plan_room(model, dispatcher, inputs, settings=SETTINGS)
    assert outcome.status == "verified" and outcome.released, outcome.reason
    plan = outcome.plan
    assert plan is not None and outcome.report is not None and outcome.report.passed
    assert report_is_current(outcome.report, inputs.room, plan, outcome.context)
    assert plan.budget_cents == inputs.original.budget_cents
    assert plan.total_cents() == 30494
    assert [a.resolved_by for a in outcome.recovery.attempts] == ["initial"]
    log = caplog.text
    assert "planning status=verified" in log and "resolved_by=['initial']" in log
    assert "failed_llm_requests=0" in log
    assert "Lernen" not in log and "skandinavisch" not in log


def test_catalogue_roles_reach_solver_for_a_workstation_request() -> None:
    dispatcher, inputs, products = setup()
    turns = proposal(products[:3])
    turns[-1][-1] = call(
        "set_layout_preferences",
        preferences=[{"type": "near", "item": products[1], "target": products[2], "weight": 3}],
    )
    outcome = plan_room(ScriptedModel(turns), dispatcher, inputs, settings=SETTINGS)
    assert outcome.released and outcome.plan
    poses = {pose.item: pose for pose in outcome.plan.placements}
    desk, chair = poses["item_desk"], poses["item_chair"]
    assert (chair.rotation - desk.rotation) % 360 == 180
    # Check the released footprints independently of the solver's pair objective.
    desk_product, chair_product = (outcome.context.products[key] for key in products[1:3])
    dw, dd = footprint(desk_product.w_cm, desk_product.d_cm, desk.rotation)
    cw, cd = footprint(chair_product.w_cm, chair_product.d_cm, chair.rotation)
    dx, dy = chair.x_cm - desk.x_cm, chair.y_cm - desk.y_cm
    gap = {0: dy - dd, 90: -dx - cw, 180: -dy - cd, 270: dx - dw}[desk.rotation]
    # A grid retry can centre the chair to within half a grid step.
    twice_offset = 2 * dy + cd - dd if desk.rotation % 180 else 2 * dx + cw - dw
    assert inputs.policy.walkway_width_cm <= gap <= 80
    assert abs(twice_offset) <= inputs.policy.grid_cm


def test_corner_request_reaches_solver_without_coordinates() -> None:
    dispatcher, inputs, products = setup()
    turns = proposal(products[:2])
    turns[-1][-1] = call(
        "set_layout_preferences",
        preferences=[{"type": "in_corner", "item": products[0], "target": None, "weight": 5}],
    )
    settings = SETTINGS.model_copy(update={"agent_prompt_version": 3})
    outcome = plan_room(ScriptedModel(turns), dispatcher, inputs, settings=settings)
    assert outcome.released and outcome.plan
    assert outcome.agent_rounds[0].prompt_id == "agent_system.v3"
    pose = next(p for p in outcome.plan.placements if p.item == "item_bed")
    bed = outcome.context.products[products[0]]
    width, depth = footprint(bed.w_cm, bed.d_cm, pose.rotation)
    assert any(
        point.x_cm in (pose.x_cm, pose.x_cm + width)
        and point.y_cm in (pose.y_cm, pose.y_cm + depth)
        for point in inputs.room.outline
    )


def test_rule_removes_the_lowest_priority_optional_item_before_asking_the_agent() -> None:
    # 30494 for all six; without the floor lamp (agent priority 6 = lowest) it is 23996.
    dispatcher, inputs, products = setup(budget_cents=25000)
    model = ScriptedModel(proposal(products))
    outcome = plan_room(model, dispatcher, inputs, settings=SETTINGS)
    assert outcome.status == "verified", outcome.reason
    assert [a.resolved_by for a in outcome.recovery.attempts] == ["initial", "rule"]
    assert outcome.recovery.attempts[1].removed_item_id == "item_floor_lamp"
    assert len(outcome.agent_rounds) == 1  # the rule resolved it; no extra model call


def test_agent_substitution_after_the_rule_keeps_must_haves_and_budget() -> None:
    # Bed and desk are 17999. Removing the lamp (23996) is still over 20000, so the agent is
    # asked once, sees the structured feedback and proposes bed, desk and side table (18998).
    dispatcher, inputs, products = setup(budget_cents=20000)
    bed, desk, side_table = products[0], products[1], products[3]
    model = RecordingModel(proposal(products) + proposal([bed, desk, side_table], search=False))
    outcome = plan_room(model, dispatcher, inputs, settings=SETTINGS)
    assert outcome.status == "verified", outcome.reason
    assert [a.resolved_by for a in outcome.recovery.attempts] == ["initial", "rule", "agent"]
    assert len(outcome.agent_rounds) == 2
    plan = outcome.plan
    assert {i.product_id for i in plan.items} == {bed, desk, side_table}
    assert {i.id for i in plan.items if i.role == "must_have"} == {"item_bed", "item_desk"}
    assert plan.budget_cents == 20000 and plan.total_cents() == 18998
    # The revision prompt carries the solver's codes and item IDs, not measured values.
    first, revision = model.system_prompts[0], model.system_prompts[-1]
    assert "OVER_BUDGET" not in first and "OVER_BUDGET" in revision
    assert "revision round 2 of at most 3" in revision
    assert "239,96" not in revision and "23996" not in revision


@pytest.mark.parametrize("user_selected", [False, True])
def test_budget_retry_keeps_required_desk_and_protects_an_exact_user_choice(
    user_selected: bool,
) -> None:
    # Real catalogue prices, synthetic room and scripted model. Initial basket
    # costs 179.99. Only the automatically picked desk may change to reach 155.
    dispatcher, inputs, products = setup(budget_cents=17000)
    bed, desk = products[:2]
    cheap = "ikea_90493955"
    original = inputs.original.model_copy(deep=True)
    original.items = [original.items[1]] if user_selected else []
    original.placements = []
    original.preferences = []
    inputs = replace(inputs, original=original)
    turns = proposal([bed, desk])
    turns[0][1] = call("search_catalog", category="desk", style="scandinavian", limit=20)
    model = ScriptedModel(turns + proposal([bed, cheap], search=False))
    result = plan_room(model, dispatcher, inputs, settings=SETTINGS)
    assert len(result.agent_rounds) == 2
    if user_selected:
        assert not result.released and result.plan is None
        return
    assert result.released, result.reason
    assert result.plan and result.context and result.report
    assert report_is_current(result.report, inputs.room, result.plan, result.context)
    assert {i.id: i.product_id for i in result.plan.items} == {bed: bed, desk: cheap}
    assert all(i.role == "must_have" for i in result.plan.items)
    assert result.plan.total_cents() == 15500
    assert result.plan.budget_cents == 17000
    assert [a.resolved_by for a in result.recovery.attempts] == ["initial", "agent"]


def test_agent_that_does_not_finish_releases_nothing() -> None:
    dispatcher, inputs, _ = setup()
    outcome = plan_room(ScriptedModel([]), dispatcher, inputs, settings=SETTINGS)
    assert outcome.status == "agent_incomplete" and outcome.plan is None
    assert outcome.recovery is None  # nothing was solved, nothing can be shown


def test_pin_and_pass_on_the_same_product_needs_the_user() -> None:
    # The model cannot unpin or undo a Pass: no model call, no plan, the IDs go to the caller.
    dispatcher, inputs, products = setup()
    dispatcher.state.pinned_product_ids = frozenset({products[2]})
    dispatcher.state.excluded_product_ids = frozenset({products[2]})
    model = ScriptedModel(proposal(products))
    outcome = plan_room(model, dispatcher, inputs, settings=SETTINGS)
    assert outcome.status == "user_action_required" and outcome.plan is None
    assert outcome.reason == "pin_pass_conflict" and outcome.recovery is None
    assert outcome.rejection is not None
    assert outcome.rejection["product_ids"] == [products[2]]
    assert outcome.rejection["recovery"] == "resolve_pin_or_pass"
    assert model.histories == []


def test_unsupported_must_have_stops_before_any_model_call(
    caplog: pytest.LogCaptureFixture,
) -> None:
    # Every proposal would be rejected, so the agent must not spend paid steps on it. The
    # shared dispatcher check (Nam's #33) stops the round before its first model call.
    dispatcher, inputs, products = setup()
    dispatcher.state.unsupported_must_have_categories = frozenset({"shelving"})
    model = ScriptedModel(proposal(products))
    with caplog.at_level(logging.INFO, logger="roomcraft_api.orchestrator"):
        outcome = plan_room(model, dispatcher, inputs, settings=SETTINGS)
    assert outcome.status == "user_action_required" and outcome.plan is None
    assert outcome.reason == "unsupported_must_have" and outcome.recovery is None
    assert outcome.rejection is not None
    assert outcome.rejection["categories"] == ["shelving"]
    assert outcome.rejection["recovery"] == "remove_or_change_must_have"
    assert model.histories == []
    assert [(r.stop_reason, r.steps) for r in outcome.agent_rounds] == [("user_action_required", 0)]
    assert "status=user_action_required" in caplog.text


def test_pass_on_a_product_pinned_only_in_the_trusted_plan_needs_the_user(
    caplog: pytest.LogCaptureFixture,
) -> None:
    # The turn state misses the pin, so the agent finishes; conversion finds the conflict.
    dispatcher, inputs, products = setup()
    inputs.original.items[2].pinned = True
    dispatcher.state.excluded_product_ids = frozenset({products[2]})
    others = [p for p in products if p != products[2]]
    with caplog.at_level(logging.INFO, logger="roomcraft_api.orchestrator"):
        outcome = plan_room(ScriptedModel(proposal(others)), dispatcher, inputs, settings=SETTINGS)
    assert outcome.status == "user_action_required" and outcome.plan is None
    assert outcome.rejection is not None
    assert outcome.rejection["product_ids"] == [products[2]]
    assert "input_rejection=pin_pass_conflict" in caplog.text


def test_failed_substitution_stops_without_a_plan() -> None:
    # Over budget even for bed and desk, and the agent gives up: no partial plan is released.
    dispatcher, inputs, products = setup(budget_cents=15000)
    outcome = plan_room(ScriptedModel(proposal(products)), dispatcher, inputs, settings=SETTINGS)
    assert outcome.status == "not_verified" and outcome.plan is None and not outcome.released
    assert outcome.recovery.status == "needs_substitution"


def test_pinned_item_without_a_verified_position_is_invalid_input() -> None:
    dispatcher, inputs, products = setup()
    inputs.original.items[2].pinned = True  # the chair, but the original plan has no placements
    dispatcher.state.pinned_product_ids = frozenset({products[2]})
    outcome = plan_room(ScriptedModel(proposal(products)), dispatcher, inputs, settings=SETTINGS)
    assert outcome.status == "invalid_input" and "no verified position" in outcome.reason


def test_owned_furniture_needs_access_sides_from_the_caller() -> None:
    _, inputs, _ = setup()
    candidate = inputs.original.model_copy(deep=True)
    candidate.items.append(OwnedRef(id="owned_desk", source="owned", owned_item_id="desk_1"))
    with pytest.raises(ValueError, match="no access sides"):
        build_context(inputs, candidate)


def test_context_comes_from_trusted_input_not_the_proposal() -> None:
    _, inputs, _ = setup()
    context = build_context(inputs, inputs.original)
    assert context.budget_cents == inputs.original.budget_cents
    assert context.catalogue_snapshot == inputs.validation.snapshot_id
    assert set(context.required_item_ids) == {"item_bed", "item_desk"}
    # Every eligible product has access sides, so an agent substitute is checked the same way.
    eligible = {a.product_id for a in inputs.validation.assessments if a.eligible}
    assert eligible <= context.access_sides.keys()


class UnreachableModel:
    def generate(self, contents: object, **kwargs: object) -> LLMResult:
        raise LLMUnavailableError([])


def test_unreachable_model_is_an_unknown_outcome_not_a_failed_plan() -> None:
    dispatcher, inputs, _ = setup()
    outcome = plan_room(UnreachableModel(), dispatcher, inputs, settings=SETTINGS)
    assert outcome.status == "agent_unavailable" and outcome.plan is None


def test_unreachable_model_during_recovery_stops_without_a_plan() -> None:
    dispatcher, inputs, products = setup(budget_cents=20000)
    model = ScriptedModel(proposal(products))
    turns = len(model.turns)
    real = model.generate

    def generate(contents: object, **kwargs: object) -> LLMResult:
        if len(model.histories) >= turns:
            raise LLMUnavailableError([])
        return real(contents, **kwargs)  # type: ignore[arg-type]

    model.generate = generate  # type: ignore[method-assign]
    outcome = plan_room(model, dispatcher, inputs, settings=SETTINGS)
    # Ishani's #36 review: an outage is an unknown outcome, not "no plan fits".
    assert outcome.status == "agent_unavailable" and outcome.plan is None
    assert outcome.reason == "LLMUnavailableError"
    assert outcome.recovery is not None and outcome.recovery.status == "needs_substitution"


def test_substitute_rejected_by_code_is_still_not_verified() -> None:
    # The model answers but gives up: a real "nothing fits", not an outage.
    dispatcher, inputs, products = setup(budget_cents=20000)
    outcome = plan_room(ScriptedModel(proposal(products)), dispatcher, inputs, settings=SETTINGS)
    assert outcome.status == "not_verified" and outcome.plan is None


# --- API spend ledger (ROO-109, Dennis's PR31 R2) ---------------------------------------


class LedgerModel(ScriptedModel):
    """Offers with_ledger like GeminiClient; refuses once the scripted turns are used up."""

    def __init__(self, turns: list[list[object]], *, refuse_after: int) -> None:
        super().__init__(turns)  # type: ignore[arg-type]
        self.refuse_after = refuse_after
        self.bound: list[PlanCostLedger] = []

    def with_ledger(self, ledger: PlanCostLedger) -> "LedgerModel":
        self.bound.append(ledger)
        return self

    def generate(self, contents: object, **kwargs: object) -> LLMResult:
        if len(self.histories) >= self.refuse_after:
            raise LLMSpendLimitError("The API spend allowance is used up", sent=False)
        return super().generate(contents, **kwargs)  # type: ignore[arg-type]


def test_spend_limit_before_the_first_call_releases_nothing(
    caplog: pytest.LogCaptureFixture,
) -> None:
    dispatcher, inputs, products = setup()
    model = LedgerModel(proposal(products), refuse_after=0)
    spend = PlanCostLedger(Decimal("0"))
    with caplog.at_level(logging.INFO, logger="roomcraft_api.orchestrator"):
        outcome = plan_room(model, dispatcher, inputs, settings=SETTINGS, ledger=spend)
    assert model.bound == [spend]  # every agent call goes through the request's ledger
    assert (outcome.status, outcome.reason, outcome.plan) == (
        "spend_limit",
        "PLAN_API_SPEND_LIMIT",
        None,
    )
    assert "ledger_eur=0" in caplog.text


def test_spend_limit_during_recovery_is_reported_as_spend_limit() -> None:
    dispatcher, inputs, products = setup(budget_cents=20000)
    turns = proposal(products)
    model = LedgerModel(turns, refuse_after=len(turns))  # the substitution round is refused
    outcome = plan_room(
        model, dispatcher, inputs, settings=SETTINGS, ledger=PlanCostLedger(Decimal("1"))
    )
    assert outcome.status == "spend_limit" and outcome.plan is None
    assert outcome.recovery is not None and outcome.recovery.status == "needs_substitution"


def test_ledger_needs_a_client_that_can_charge_it() -> None:
    dispatcher, inputs, products = setup()
    with pytest.raises(TypeError, match="with_ledger"):
        plan_room(
            ScriptedModel(proposal(products)),
            dispatcher,
            inputs,
            settings=SETTINGS,
            ledger=PlanCostLedger(Decimal("1")),
        )


# --- Style-search embedding failures (Nam's round-6 review, item 2) ---------------------


def failing_embedding(code: str) -> Callable[[str], EmbeddingVector]:
    def embed(text: str) -> EmbeddingVector:
        raise EmbeddingFailure(code)

    return embed


@pytest.mark.parametrize(
    ("code", "reason"),
    [
        ("PLAN_API_SPEND_LIMIT", "PLAN_API_SPEND_LIMIT"),  # the request's shared ledger
        ("SPEND_LIMIT", "EMBEDDING_SPEND_LIMIT"),  # the embedding producer's own ceiling
    ],
)
def test_embedding_spend_limit_is_reported_as_spend_limit(code: str, reason: str) -> None:
    dispatcher, inputs, products = setup(embed_query=failing_embedding(code))
    model = ScriptedModel(proposal(products))
    outcome = plan_room(model, dispatcher, inputs, settings=SETTINGS)
    assert (outcome.status, outcome.reason, outcome.plan) == ("spend_limit", reason, None)
    assert outcome.recovery is None  # nothing was solved, nothing can be shown
    assert len(model.histories) == 1  # no further model call after the refused search


@pytest.mark.parametrize(
    "code", ["PROVIDER_UNAVAILABLE", "DEADLINE", "MISSING_CREDENTIAL", "COST_CONFIGURATION"]
)
def test_embedding_unavailable_or_misconfigured_is_an_unknown_outcome(code: str) -> None:
    # Not an empty catalogue and not an infeasible room: the typed code stays in the reason.
    dispatcher, inputs, products = setup(embed_query=failing_embedding(code))
    model = ScriptedModel(proposal(products))
    outcome = plan_room(model, dispatcher, inputs, settings=SETTINGS)
    assert (outcome.status, outcome.reason, outcome.plan) == (
        "agent_unavailable",
        f"EmbeddingFailure:{code}",
        None,
    )
    assert outcome.recovery is None and len(model.histories) == 1


def test_embedding_spend_limit_during_recovery_is_reported_as_spend_limit() -> None:
    _, _, _, queries, _ = load_real_inputs()

    def embed(text: str) -> EmbeddingVector:
        if text == "scandinavian":
            return queries[text]
        raise EmbeddingFailure("PLAN_API_SPEND_LIMIT")

    dispatcher, inputs, products = setup(budget_cents=20000, embed_query=embed)
    turns = proposal(products)
    turns.append([call("search_catalog", category="chair", style="industrial", limit=1)])
    outcome = plan_room(ScriptedModel(turns), dispatcher, inputs, settings=SETTINGS)
    assert (outcome.status, outcome.reason, outcome.plan) == (
        "spend_limit",
        "PLAN_API_SPEND_LIMIT",
        None,
    )
    assert outcome.recovery is not None and outcome.recovery.status == "needs_substitution"


def test_embedding_outage_during_recovery_is_an_unknown_outcome() -> None:
    # Same as an unreachable model in recovery (Ishani's #36 review): not "no plan fits".
    _, _, _, queries, _ = load_real_inputs()

    def embed(text: str) -> EmbeddingVector:
        if text == "scandinavian":
            return queries[text]
        raise EmbeddingFailure("PROVIDER_UNAVAILABLE")

    dispatcher, inputs, products = setup(budget_cents=20000, embed_query=embed)
    turns = proposal(products)
    turns.append([call("search_catalog", category="chair", style="industrial", limit=1)])
    outcome = plan_room(ScriptedModel(turns), dispatcher, inputs, settings=SETTINGS)
    assert (outcome.status, outcome.reason, outcome.plan) == (
        "agent_unavailable",
        "EmbeddingFailure:PROVIDER_UNAVAILABLE",
        None,
    )
    assert outcome.recovery is not None and outcome.recovery.status == "needs_substitution"


def test_pin_pass_conflict_during_recovery_needs_the_user(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Optional item in Ishani's review: TurnStateError is a ValueError, but it is a user
    # conflict, not a failed substitution.
    dispatcher, inputs, products = setup(budget_cents=20000)
    real = orchestrator.selection_from_agent
    calls: list[int] = []

    def selection(*args: object, **kwargs: object) -> object:
        calls.append(1)
        if len(calls) > 1:
            raise TurnStateError("pin_pass_conflict", ids=(products[0],))
        return real(*args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(orchestrator, "selection_from_agent", selection)
    model = ScriptedModel(proposal(products) + proposal(products[:2], search=False))
    outcome = plan_room(model, dispatcher, inputs, settings=SETTINGS)
    assert outcome.status == "user_action_required" and outcome.plan is None
    assert outcome.reason == "pin_pass_conflict"
    assert outcome.rejection is not None and outcome.rejection["product_ids"] == [products[0]]


def test_slow_agent_round_cannot_spend_more_than_the_request_time_budget() -> None:
    # Ishani's #36 review: the agent rounds share plan_time_limit_s with the solver.
    dispatcher, inputs, products = setup()
    model = ScriptedModel(proposal(products))
    real = model.generate

    def slow(contents: object, **kwargs: object) -> LLMResult:
        time.sleep(0.3)
        return real(contents, **kwargs)  # type: ignore[arg-type]

    model.generate = slow  # type: ignore[method-assign]
    settings = Settings(_env_file=None, plan_time_limit_s=0.2, plan_max_candidates=20)
    outcome = plan_room(model, dispatcher, inputs, settings=settings)
    assert outcome.status == "agent_incomplete" and outcome.plan is None
    assert outcome.reason == "time_limit"
    assert len(model.histories) == 1  # no model call started after the budget ran out


def test_first_plan_and_edit_have_separate_time_limits() -> None:
    # Hard request ceilings are distinct from the K6 median targets.
    defaults = Settings(_env_file=None)
    assert defaults.plan_time_limit_s == 110 and defaults.plan_edit_time_limit_s == 60
    with pytest.raises(ValueError):
        Settings(_env_file=None, plan_edit_time_limit_s=61)


@pytest.mark.parametrize("extra", [0, 5, 800])
def test_configured_recovery_candidates_reach_the_existing_solver(
    extra: int, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, logger="roomcraft_api.orchestrator")
    dispatcher, inputs, products = setup()
    observed = []
    real_solve = orchestrator.solve_with_recovery

    def solve(*args: object, **kwargs: object) -> object:
        limits = args[3]
        observed.append(
            (
                limits.max_candidates,
                limits.max_recovery_candidates,
                limits.recovery_round_candidates,
            )
        )
        return real_solve(*args, **kwargs)

    monkeypatch.setattr(orchestrator, "solve_with_recovery", solve)
    settings = SETTINGS.model_copy(update={"plan_max_recovery_candidates": extra})
    outcome = plan_room(ScriptedModel(proposal(products)), dispatcher, inputs, settings=settings)
    assert outcome.status == "verified", outcome.reason
    assert observed == [
        (settings.plan_max_candidates, extra, settings.plan_recovery_round_candidates)
    ]
    assert f"solve_candidate_budget={settings.plan_max_candidates + extra}" in caplog.text
    assert "solve_candidates=[" in caplog.text


@pytest.mark.parametrize("fails", [False, True])
def test_substitution_uses_feedback_deadline_and_restores_request_deadline(
    monkeypatch: pytest.MonkeyPatch, fails: bool
) -> None:
    dispatcher, inputs, products = setup()
    planner = orchestrator._Planner(ScriptedModel([]), dispatcher, inputs, SETTINGS)
    scopes = []

    @contextmanager
    def provider_scope(deadline: float) -> Iterator[None]:
        scopes.append(("enter", deadline))
        try:
            yield
        finally:
            scopes.append(("exit", deadline))

    planner.inputs = replace(inputs, substitution_deadline_scope=provider_scope)
    planner.deadline = 200.0
    monkeypatch.setattr(orchestrator.time, "monotonic", lambda: 100.0)
    observed = []

    def round(plan: object, revision_round: int, feedback: dict[str, object] | None) -> object:
        observed.append(planner.deadline)
        if fails:
            raise ValueError("Authored rejected substitution")
        return inputs.original

    monkeypatch.setattr(planner, "agent_round", round)
    feedback = RecoveryFeedback(
        revision_round=1,
        reason="Feasibility is unknown (search_limit)",
        violations=[],
        input_issues=[],
        protected_item_ids=[],
        removable_item_ids=[],
        remaining_time_s=10,
        remaining_candidates=300,
    )
    result = planner.substitute(inputs.original, feedback)
    assert observed == [110.0]
    assert planner.deadline == 200.0
    assert scopes == [("enter", 110.0), ("exit", 110.0)]
    assert (result is None) == fails


def test_environment_search_defaults_reach_the_existing_solver(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for key in (
        "PLAN_MAX_CANDIDATES",
        "PLAN_MAX_RECOVERY_CANDIDATES",
        "PLAN_RECOVERY_ROUND_CANDIDATES",
    ):
        monkeypatch.delenv(key, raising=False)
    settings = Settings(_env_file=None)
    dispatcher, inputs, products = setup()
    real_solve = orchestrator.solve_with_recovery
    observed = []

    def solve(*args: object, **kwargs: object) -> object:
        limits = args[3]
        observed.append(
            (
                limits.max_candidates,
                limits.max_recovery_candidates,
                limits.recovery_round_candidates,
            )
        )
        return real_solve(*args, **kwargs)

    monkeypatch.setattr(orchestrator, "solve_with_recovery", solve)
    outcome = plan_room(ScriptedModel(proposal(products)), dispatcher, inputs, settings=settings)
    assert outcome.status == "verified", outcome.reason
    assert observed == [(200, 800, [200, 300, 300])]
    monkeypatch.setenv("PLAN_MAX_CANDIDATES", "30")
    monkeypatch.setenv("PLAN_MAX_RECOVERY_CANDIDATES", "9")
    monkeypatch.setenv("PLAN_RECOVERY_ROUND_CANDIDATES", "[2,3,4]")
    overridden = Settings(_env_file=None)
    assert overridden.plan_max_candidates == 30
    assert overridden.plan_max_recovery_candidates == 9
    assert overridden.plan_recovery_round_candidates == [2, 3, 4]


def test_explicit_time_limit_overrides_the_first_plan_budget() -> None:
    dispatcher, inputs, products = setup()
    model = ScriptedModel(proposal(products))
    outcome = plan_room(model, dispatcher, inputs, settings=SETTINGS, time_limit_s=0.000001)
    assert outcome.status == "agent_incomplete" and outcome.reason == "time_limit"
    assert model.histories == []


def test_prompt_v2_gets_must_haves_and_catalogue_categories_from_code() -> None:
    dispatcher, inputs, products = setup()
    model = RecordingModel(proposal(products))
    settings = Settings(
        _env_file=None, plan_time_limit_s=60, plan_max_candidates=20, agent_prompt_version=2
    )
    outcome = plan_room(model, dispatcher, inputs, settings=settings)
    assert outcome.status == "verified", outcome.reason
    prompt = model.system_prompts[0]
    assert "<requirements>" in prompt and '"bed": ["bed"]' in prompt
    assert '"desk": ["desk"]' in prompt and '"floor_lamp"' in prompt  # an existing category
    assert outcome.agent_rounds[0].prompt_id == "agent_system.v2"
