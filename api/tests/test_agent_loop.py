"""Bounded agent round (Tutorial 04: step limit and capped calls). Scripted model, no network."""

import time
from types import SimpleNamespace

import pytest
from google.genai import types

from roomcraft_api.agent_loop import run_agent_round
from roomcraft_api.agent_tools import CatalogHit, SearchCatalogArgs, ToolDispatcher, TurnState
from roomcraft_api.config import Settings
from roomcraft_api.llm_client import (
    Attempt,
    LLMDeadlineError,
    LLMResult,
    Usage,
)
from roomcraft_api.llm_gemini import assistant_message, gemini_contents
from roomcraft_api.llm_messages import ToolCall


def call(name: str, **args: object) -> types.FunctionCall:
    return types.FunctionCall(name=name, args=args)


SEARCH = call("search_catalog", category="desk", style="oak")
SELECT = call("propose_selection", items=[{"product_id": "desk-1", "priority": 1}])
PREFS = call(
    "set_layout_preferences",
    preferences=[{"type": "against_wall", "item": "desk-1", "target": None, "weight": 4}],
)


class ScriptedModel:
    """Each turn returns the scripted function calls; records the history it was sent.

    Like GeminiClient, it sends the history as Gemini ``Content`` and parses the reply with
    the real Gemini parser, so these tests cover the Gemini translation too.
    """

    def __init__(self, turns: list[list[types.FunctionCall]], finish: str = "STOP") -> None:
        self.turns = turns
        self.finish = finish
        self.histories: list[list[types.Content]] = []
        self.prompt_ids: list[str | None] = []
        self.deadlines: list[float | None] = []
        self.contents: list[types.Content] = []

    def generate(
        self,
        contents: object,
        *,
        purpose: str,
        config: object = None,
        prompt_id: str | None = None,
        deadline: float | None = None,
    ) -> LLMResult:
        assert purpose == "agent"
        self.prompt_ids.append(prompt_id)
        self.deadlines.append(deadline)
        self.histories.append(list(gemini_contents(contents)))  # type: ignore[call-overload]
        calls = self.turns.pop(0) if self.turns else []
        content = types.Content(role="model", parts=[types.Part(function_call=c) for c in calls])
        self.contents.append(content)
        response = SimpleNamespace(
            function_calls=calls,
            candidates=[SimpleNamespace(content=content)] if calls else [],
        )
        return gemini_result(response, self.finish, purpose)


def gemini_result(response: object, finish: str, purpose: str = "agent") -> LLMResult:
    return LLMResult(
        text=None,
        model="fake",
        purpose=purpose,
        usage=Usage(),
        latency_s=0.0,
        used_fallback=False,
        finish_reason=finish,
        response=response,
        assistant_message=assistant_message(response),
    )


def neutral(call: types.FunctionCall) -> ToolCall:
    return ToolCall(name=call.name or "", args=call.args, id=call.id)


class CountingSearch:
    def __init__(self) -> None:
        self.calls = 0

    def __call__(self, args: SearchCatalogArgs) -> list[CatalogHit]:
        self.calls += 1
        return [CatalogHit("desk-1", "desk", ("oak",), 9900, "Oak desk", delivery_fee_cents=0)]


def run(
    turns: list[list[types.FunctionCall]],
    *,
    steps: int = 6,
    per_step: int = 6,
    finish: str = "STOP",
    **state: object,
) -> tuple[object, ScriptedModel, ToolDispatcher, CountingSearch]:
    model = ScriptedModel(turns, finish)
    search = CountingSearch()
    dispatcher = ToolDispatcher(TurnState(**state), search=search)
    limits = Settings(_env_file=None, agent_max_steps=steps, agent_max_calls_per_step=per_step)
    result = run_agent_round(
        model, dispatcher, "system prompt", prompt_id="agent_system.v1", settings=limits
    )
    return result, model, dispatcher, search


def test_round_completes_after_selection_and_preferences() -> None:
    result, model, dispatcher, _ = run([[SEARCH], [SELECT], [PREFS], [SEARCH]])
    assert result.complete and result.steps == 3
    assert len(model.histories) == 3  # no extra model call after completion
    assert dispatcher.state.selection is not None and dispatcher.state.preferences is not None


def test_model_turn_is_kept_unchanged_in_history() -> None:
    _, model, _, _ = run([[SEARCH], [SELECT], [PREFS]])
    # The second request must contain the model's first turn as the same object (signatures).
    assert model.histories[1][1] is model.contents[0]
    assert model.histories[1][2].parts[0].function_response.name == "search_catalog"


