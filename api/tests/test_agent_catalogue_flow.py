"""Scripted existing agent round → real catalogue → trusted selection → independent solve."""

from datetime import UTC, datetime, timedelta

import pytest
from test_agent_loop import ScriptedModel, call
from test_catalogue_rag_flow import load_real_inputs, make_real_candidate

from roomcraft_api.agent_loop import run_agent_round
from roomcraft_api.agent_selection import selection_from_agent
from roomcraft_api.agent_tools import (
    ProposeSelectionArgs,
    ToolDispatcher,
    TurnState,
    TurnStateError,
    turn_state_for,
)
from roomcraft_api.catalogue import validate_catalogue
from roomcraft_api.catalogue_agent import AgentCatalogueSearch
from roomcraft_api.catalogue_quotes import resolve_delivery
from roomcraft_api.config import Settings
from roomcraft_api.intake.catalogue_terms import catalogue_terms
from roomcraft_schema import (
    CatalogueFile,
    CatalogueRecommendationRequest,
    Plan,
    ProductFeedback,
    Room,
    SolveLimits,
    VerificationContext,
)
from roomcraft_schema.catalogue import CatalogueValidation
from roomcraft_schema.commerce import PurchaseIdentity
from roomcraft_schema.intake import WishProfile
from roomcraft_schema.plan import Verification
from roomcraft_solver.checker import report_is_current, verify_plan
from roomcraft_solver.placement import solve_layout
from roomcraft_solver.recovery import solve_with_recovery

# End-to-end planning flow (real catalogue + solver); deselect with -m 'not slow'.
pytestmark = pytest.mark.slow


def flow() -> tuple[Room, Plan, VerificationContext, TurnState, CatalogueFile, CatalogueValidation]:
    catalogue, media, recommender, queries, as_of = load_real_inputs()
    room, original, context = make_real_candidate()
    request = CatalogueRecommendationRequest(
        catalogue_snapshot=media.catalogue_snapshot,
        preference_revision=1,
        query=queries["scandinavian"],
        feedback=[ProductFeedback(product_id="ikea_00457235", variant_id="00457235", vote="like")],
    )
    search = AgentCatalogueSearch(
        recommender,
        request,
        embed_query=lambda text: queries[text],
        postal_code="80331",
        fulfilment_mode="self_transport",
        pickup_store_id="ikea_de_066",
        bed_access_profile="single_left",
        now=lambda: as_of,
    )
    by_id = {product.id: product.category for product in catalogue.products}
    chosen = [item.product_id for item in original.items]
    from roomcraft_schema.intake import WishProfile

    state = search.turn_state_for(WishProfile(must_haves=["bed", "desk"]), room)
    dispatcher = ToolDispatcher(state, search=search)
    # Authored tool calls, not a live model selection or a prompt-quality measurement.
    model = ScriptedModel(
        [
            [
                call("search_catalog", category=by_id[key], style="scandinavian", limit=1)
                for key in chosen
            ],
            [
                call(
                    "propose_selection",
                    items=[
                        {"product_id": key, "priority": rank + 1} for rank, key in enumerate(chosen)
                    ],
                )
            ],
            [
                call(
                    "set_layout_preferences",
                    preferences=[
                        {"type": "against_wall", "item": chosen[0], "target": None, "weight": 1}
                    ],
                )
            ],
        ]
    )
    result = run_agent_round(
        model, dispatcher, "Authored dev tool script.", settings=Settings(_env_file=None)
    )
    assert result.complete and not result.rejections
    validation = validate_catalogue(
        catalogue,
        as_of=as_of,
        postal_code="80331",
        fulfilment_mode="self_transport",
        pickup_store_id="ikea_de_066",
        bed_access_profile="single_left",
    )
    return room, original, context, state, catalogue, validation


def test_existing_agent_proposal_reaches_independent_solver() -> None:
    room, original, context, state, catalogue, validation = flow()
    candidate = selection_from_agent(state, original, catalogue, validation)
    assert candidate.budget_cents == original.budget_cents
    assert candidate.verification is None and not candidate.placements
    # Agent priority 1 stays 1: the revision rule drops the highest number first.
    assert candidate.items[0].priority < candidate.items[-1].priority
    assert candidate.preferences[0].item == original.items[0].id
    result = solve_layout(room, candidate, context, SolveLimits(time_limit_s=15, max_candidates=20))
    assert result.status == "verified", result.reason
    assert report_is_current(result.report, room, result.plan, context)
    assert result.plan.total_cents() == 30494


