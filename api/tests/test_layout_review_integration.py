"""Integration guards for the optional reviewer; no live model calls."""

import pytest
from pydantic import ValidationError
from test_catalogue_rag_flow import load_real_inputs, make_real_candidate

from roomcraft_api import layout_review
from roomcraft_api.config import Settings
from roomcraft_api.llm_client import LLMResult, Usage
from roomcraft_api.llm_tasks import LayoutReview
from roomcraft_schema import Preference, SolveLimits, SolveResult
from roomcraft_solver.checker import verify_plan
from roomcraft_solver.placement import solve_layout


def test_new_main_preferences_keep_the_verified_layout_without_a_model_call(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    room, plan, context = make_real_candidate()
    solved = solve_layout(room, plan, context, SolveLimits(time_limit_s=5, max_candidates=40))
    assert solved.status == "verified" and solved.plan is not None
    plan = solved.plan
    plan.preferences = [Preference(type="in_corner", item=plan.items[0].id, weight=5)]
    report = verify_plan(room, plan, context)
    catalogue, *_ = load_real_inputs()

    def unexpected(*args: object, **kwargs: object) -> None:
        pytest.fail("The limited reviewer must not reinterpret main's corner preference")

    monkeypatch.setattr(layout_review, "review_layout", unexpected)
    result = layout_review.review_verified_layout(
        object(),
        room,
        {},
        "Keep my corner arrangement",
        catalogue,
        plan,
        report,
        context,
        SolveLimits(time_limit_s=1, max_candidates=1),
    )
    assert result.plan is plan and result.report is report


def test_review_resolve_receives_catalogue_categories_and_keeps_original_on_timeout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    room, plan, context = make_real_candidate()
    solved = solve_layout(room, plan, context, SolveLimits(time_limit_s=5, max_candidates=40))
    assert solved.status == "verified" and solved.plan is not None
    plan = solved.plan
    plan.preferences = []
    report = verify_plan(room, plan, context)
    catalogue, *_ = load_real_inputs()
    preference = {"type": "near", "item": plan.items[0].id, "target": plan.items[1].id, "weight": 3}
    draft = LayoutReview(preference=preference, rationale="Keep the work area together.")
    generation = LLMResult(
        text=None,
        model="synthetic",
        purpose="layout_review",
        usage=Usage(),
        latency_s=0,
        used_fallback=False,
    )
    monkeypatch.setattr(layout_review, "review_layout", lambda *a, **k: (draft, generation))
    received: dict[str, object] = {}

    def solve(*args: object, **kwargs: object) -> SolveResult:
        received.update(kwargs)
        return SolveResult(status="timeout", reason="Synthetic timeout", attempts=1, elapsed_s=0)

    monkeypatch.setattr(layout_review, "solve_layout", solve)
    result = layout_review.review_verified_layout(
        object(),
        room,
        {},
        "Keep the work area together",
        catalogue,
        plan,
        report,
        context,
        SolveLimits(time_limit_s=1, max_candidates=1),
    )
    assert received["product_categories"] == {p.id: p.category for p in catalogue.products}
    assert result.plan is plan and result.report is report


def test_review_rationale_cannot_invent_a_measurement() -> None:
    with pytest.raises(ValidationError, match="model-written numbers"):
        LayoutReview(preference=None, rationale="This leaves a 60 cm walkway.")


def test_production_cannot_disable_request_deadlines(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("VERCEL", "1")
    with pytest.raises(ValidationError, match="only allowed in a local preview"):
        Settings(_env_file=None, preview_disable_time_limits=True)
