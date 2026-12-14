"""PR48 review regressions: real verified edits, authored providers, no paid calls."""

import logging
from dataclasses import replace
from decimal import Decimal

import pytest
from test_catalogue_rag_flow import load_real_inputs, make_real_candidate
from test_cheaper_edit_boundary import desk_edit
from test_orchestrator import LedgerModel, proposal
from test_planning_routes import CheaperDeskInterpreter
from test_planning_service import SETTINGS, FakeProducer, request, runtime

from roomcraft_api import planning_service
from roomcraft_api.api_cost import PlanCostLedger
from roomcraft_api.llm_client import (
    Attempt,
    LLMConfigError,
    LLMDeadlineError,
    LLMRequestError,
    LLMResult,
    LLMSpendLimitError,
    LLMUnavailableError,
    Usage,
)
from roomcraft_api.planning_service import PlanningResult, PreviousPlan, run_planning
from roomcraft_schema import SolveLimits
from roomcraft_schema.intake import WishProfile
from roomcraft_solver.placement import solve_layout

# End-to-end planning flow (real catalogue + solver); deselect with -m 'not slow'.
pytestmark = pytest.mark.slow


def request_logs(caplog: pytest.LogCaptureFixture) -> list[str]:
    return [r.getMessage() for r in caplog.records if r.getMessage().startswith("planning status=")]


class AccountedInterpreter(CheaperDeskInterpreter):
    """One retry with unknown usage followed by an answered call with reported usage."""

    def __init__(self, *, mode: str = "success", clock: list[float] | None = None) -> None:
        super().__init__("item_desk")
        self.mode = mode
        self.clock = clock
        self.bindings: list[PlanCostLedger] = []

    def with_ledger(self, ledger: PlanCostLedger) -> "AccountedInterpreter":
        self.ledger = ledger
        self.bindings.append(ledger)
        return self

    def generate(self, contents: object, *, purpose: str, **kwargs: object) -> LLMResult:
        first = self.ledger.reserve("generation", Decimal(".01"))
        self.ledger.settle(first, None)
        second = self.ledger.reserve("generation", Decimal(".02"))
        self.ledger.settle(second, Decimal(".001"))
        answer = replace(
            super().generate(contents, purpose=purpose, **kwargs),
            usage=Usage(
                prompt_tokens=101,
                output_tokens=23,
                thinking_tokens=7,
                cached_tokens=5,
                tool_use_prompt_tokens=11,
            ),
            failed_attempts=[Attempt("offline", "busy")],
            used_fallback=True,
        )
        if self.clock is not None:
            self.clock[0] += 3
        if self.mode == "malformed":
            return replace(answer, text="PRIVATE invalid JSON")
        if self.mode == "blocked":
            return replace(answer, text="PRIVATE blocked content", finish_reason="SAFETY")
        return answer


def run_edit(model: object, **kwargs: object) -> PlanningResult:
    _, _, _, _, as_of = load_real_inputs()
    return run_planning(
        desk_edit(), model, runtime=runtime(), settings=SETTINGS, now=lambda: as_of, **kwargs
    )