@pytest.mark.parametrize("index", [0, -1])
def test_agent_cannot_remove_original_must_have_or_pin(index: int) -> None:
    _, original, _, state, catalogue, validation = flow()
    original.items[index].pinned = index == -1
    removed = original.items[index].product_id
    state.selection = ProposeSelectionArgs(
        items=[i for i in state.selection.items if i.product_id != removed]
    )
    with pytest.raises(ValueError, match="pinned or must-have"):
        selection_from_agent(state, original, catalogue, validation)


@pytest.mark.parametrize(
    "blocked",
    ["pin", "retained", "without_budget_error", "category", "access", "more_expensive", "pass"],
)
def test_retry_cannot_relabel_a_required_item_or_evade_user_choices(blocked: str) -> None:
    _, original, _, state, catalogue, validation = flow()
    desk = original.items[1]
    new = {
        "category": "ikea_10605424",  # cheaper chair
        "more_expensive": "ikea_10571532",
    }.get(blocked, "ikea_90493955")
    state.selection.items[1].product_id = new
    state.seen_product_ids = state.seen_product_ids | {new}
    if blocked == "pin":
        desk.pinned = True
    elif blocked == "retained":
        state.retained_product_ids = frozenset({desk.product_id})
    elif blocked == "access":
        next(a for a in validation.assessments if a.product_id == new).access_sides = ["left"]
    elif blocked == "pass":
        state.excluded_product_ids = frozenset({new})
    allowed = frozenset() if blocked == "without_budget_error" else frozenset({desk.id})
    with pytest.raises(ValueError, match="pinned or must-have|excluded product"):
        selection_from_agent(state, original, catalogue, validation, budget_retry_slots=allowed)


def test_agent_selection_cannot_bypass_expired_facts() -> None:
    _, original, _, state, catalogue, validation = flow()
    validation = validate_catalogue(
        catalogue,
        as_of=datetime.now(UTC) + timedelta(days=365),
        postal_code="80331",
        fulfilment_mode="self_transport",
        pickup_store_id="ikea_de_066",
        bed_access_profile="single_left",
    )
    with pytest.raises(ValueError, match="currently ineligible"):
        selection_from_agent(state, original, catalogue, validation)


def test_previously_seen_then_passed_product_is_rejected_again() -> None:
    _, original, _, state, catalogue, validation = flow()
    passed = state.selection.items[-1].product_id
    state.excluded_product_ids = frozenset({passed})
    dispatcher = ToolDispatcher(state)
    result = dispatcher.dispatch("propose_selection", state.selection.model_dump())
    assert result["reason"] == "excluded_product" and result["product_ids"] == [passed]
    with pytest.raises(ValueError, match="currently excluded"):
        selection_from_agent(state, original, catalogue, validation)


def test_previously_seen_then_disliked_attribute_is_rechecked() -> None:
    _, original, _, state, catalogue, validation = flow()
    product = next(p for p in catalogue.products if p.id == state.selection.items[-1].product_id)
    state.disliked_attribute_tags = frozenset({product.style_tags[0]})
    result = ToolDispatcher(state).dispatch("propose_selection", state.selection.model_dump())
    assert result["reason"] == "disliked_product"
    with pytest.raises(ValueError, match="currently disliked"):
        selection_from_agent(state, original, catalogue, validation)


@pytest.mark.parametrize("state_has_pin", [True, False])
def test_conversion_rechecks_pass_against_trusted_original_pin(state_has_pin: bool) -> None:
    _, original, _, state, catalogue, validation = flow()
    item = original.items[-1]
    item.pinned = True
    state.pinned_product_ids = frozenset({item.product_id}) if state_has_pin else frozenset()
    state.excluded_product_ids = frozenset({item.product_id})
    with pytest.raises(TurnStateError) as caught:
        selection_from_agent(state, original, catalogue, validation)
    assert caught.value.as_result()["reason"] == "pin_pass_conflict"
    assert caught.value.as_result()["product_ids"] == [item.product_id]
    assert original.items[-1].pinned  # neither conversion nor the model can unpin


