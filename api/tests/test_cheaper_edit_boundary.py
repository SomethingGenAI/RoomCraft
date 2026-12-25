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

# End-to-end planning flow (real catalogue + solver); deselect with -m 'not slow'.
pytestmark = pytest.mark.slow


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
            assert kwargs["deadline"] == 0.25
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


@pytest.mark.parametrize(
    "message",
    [
        "use a cheaper desk but keep my bed and chair",
        "keep my bed and chair; make the desk cheaper",
    ],
)
def test_keep_clauses_cannot_change_the_explicit_cheaper_target(message: str) -> None:
    import json

    from roomcraft_api.llm_client import Usage

    data, _ = request()
    room, previous, context = make_real_candidate()
    solved = solve_layout(room, previous, context, SolveLimits(time_limit_s=10, max_candidates=20))
    assert solved.status == "verified"
    data.previous = PreviousPlan(solved.plan, frozenset({"item_bed"}), message)

    class WrongTarget:
        def with_ledger(self, ledger: PlanCostLedger) -> "WrongTarget":
            return self

        def generate(self, *args: object, **kwargs: object) -> LLMResult:
            return LLMResult(
                text=json.dumps(
                    {
                        "operations": [
                            {"action": "swap", "item_id": "item_chair", "change": "cheaper"}
                        ],
                        "clarification_question": None,
                    }
                ),
                model="offline",
                purpose="edit",
                usage=Usage(),
                latency_s=0,
                used_fallback=False,
                finish_reason="STOP",
            )

    _, _, _, _, as_of = load_real_inputs()
    result = run_planning(
        data,
        WrongTarget(),
        runtime=runtime(),
        settings=SETTINGS,
        ledger=PlanCostLedger(Decimal("1")),
        now=lambda: as_of,
    )
    assert result.outcome.status == "user_action_required"
    assert not result.outcome.released and result.outcome.plan is None


def test_correct_cheaper_target_preserves_other_products_and_soft_preferences() -> None:
    from test_planning_routes import CheaperDeskInterpreter

    from roomcraft_schema import Preference

    data, _ = request()
    room, previous, context = make_real_candidate()
    solved = solve_layout(room, previous, context, SolveLimits(time_limit_s=10, max_candidates=20))
    assert solved.status == "verified"
    previous = solved.plan
    previous.preferences = [Preference(type="against_wall", item="item_desk", weight=2)]
    message = "use a cheaper desk but keep my bed and chair"
    data.previous = PreviousPlan(previous, frozenset({"item_bed"}), message)
    _, _, _, _, as_of = load_real_inputs()
    result = run_planning(
        data,
        CheaperDeskInterpreter("item_desk"),
        runtime=runtime(),
        settings=SETTINGS,
        ledger=PlanCostLedger(Decimal("1")),
        now=lambda: as_of,
    )
    assert result.outcome.released, result.outcome.reason
    old = {item.id: item for item in previous.items}
    new = {item.id: item for item in result.outcome.plan.items}
    assert new["item_desk"].snapshot.price_cents < old["item_desk"].snapshot.price_cents
    assert result.outcome.plan.preferences == previous.preferences
    assert all(
        item.product_id == old[key].product_id for key, item in new.items() if key != "item_desk"
    )
    assert next(p for p in result.outcome.plan.placements if p.item == "item_bed") == next(
        p for p in previous.placements if p.item == "item_bed"
    )


def test_malformed_edit_output_is_incomplete_without_a_fit_claim() -> None:
    from roomcraft_api.llm_client import Usage

    data = desk_edit()

    class Malformed:
        def with_ledger(self, ledger: PlanCostLedger) -> "Malformed":
            return self

        def generate(self, *args: object, **kwargs: object) -> LLMResult:
            return LLMResult(
                text="{}",
                model="offline",
                purpose="edit",
                usage=Usage(),
                latency_s=0,
                used_fallback=False,
                finish_reason="STOP",
            )

    _, _, _, _, as_of = load_real_inputs()
    result = run_planning(
        data,
        Malformed(),
        runtime=runtime(),
        settings=SETTINGS,
        ledger=PlanCostLedger(Decimal("1")),
        now=lambda: as_of,
    )
    assert result.outcome.status == "agent_incomplete"
    assert (
        not result.outcome.released and result.outcome.plan is None and result.explanation is None
    )


def test_client_deadline_during_cheaper_edit_is_time_limit_not_outage() -> None:
    from test_planning_routes import CheaperDeskInterpreter

    from roomcraft_api.llm_client import LLMDeadlineError

    class NoTime(CheaperDeskInterpreter):
        def generate(self, contents: object, *, purpose: str, **kwargs: object) -> LLMResult:
            assert kwargs["deadline"] is not None
            raise LLMDeadlineError([])

    _, _, _, _, as_of = load_real_inputs()
    result = run_planning(
        desk_edit(),
        NoTime("item_desk"),
        runtime=runtime(),
        settings=SETTINGS,
        ledger=PlanCostLedger(Decimal("1")),
        now=lambda: as_of,
    )
    assert result.outcome.status == "agent_incomplete"
    assert result.outcome.reason == "time_limit"
    assert not result.outcome.released and result.outcome.plan is None


@pytest.mark.parametrize("punctuation", [",", "."])
def test_punctuated_explicit_target_disambiguates_two_desks(punctuation: str) -> None:
    from test_planning_routes import CheaperDeskInterpreter

    from roomcraft_schema import ItemPlacement

    data = desk_edit()
    original = data.previous.plan.items[0]
    _, _, context = make_real_candidate()
    second = original.model_copy(
        deep=True,
        update={
            "id": "desk-2",
            "product_id": "ikea_69416884",
            "snapshot": context.products["ikea_69416884"],
        },
    )
    data.previous.plan.items.append(second)
    # This test is about the named edit target. Keep the two desks disjoint
    # regardless of which placement the solver found for the original desk.
    data.previous.plan.placements = [
        ItemPlacement(item=original.id, x_cm=150, y_cm=100, rotation=0),
        ItemPlacement(item=second.id, x_cm=300, y_cm=250, rotation=0),
    ]
    data.previous = PreviousPlan(
        data.previous.plan,
        data.previous.pinned_item_ids,
        "use a cheaper desk-2" + punctuation,
    )
    _, _, _, _, as_of = load_real_inputs()
    result = run_planning(
        data,
        CheaperDeskInterpreter(second.id),
        runtime=runtime(),
        settings=SETTINGS,
        ledger=PlanCostLedger(Decimal("1")),
        now=lambda: as_of,
    )
    assert result.outcome.released, result.outcome.reason
    after = {item.id: item for item in result.outcome.plan.items}
    assert after[original.id].product_id == original.product_id
    assert after[second.id].snapshot.price_cents < second.snapshot.price_cents