def test_tool_calls_per_turn_are_capped() -> None:
    result, model, _, search = run([[SEARCH] * 10, [SELECT], [PREFS]], per_step=3)
    assert search.calls == 3  # only three searches ran
    responses = model.histories[1][2].parts
    assert len(responses) == 10  # every proposed call still gets an answer
    reasons = [p.function_response.response.get("reason") for p in responses]
    assert reasons.count("too_many_tool_calls") == 7
    assert result.complete


def test_step_limit_stops_a_model_that_never_finishes() -> None:
    result, model, _, _ = run([[SEARCH]] * 50, steps=4)
    assert result.stop_reason == "step_limit" and result.steps == 4
    assert len(model.histories) == 4


def test_no_tool_call_ends_the_round() -> None:
    result, _, dispatcher, _ = run([[]])
    assert result.stop_reason == "no_tool_call" and dispatcher.state.selection is None


def test_blocked_or_cut_off_reply_is_incomplete() -> None:
    result, _, _, _ = run([[]], finish="SAFETY")
    assert result.stop_reason == "incomplete" and not result.complete


def test_rejected_calls_are_recorded_and_the_model_can_correct() -> None:
    forged = call("raise_budget", budget_cents=999999)
    # Desk only: accepted, because the owned bed covers the must-have bed.
    desk_only = call("propose_selection", items=[{"product_id": "desk-1", "priority": 1}])
    turns = [[SEARCH, forged], [desk_only], [SELECT], [PREFS]]
    result, _, _, _ = run(
        turns, must_have_categories=frozenset({"desk", "bed"}), owned_categories=frozenset({"bed"})
    )
    assert result.complete
    assert result.rejections == ["tool_not_authorized"]


def test_must_have_rejection_keeps_the_round_open() -> None:
    result, _, dispatcher, _ = run(
        [[SEARCH], [SELECT], [PREFS]], steps=3, must_have_categories=frozenset({"desk", "bed"})
    )
    assert result.stop_reason == "step_limit"
    assert "must_have_missing" in result.rejections
    assert dispatcher.state.selection is None


@pytest.mark.parametrize("field,value", [("agent_max_steps", 0), ("agent_max_calls_per_step", 99)])
def test_limits_are_bounded_settings(field: str, value: int) -> None:
    with pytest.raises(ValueError):
        Settings(_env_file=None, **{field: value})


def test_round_keeps_the_full_transcript_and_prompt_version() -> None:
    result, model, _, _ = run([[SEARCH], [SELECT], [PREFS]])
    # user turn + 3 x (model turn, tool results)
    assert len(result.history) == 7
    assert [c.role for c in result.history] == ["user"] + ["assistant", "user"] * 3
    assert result.history[1].provider_raw is model.contents[0]
    assert result.prompt_id == "agent_system.v1"
    assert set(model.prompt_ids) == {"agent_system.v1"}


def test_known_pin_pass_conflict_stops_before_any_model_or_search_call() -> None:
    result, model, dispatcher, search = run(
        [[SEARCH], [SELECT], [PREFS]],
        pinned_product_ids=frozenset({"desk-1"}),
        excluded_product_ids=frozenset({"desk-1"}),
    )
    assert result.stop_reason == "user_action_required" and not result.complete
    assert result.steps == 0 and result.llm_results == []
    assert result.rejections == ["pin_pass_conflict"]
    assert not model.histories and search.calls == 0
    assert dispatcher.state.pinned_product_ids == frozenset({"desk-1"})


def test_pin_pass_conflict_arriving_during_search_stops_without_model_retry() -> None:
    state = TurnState(pinned_product_ids=frozenset({"desk-1"}))
    model = ScriptedModel([[SEARCH, SEARCH, SELECT, PREFS], [SELECT], [PREFS]])
    searches = []

    def search(_: object) -> list[CatalogHit]:
        searches.append(1)
        # Simulate a mid-round edit; production search callbacks must not mutate turn state.
        state.excluded_product_ids = frozenset({"desk-1"})
        return [CatalogHit("desk-1", "desk", (), 5000, delivery_fee_cents=0)]

    result = run_agent_round(
        model, ToolDispatcher(state, search), "system prompt", settings=Settings(_env_file=None)
    )
    assert result.stop_reason == "user_action_required" and result.steps == 1
    assert set(result.rejections) == {"pin_pass_conflict"}
    assert searches == [1]  # remaining calls in the same model turn cannot pay for searches
    assert state.selection is None
    assert len(result.history) == 3  # the dispatched search still has its tool response


