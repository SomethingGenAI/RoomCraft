"""Planning orchestrator: scripted agent -> real catalogue -> solve/recovery -> release check.

The agent turns are authored tool calls (dev fixtures), not live model selections or prompt
quality measurements. Catalogue, vectors and solver are the real ones from the A stack.
"""

import logging
import time

import pytest
from test_agent_loop import ScriptedModel, call
from test_catalogue_rag_flow import load_real_inputs, make_real_candidate

from roomcraft_api import orchestrator
from roomcraft_api.agent_tools import ToolDispatcher, TurnStateError
from roomcraft_api.catalogue import validate_catalogue
from roomcraft_api.catalogue_agent import AgentCatalogueSearch
from roomcraft_api.config import Settings
from roomcraft_api.llm_client import LLMResult, LLMUnavailableError
from roomcraft_api.orchestrator import PlanningInputs, build_context, plan_room
from roomcraft_schema import CatalogueRecommendationRequest, OwnedRef, ProductFeedback
from roomcraft_schema.intake import WishProfile
from roomcraft_solver.checker import report_is_current

WISH = "Ein ruhiger Platz zum Lernen, bitte skandinavisch"  # must never reach the request log


class RecordingModel(ScriptedModel):
    """ScriptedModel that also keeps each system prompt it was sent."""

    def __init__(self, turns: list[list[object]]) -> None:
        super().__init__(turns)  # type: ignore[arg-type]
        self.system_prompts: list[str] = []

    def generate(self, contents: object, **kwargs: object) -> LLMResult:
        config = kwargs.get("config")
        self.system_prompts.append(str(getattr(config, "system_instruction", "")))
        return super().generate(contents, **kwargs)  # type: ignore[arg-type]


SETTINGS = Settings(_env_file=None, plan_time_limit_s=60, plan_max_candidates=20)


def setup(budget_cents: int | None = None) -> tuple[ToolDispatcher, PlanningInputs, list[str]]:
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
        embed_query=lambda text: queries[text],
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
    assert "Lernen" not in log and "skandinavisch" not in log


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
