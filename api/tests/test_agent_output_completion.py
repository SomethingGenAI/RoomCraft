"""Complete typed proposals may outlive prose; incomplete calls never establish a plan."""

from types import SimpleNamespace

import pytest
from google.genai import types
from test_agent_loop import (
    PREFS,
    SEARCH,
    SELECT,
    CountingSearch,
    ScriptedModel,
    call,
    gemini_result,
    neutral,
    run,
)
from test_orchestrator import SETTINGS, proposal, setup

from roomcraft_api.agent_loop import run_agent_round
from roomcraft_api.agent_tools import CatalogHit, SearchCatalogArgs, ToolDispatcher, TurnState
from roomcraft_api.config import Settings
from roomcraft_api.llm_client import LLMResult
from roomcraft_api.orchestrator import plan_room


def test_complete_max_tokens_tool_batch_proposes_selection_and_preferences() -> None:
    result, _, dispatcher, _ = run(
        [[SELECT, PREFS]], finish="MAX_TOKENS", seen_product_ids={"desk-1"}
    )
    assert result.complete
    assert dispatcher.state.selection is not None and dispatcher.state.preferences is not None
    assert result.llm_results[0].finish_reason == "MAX_TOKENS"


@pytest.mark.parametrize("finish", ["STOP", "MAX_TOKENS"])
@pytest.mark.parametrize("metadata", ["continuation", "partial_args"])
def test_explicit_unfinished_metadata_blocks_even_complete_looking_args(
    finish: str, metadata: str
) -> None:
    update = (
        {"will_continue": True}
        if metadata == "continuation"
        else {"partial_args": [types.PartialArg(json_path="items", string_value="unfinished")]}
    )
    incomplete = SELECT.model_copy(deep=True, update=update)
    result, _, dispatcher, search = run(
        [[incomplete, PREFS]], finish=finish, seen_product_ids={"desk-1"}
    )
    assert not result.complete and result.stop_reason == "incomplete"
    assert dispatcher.state.selection is None and search.calls == 0


@pytest.mark.parametrize(
    "calls",
    [
        [SELECT],
        [PREFS],
        [SELECT, PREFS, SELECT],
        [SELECT, PREFS, call("raise_budget", budget_cents=999999)],
        [call("propose_selection", items=[{"product_id": "unknown", "priority": 1}]), PREFS],
        [call("propose_selection", items="incomplete"), PREFS],
        [SELECT, call("set_layout_preferences")],
    ],
)
def test_incomplete_or_rejected_max_tokens_batch_cannot_complete(
    calls: list[types.FunctionCall],
) -> None:
    result, model, _, _ = run([calls], finish="MAX_TOKENS", seen_product_ids={"desk-1"})
    assert not result.complete and result.stop_reason == "incomplete"
    assert len(model.histories) == 1  # no automatic model retry for a capped invalid batch


def test_oversized_max_tokens_batch_never_executes_a_paid_search_prefix() -> None:
    result, _, dispatcher, search = run([[SEARCH, SELECT, PREFS]], per_step=2, finish="MAX_TOKENS")
    assert not result.complete and result.stop_reason == "incomplete"
    assert dispatcher.state.selection is None and search.calls == 0


def test_capped_batch_cannot_complete_using_stale_incoming_proposals() -> None:
    dispatcher = ToolDispatcher(TurnState(seen_product_ids={"desk-1"}), search=CountingSearch())
    dispatcher.tool_result(neutral(SELECT))
    dispatcher.tool_result(neutral(PREFS))
    result = run_agent_round(
        ScriptedModel([[SEARCH]], finish="MAX_TOKENS"),
        dispatcher,
        "system",
        settings=Settings(_env_file=None),
    )
    assert not result.complete and result.stop_reason == "incomplete"


def test_capped_response_calls_must_match_the_chosen_candidate_content() -> None:
    class Mismatch(ScriptedModel):
        def generate(self, contents: object, **kwargs: object) -> LLMResult:
            result = super().generate(contents, **kwargs)
            result.response.candidates = [
                SimpleNamespace(content=types.Content(role="model", parts=[]))
            ]
            return gemini_result(result.response, self.finish)

    dispatcher = ToolDispatcher(TurnState(seen_product_ids={"desk-1"}))
    result = run_agent_round(
        Mismatch([[SELECT, PREFS]], finish="MAX_TOKENS"),
        dispatcher,
        "system",
        settings=Settings(_env_file=None),
    )
    assert not result.complete and dispatcher.state.selection is None


@pytest.mark.parametrize("finish", ["STOP", "MAX_TOKENS"])
def test_deadline_crossed_during_tool_work_stops_before_later_calls(
    monkeypatch: pytest.MonkeyPatch, finish: str
) -> None:
    clock = [0.0]

    class LateSearch(CountingSearch):
        def __call__(self, args: SearchCatalogArgs) -> list[CatalogHit]:
            result = super().__call__(args)
            clock[0] = 2.0
            return result

    monkeypatch.setattr("roomcraft_api.agent_loop.time.monotonic", lambda: clock[0])
    search = LateSearch()
    dispatcher = ToolDispatcher(TurnState(), search=search)
    result = run_agent_round(
        ScriptedModel([[SEARCH, SELECT, PREFS]], finish=finish),
        dispatcher,
        "system",
        settings=Settings(_env_file=None),
        deadline=1.0,
    )
    assert result.stop_reason == "time_limit" and not result.complete
    assert search.calls == 1 and dispatcher.state.selection is None


@pytest.mark.parametrize("budget", [None, 100])
def test_complete_capped_proposal_still_requires_real_fit_and_budget_checks(
    budget: int | None,
) -> None:
    dispatcher, inputs, products = setup(budget_cents=budget)
    catalogue = {p.id: p for p in inputs.catalogue.products}
    for key in products:
        dispatcher.state.seen_product_ids.add(key)
        dispatcher.state.product_categories[key] = catalogue[key].category
        dispatcher.state.product_style_tags[key] = frozenset(catalogue[key].style_tags)
    model = ScriptedModel(proposal(products, search=False), finish="MAX_TOKENS")
    # This checks fit/budget release gates, not latency. Leave native CP-SAT enough
    # time under parallel CI load; production request deadlines are unchanged.
    outcome = plan_room(model, dispatcher, inputs, settings=SETTINGS, time_limit_s=30)
    assert outcome.agent_rounds[0].complete
    if budget is None:
        assert outcome.released and outcome.report is not None and outcome.report.passed
        assert outcome.plan.total_cents() == 30494
    else:
        assert not outcome.released and outcome.plan is None
