"""Cheap edits reuse shared preflight and the current request's source authority."""

from decimal import Decimal

import pytest
from test_catalogue_rag_flow import load_real_inputs, make_real_candidate
from test_planning_service import SETTINGS, request, runtime

from roomcraft_api.api_cost import PlanCostLedger
from roomcraft_api.llm_client import LLMResult
from roomcraft_api.planning_service import PlanRequestData, PreviousPlan, run_planning
from roomcraft_schema import ProductFeedback, SolveLimits
from roomcraft_schema.intake import WishProfile
from roomcraft_solver.placement import solve_layout


@pytest.mark.parametrize("failure", ["unsupported", "owned", "feedback_variant", "pin_pass"])
def test_cheaper_edit_uses_shared_zero_model_preflight(failure: str) -> None:
    data, _ = request()
    room, previous, context = make_real_candidate()
    solved = solve_layout(room, previous, context, SolveLimits(time_limit_s=10, max_candidates=20))
    assert solved.status == "verified"
    previous = solved.plan
    bed = next(item for item in previous.items if item.id == "item_bed")
    data.previous = PreviousPlan(previous, frozenset({bed.id}), "use a cheaper desk")
    if failure == "unsupported":
        data.profile = WishProfile(must_haves=["wardrobe"])
    elif failure == "owned":
        data.owned_item_categories = {"not_measured": "bed"}
    elif failure == "feedback_variant":
        data.feedback = [
            ProductFeedback(product_id=bed.product_id, variant_id="wrong", vote="like")
        ]
    else:
        data.feedback = [
            ProductFeedback(
                product_id=bed.product_id,
                variant_id=bed.product_id.removeprefix("ikea_"),
                vote="pass",
            )
        ]
    calls = []

    class Forbidden:
        def with_ledger(self, ledger: PlanCostLedger) -> "Forbidden":
            return self

        def generate(self, *args: object, **kwargs: object) -> LLMResult:
            calls.append(True)
            raise AssertionError("known invalid cheaper edit must not call the model")

    _, _, _, _, as_of = load_real_inputs()
    result = run_planning(
        data,
        Forbidden(),
        runtime=runtime(),
        settings=SETTINGS,
        ledger=PlanCostLedger(Decimal("1")),
        now=lambda: as_of,
    )
    assert not result.outcome.released and result.outcome.plan is None
    assert calls == []


def desk_edit() -> PlanRequestData:
    data, _ = request(profile=WishProfile(must_haves=["desk"]))
    room, candidate, context = make_real_candidate()
    solved = solve_layout(room, candidate, context, SolveLimits(time_limit_s=10, max_candidates=20))
    assert solved.status == "verified"
    previous = solved.plan
    previous.items = [item for item in previous.items if item.id == "item_desk"]
    previous.placements = [pose for pose in previous.placements if pose.item == "item_desk"]
    data.feedback = []
    data.previous = PreviousPlan(previous, change_request="use a cheaper desk")
    return data


def test_cheaper_edit_excludes_current_disliked_colours() -> None:
    from test_planning_routes import CheaperDeskInterpreter

    data = desk_edit()
    data.profile = WishProfile(must_haves=["desk"], dislikes=["light_colours"])
    loaded = runtime()
    _, _, _, _, as_of = load_real_inputs()
    result = run_planning(
        data,
        CheaperDeskInterpreter("item_desk"),
        runtime=loaded,
        settings=SETTINGS,
        ledger=PlanCostLedger(Decimal("1")),
        now=lambda: as_of,
    )
    assert result.outcome.released, result.outcome.reason
    product = next(
        p for p in loaded.catalogue.products if p.id == result.outcome.plan.items[0].product_id
    )
    assert "colour_white" not in product.style_tags
    assert (
        result.outcome.plan.items[0].snapshot.price_cents
        < data.previous.plan.items[0].snapshot.price_cents
    )


def test_late_edit_interpretation_cannot_start_a_cheaper_search(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from test_planning_routes import CheaperDeskInterpreter

    from roomcraft_api import planning_service

    data = desk_edit()
    clock = [0.0]
    loaded = runtime()
    calls = []

    class Slow(CheaperDeskInterpreter):
        def generate(self, contents: object, *, purpose: str, **kwargs: object) -> LLMResult:
            assert kwargs["config"].http_options.timeout <= 250
            calls.append(True)
            result = super().generate(contents, purpose=purpose, **kwargs)
            clock[0] = 1.0
            return result

    def forbidden(*args: object, **kwargs: object) -> None:
        raise AssertionError("expired edit interpretation must not start placement search")

    monkeypatch.setattr(planning_service.time, "monotonic", lambda: clock[0])
    monkeypatch.setattr(loaded.recommender, "cheaper_edit", forbidden)
    _, _, _, _, as_of = load_real_inputs()
    result = run_planning(
        data,
        Slow("item_desk"),
        runtime=loaded,
        settings=SETTINGS,
        ledger=PlanCostLedger(Decimal("1")),
        now=lambda: as_of,
        time_limit_s=0.25,
    )
    assert calls == [True]
    assert (result.outcome.status, result.outcome.reason) == ("agent_incomplete", "time_limit")
    assert not result.outcome.released and result.outcome.plan is None