def test_single_swap_logs_once_after_release_with_actual_usage_and_code_attempts(
    caplog: pytest.LogCaptureFixture,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    caplog.set_level(logging.INFO)
    clock = [0.0]
    monkeypatch.setattr(planning_service.time, "monotonic", lambda: clock[0])
    loaded = runtime()
    actual_alternatives = loaded.recommender.cheaper_edit
    actual_release = planning_service.require_release_eligibility
    attempts = []

    def search(*args: object, **kwargs: object):
        result = actual_alternatives(*args, **kwargs)
        attempts.extend(result.attempts)
        clock[0] += 4
        return result

    def release(*args: object, **kwargs: object) -> None:
        actual_release(*args, **kwargs)
        clock[0] += 2

    monkeypatch.setattr(loaded.recommender, "cheaper_edit", search)
    monkeypatch.setattr(planning_service, "require_release_eligibility", release)
    _, _, _, _, as_of = load_real_inputs()
    ledger = PlanCostLedger(Decimal("1"))
    model = AccountedInterpreter(clock=clock)
    data = desk_edit()
    result = run_planning(
        data, model, runtime=loaded, settings=SETTINGS, ledger=ledger, now=lambda: as_of
    )
    assert result.outcome.released, result.outcome.reason
    assert result.outcome.plan.total_cents() < data.previous.plan.total_cents()
    assert model.bindings == [ledger]
    assert result.elapsed_s == result.outcome.elapsed_s == 9
    assert result.outcome.agent_rounds == [] and result.outcome.recovery is None
    assert result.outcome.alternative_attempts == attempts and attempts
    logs = request_logs(caplog)
    assert len(logs) == 1
    log = logs[0]
    for expected in [
        "elapsed_s=9.00",
        "agent_rounds=0",
        "revision_rounds=0",
        "llm_calls=1",
        "llm_requests=2",
        "fallback_calls=1",
        "failed_llm_requests=1",
        "prompt_tokens=101",
        "output_tokens=23",
        "thinking_tokens=7",
        "cached_tokens=5",
        "tool_use_prompt_tokens=11",
        "ledger_eur=0.011",
        "alternative_search_status=complete",
    ]:
        assert expected in log
    assert f"resolved_by={['code'] * len(attempts)}" in log
    assert f"solve_statuses={[a.outcome for a in attempts]}" in log
    assert f"solve_candidates={[a.solver_candidates for a in attempts]}" in log
    assert "scandinavian" not in log and "cheaper desk" not in log


@pytest.mark.parametrize("mode", ["malformed", "blocked", "late"])
def test_rejected_answer_keeps_usage_cost_and_zero_fake_rounds(
    mode: str,
    caplog: pytest.LogCaptureFixture,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    caplog.set_level(logging.INFO)
    clock = [0.0]
    monkeypatch.setattr(planning_service.time, "monotonic", lambda: clock[0])
    model = AccountedInterpreter(mode=mode, clock=clock)
    result = run_edit(
        model, ledger=PlanCostLedger(Decimal("1")), time_limit_s=2 if mode == "late" else 60
    )
    assert result.outcome.status == "agent_incomplete" and result.outcome.plan is None
    assert result.outcome.agent_rounds == [] and result.outcome.alternative_attempts == []
    logs = request_logs(caplog)
    assert len(logs) == 1
    for expected in [
        "llm_calls=1",
        "llm_requests=2",
        "failed_llm_requests=1",
        "prompt_tokens=101",
        "output_tokens=23",
        "ledger_eur=0.011",
    ]:
        assert expected in logs[0]
    assert "PRIVATE" not in caplog.text
    if mode == "late":
        assert result.outcome.reason == "time_limit" and "elapsed_s=3.00" in logs[0]


@pytest.mark.parametrize(
    ("failure", "requests", "status"),
    [
        ("configuration", 0, "agent_unavailable"),
        ("rejected", 2, "agent_unavailable"),
        ("unavailable", 2, "agent_unavailable"),
        ("deadline", 2, "agent_incomplete"),
        ("spend_after_retries", 2, "spend_limit"),
        ("spend_before_call", 0, "spend_limit"),
    ],
)
def test_provider_failure_logs_sent_requests_without_inventing_answer_usage(
    failure: str,
    requests: int,
    status: str,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO)
    errors = {
        "configuration": LLMConfigError("PRIVATE provider settings"),
        "rejected": LLMRequestError("PRIVATE provider text", requests_sent=2),
        "unavailable": LLMUnavailableError([Attempt("offline", "PRIVATE")] * 2),
        "deadline": LLMDeadlineError([Attempt("offline", "PRIVATE")] * 2),
        "spend_after_retries": LLMSpendLimitError("PRIVATE", sent=False, requests_sent=2),
        "spend_before_call": LLMSpendLimitError("PRIVATE", sent=False),
    }
    ledger = PlanCostLedger(Decimal("1"))

    class Failed(CheaperDeskInterpreter):
        def generate(self, *args: object, **kwargs: object) -> LLMResult:
            for _ in range(requests):
                reserved = ledger.reserve("generation", Decimal(".01"))
                ledger.settle(reserved, None)
            raise errors[failure]

    result = run_edit(Failed("item_desk"), ledger=ledger)
    assert result.outcome.status == status and not result.outcome.released
    logs = request_logs(caplog)
    assert len(logs) == 1
    for expected in [
        "agent_rounds=0",
        "revision_rounds=0",
        "llm_calls=0",
        f"llm_requests={requests}",
        f"failed_llm_requests={requests}",
        "prompt_tokens=0",
        "output_tokens=0",
        f"ledger_eur={ledger.accounted_eur}",
    ]:
        assert expected in logs[0]
    assert "PRIVATE" not in caplog.text


@pytest.mark.parametrize("editing", [False, True])
@pytest.mark.parametrize("capability", ["missing", "noncallable", "raises", "invalid_view"])
def test_missing_or_unusable_binding_fails_closed_before_paid_work(
    capability: str,
    editing: bool,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO)

    class Generator:
        def generate(self, *args: object, **kwargs: object) -> LLMResult:
            raise AssertionError("unbound generation forbidden")

    model = Generator()
    if capability == "noncallable":
        model.with_ledger = None
    elif capability == "raises":

        def broken(ledger: PlanCostLedger):
            raise RuntimeError("PRIVATE credentials")

        model.with_ledger = broken
    elif capability == "invalid_view":
        model.with_ledger = lambda ledger: object()

    def forbidden(*args: object, **kwargs: object):
        raise AssertionError("configuration must fail before embedding construction")

    data = desk_edit() if editing else request()[0]
    _, _, _, _, as_of = load_real_inputs()
    result = run_planning(
        data,
        model,
        runtime=runtime(),
        settings=SETTINGS,
        now=lambda: as_of,
        producer_factory=forbidden,
    )
    assert (result.outcome.status, result.outcome.reason) == (
        "agent_unavailable",
        "planning_ledger_binding_unavailable",
    )
    assert result.outcome.plan is None and result.ledger_eur == 0
    logs = request_logs(caplog)
    assert len(logs) == 1 and "llm_requests=0" in logs[0]
    assert "PRIVATE" not in caplog.text


def test_zero_call_preflight_precedes_binding_and_common_log(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO)

    class Forbidden:
        def with_ledger(self, ledger: PlanCostLedger):
            raise AssertionError("known invalid input must not bind the client")

        def generate(self, *args: object, **kwargs: object) -> LLMResult:
            raise AssertionError("known invalid input must not generate")

    data = desk_edit()
    data.profile = WishProfile(must_haves=["wardrobe"])
    _, _, _, _, as_of = load_real_inputs()
    result = run_planning(
        data, Forbidden(), runtime=runtime(), settings=SETTINGS, now=lambda: as_of
    )
    assert result.outcome.reason == "unsupported_must_have"
    logs = request_logs(caplog)
    assert len(logs) == 1 and "llm_requests=0" in logs[0]
    assert "input_rejection=unsupported_must_have" in logs[0]


@pytest.mark.parametrize(
    "message",
    [
        "use a cheaper desk and add a floor lamp",
        "not cheaper, just move chair",
        "use a cheaper desk and chair",
        "use a cheaper desk but rotate chair",
    ],
)
def test_compound_and_general_edits_use_existing_loop_and_keep_required_pinned_items(
    message: str,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO)
    data, products = request()
    room, previous, context = make_real_candidate()
    solved = solve_layout(room, previous, context, SolveLimits(time_limit_s=10, max_candidates=20))
    assert solved.status == "verified"
    previous = solved.plan
    previous.items = [i for i in previous.items if i.id in {"item_bed", "item_desk"}]
    previous.placements = [p for p in previous.placements if p.item in {"item_bed", "item_desk"}]
    data.previous = PreviousPlan(previous, frozenset({"item_bed"}), message)
    data.user_wish += "\nChange to the current plan: " + message
    model = LedgerModel(proposal(products), refuse_after=99)
    _, _, _, queries, as_of = load_real_inputs()
    producer = FakeProducer(queries)
    ledger = PlanCostLedger(Decimal("1"))
    result = run_planning(
        data,
        model,
        runtime=runtime(),
        settings=SETTINGS,
        ledger=ledger,
        producer_factory=lambda settings, used, deadline=None: producer,
        now=lambda: as_of,
    )
    assert result.outcome.released, result.outcome.reason
    assert result.outcome.agent_rounds and result.outcome.interpretation_results == []
    assert model.bound == [ledger] and producer.texts
    items = {i.id: i for i in result.outcome.plan.items}
    assert items["item_bed"].pinned and items["item_bed"].product_id == previous.items[0].product_id
    by_product = {p.id: p.category for p in runtime().catalogue.products}
    assert {by_product[i.product_id] for i in items.values()} >= {"bed", "desk", "floor_lamp"}
    assert next(p for p in result.outcome.plan.placements if p.item == "item_bed") == next(
        p for p in previous.placements if p.item == "item_bed"
    )
    logs = request_logs(caplog)
    assert len(logs) == 1 and "llm_calls=2" in logs[0]
    # This proves routing and verified constraints, not guaranteed generic edit intent/K3.
    assert message not in caplog.text


def test_final_rejection_is_the_only_request_record(
    caplog: pytest.LogCaptureFixture,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    caplog.set_level(logging.INFO)

    def reject(*args: object, **kwargs: object):
        raise planning_service.EditRejected(
            "release_check_failed", "catalogue_changed_before_release", []
        )

    monkeypatch.setattr(planning_service, "require_release_eligibility", reject)
    result = run_edit(AccountedInterpreter(), ledger=PlanCostLedger(Decimal("1")))
    assert result.outcome.status == "release_check_failed" and result.outcome.plan is None
    logs = request_logs(caplog)
    assert len(logs) == 1 and "status=release_check_failed" in logs[0]
    assert "status=verified" not in logs[0] and "llm_calls=1" in logs[0]