def test_user_unpins_optional_item_then_passes_it_and_reverifies_remaining_plan() -> None:
    room, original, context, state, catalogue, validation = flow()
    solved = solve_layout(room, original, context, SolveLimits(time_limit_s=15, max_candidates=20))
    assert solved.status == "verified"
    original = solved.plan
    item = original.items[-1]
    assert item.role == "optional"
    item.pinned = True
    context.pinned_placements = [p for p in original.placements if p.item == item.id]
    context.pinned_product_ids = {item.id: item.product_id}
    context.pinned_assemblies = {
        item.id: [
            PurchaseIdentity(product_id=p.product_id, quantity=p.quantity)
            for p in item.snapshot.purchase_lines
        ]
    }
    old_report = verify_plan(room, original, context)
    assert old_report.passed
    original.verification = Verification(
        passed=True,
        checker_version=old_report.checker_version,
        checked_at=old_report.checked_at,
        input_hash=old_report.input_hash,
        total_cents=old_report.total_cents,
    )
    assert report_is_current(old_report, room, original, context)

    # Caller records an explicit user unpin. Pass alone must never perform this edit.
    unpinned = original.model_copy(deep=True)
    unpinned.items[-1].pinned = False
    profile = WishProfile(must_haves=["bed", "desk"])
    available = {p.category for p in catalogue.products}
    fresh = turn_state_for(
        profile,
        catalogue_terms(profile, available=available),
        room,
        excluded_product_ids=frozenset({item.product_id}),
        catalogue_categories=available,
    )
    fresh.seen_product_ids = state.seen_product_ids - {item.product_id}
    fresh.product_categories = state.product_categories.copy()
    proposal = {
        "items": [p.model_dump() for p in state.selection.items if p.product_id != item.product_id]
    }
    dispatcher = ToolDispatcher(fresh)
    assert dispatcher.dispatch("propose_selection", proposal)["status"] == "received"
    assert (
        dispatcher.dispatch(
            "set_layout_preferences",
            {
                "preferences": [
                    {"type": "against_wall", "item": unpinned.items[0].product_id, "weight": 1}
                ]
            },
        )["status"]
        == "received"
    )
    candidate = selection_from_agent(fresh, unpinned, catalogue, validation)
    assert item.product_id not in [p.product_id for p in candidate.items]
    assert (
        candidate.verification is None and not candidate.placements and candidate.delivery is None
    )
    assert candidate.budget_cents == original.budget_cents
    context.pinned_placements = []
    context.pinned_product_ids = {}
    context.pinned_assemblies = {}
    context.access_sides.pop(item.id)
    context.delivery = resolve_delivery(candidate, validation)
    assert not report_is_current(old_report, room, candidate, context)
    result = solve_layout(room, candidate, context, SolveLimits(time_limit_s=15, max_candidates=20))
    assert result.status == "verified", result.reason
    assert report_is_current(result.report, room, result.plan, context)
    assert result.plan.total_cents() < original.total_cents()
    assert original.items[-1].pinned  # the original trusted state was preserved


def test_unpinning_does_not_allow_model_to_drop_original_must_have() -> None:
    _, original, _, state, catalogue, validation = flow()
    item = original.items[0]
    assert item.role == "must_have"
    item.pinned = False  # user unpin changes placement protection, not the must-have role
    state.selection = ProposeSelectionArgs(
        items=[i for i in state.selection.items if i.product_id != item.product_id]
    )
    with pytest.raises(ValueError, match="pinned or must-have"):
        selection_from_agent(state, original, catalogue, validation)


def test_rule_recovery_drops_agents_least_important_optional_item_first() -> None:
    room, original, context, state, catalogue, validation = flow()
    original.budget_cents = context.budget_cents = 25000
    candidate = selection_from_agent(state, original, catalogue, validation)

    def no_agent_substitution(*_: object) -> None:
        raise AssertionError("Rule must resolve this case without another agent round")

    recovery = solve_with_recovery(
        room,
        candidate,
        context,
        SolveLimits(time_limit_s=15, max_candidates=20),
        substitute=no_agent_substitution,
        delivery_resolver=lambda plan, _remaining: resolve_delivery(plan, validation),
    )
    assert recovery.status == "verified"
    assert [a.resolved_by for a in recovery.attempts] == ["initial", "rule"]
    assert recovery.attempts[1].removed_item_id == "item_floor_lamp"
    result = recovery.attempts[-1].result
    assert result.plan.budget_cents == 25000 and result.plan.total_cents() == 23996
    assert {i.id for i in result.plan.items if i.role == "must_have"} == {"item_bed", "item_desk"}
    final_context = context.model_copy(deep=True)
    final_context.delivery = resolve_delivery(result.plan, validation)
    assert report_is_current(result.report, room, result.plan, final_context)
    assert verify_plan(room, result.plan, final_context).passed