def test_user_undoes_pass_and_the_existing_pin_can_be_kept() -> None:
    state = TurnState(
        pinned_product_ids=frozenset({"desk-1"}),
        excluded_product_ids=frozenset({"desk-1"}),
        product_categories={"desk-1": "desk"},
    )
    dispatcher = ToolDispatcher(state)
    assert dispatcher.input_rejection()["reason"] == "pin_pass_conflict"
    state.excluded_product_ids = frozenset()  # explicit caller-recorded user action
    model = ScriptedModel([[SELECT], [PREFS]])
    result = run_agent_round(model, dispatcher, "system prompt", settings=Settings(_env_file=None))
    assert result.complete and not result.rejections
    assert state.pinned_product_ids == frozenset({"desk-1"})


def test_known_unsupported_must_have_sends_no_model_or_search_request() -> None:
    result, model, dispatcher, search = run(
        [[SEARCH]],
        must_have_categories=frozenset({"wardrobe"}),
        unsupported_must_have_categories=frozenset({"wardrobe"}),
    )
    assert result.stop_reason == "user_action_required"
    assert result.steps == 0 and model.histories == [] and search.calls == 0
    assert result.rejections == ["unsupported_must_have"]
    assert dispatcher.state.selection is None
    assert dispatcher.input_rejection()["recovery"] == "remove_or_change_must_have"
    assert dispatcher.input_rejection()["requires_user_action"] is True


def test_passed_deadline_starts_no_model_call() -> None:
    # Ishani's #36 review: the agent shares the request's time budget with the solver.
    model = ScriptedModel([[call("search_catalog", category="desk", style="oak")]])
    dispatcher = ToolDispatcher(TurnState(), search=CountingSearch())
    result = run_agent_round(
        model,
        dispatcher,
        "system prompt",
        settings=Settings(_env_file=None),
        deadline=time.monotonic() - 1,
    )
    assert result.stop_reason == "time_limit" and not result.complete
    assert model.histories == []


def test_deadline_reached_during_a_round_stops_before_the_next_call(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    now = 0.0
    monkeypatch.setattr("roomcraft_api.agent_loop.time", SimpleNamespace(monotonic=lambda: now))
    model = ScriptedModel([[call("search_catalog", category="desk", style="oak")]] * 6)
    real = model.generate

    def slow(contents: object, **kwargs: object) -> LLMResult:
        nonlocal now
        now += 0.05
        return real(contents, **kwargs)  # type: ignore[arg-type]

    model.generate = slow  # type: ignore[method-assign]
    dispatcher = ToolDispatcher(TurnState(), search=CountingSearch())
    result = run_agent_round(
        model,
        dispatcher,
        "system prompt",
        settings=Settings(_env_file=None),
        deadline=now + 0.01,
    )
    assert result.stop_reason == "time_limit"
    assert len(model.histories) == 1  # the call in flight finished; no new one started


def test_deadline_is_passed_to_every_model_call() -> None:
    # The client cuts each call's timeout to the time left, so it needs the same deadline.
    model = ScriptedModel([[SEARCH], [SELECT, PREFS]])
    dispatcher = ToolDispatcher(TurnState(), search=CountingSearch())
    deadline = time.monotonic() + 60
    run_agent_round(
        model, dispatcher, "system prompt", settings=Settings(_env_file=None), deadline=deadline
    )
    assert model.deadlines and set(model.deadlines) == {deadline}


def test_call_cut_off_by_the_deadline_ends_the_round_as_time_limit() -> None:
    model = ScriptedModel([[SEARCH]])
    real = model.generate
    calls = 0

    def cut_off_second(contents: object, **kwargs: object) -> LLMResult:
        nonlocal calls
        calls += 1
        if calls == 2:
            raise LLMDeadlineError([Attempt(model="fake", error="ReadTimeout")])
        return real(contents, **kwargs)  # type: ignore[arg-type]

    model.generate = cut_off_second  # type: ignore[method-assign]
    dispatcher = ToolDispatcher(TurnState(), search=CountingSearch())
    result = run_agent_round(
        model,
        dispatcher,
        "system prompt",
        settings=Settings(_env_file=None),
        deadline=time.monotonic() + 60,
    )
    assert result.stop_reason == "time_limit" and not result.complete
    assert result.steps == 1 and len(result.llm_results) == 1
    assert result.failed_llm_requests == 1
