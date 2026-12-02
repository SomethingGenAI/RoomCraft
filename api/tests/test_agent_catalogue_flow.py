"""Scripted existing agent round → real catalogue → trusted selection → independent solve."""

from datetime import UTC, datetime, timedelta

import pytest
from test_agent_loop import ScriptedModel, call
from test_catalogue_rag_flow import load_real_inputs, make_real_candidate

from roomcraft_api.agent_loop import run_agent_round
from roomcraft_api.agent_selection import selection_from_agent
from roomcraft_api.agent_tools import ProposeSelectionArgs, ToolDispatcher, TurnState
from roomcraft_api.catalogue import validate_catalogue
from roomcraft_api.catalogue_agent import AgentCatalogueSearch
from roomcraft_api.config import Settings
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
from roomcraft_solver.checker import report_is_current
from roomcraft_solver.placement import solve_layout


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
