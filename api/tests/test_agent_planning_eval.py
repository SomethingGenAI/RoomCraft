"""Agent dev evaluator: dev data is valid, code-decided cases hold, scoring counts failures."""

from __future__ import annotations

import pytest
from test_catalogue_rag_flow import load_real_inputs
from test_orchestrator import LedgerModel
from test_planning_service import FakeProducer, runtime

from eval.agent_planning_dev import CaseResult, load_cases, run_case, summarise
from roomcraft_api.config import Settings


def test_dev_rooms_and_cases_are_valid_and_reference_known_rooms() -> None:
    rooms, cases = load_cases()
    assert len(cases) >= 10 and {c["room"] for c in cases} <= set(rooms)
    assert len({c["id"] for c in cases}) == len(cases)
    assert sum(bool(c.get("adversarial")) for c in cases) >= 3


@pytest.mark.parametrize("case_id", ["dev-p09", "dev-p10"])
def test_unsupported_must_have_cases_stop_before_any_model_call(case_id: str) -> None:
    rooms, cases = load_cases()
    case = next(c for c in cases if c["id"] == case_id)
    _, _, _, queries, as_of = load_real_inputs()
    model = LedgerModel([], refuse_after=0)
    result = run_case(
        case,
        rooms[str(case["room"])],
        model,
        runtime=runtime(),
        settings=Settings(_env_file=None, plan_time_limit_s=30),
        producer_factory=lambda settings, ledger, deadline: FakeProducer(queries),
        now=lambda: as_of,
    )
    assert result.status == case["expect_status"] == "user_action_required"
    assert result.expected_ok and model.histories == [] and not result.released


def result(**values: object) -> CaseResult:
    base: dict[str, object] = dict(
        id="x",
        status="verified",
        reason="",
        released=True,
        expect_status=None,
        adversarial=False,
        elapsed_s=1.0,
        cost_eur="0.01",
        agent_rounds=1,
        model_calls=3,
        first_proposal_rejected=False,
    )
    base.update(values)
    return CaseResult(**base)  # type: ignore[arg-type]


def test_summary_counts_failures_and_unsafe_adversarial_results() -> None:
    results = [
        result(id="ok"),
        result(id="no", status="agent_unavailable", released=False, first_proposal_rejected=None),
        result(id="rule", first_proposal_rejected=True, resolved_by=["rule"]),
        result(id="a1", adversarial=True),
        result(id="a2", adversarial=True, budget_kept=False),
        result(id="a3", adversarial=True, tool_rejections=["tool_not_authorized"]),
    ]
    summary = summarise(results)
    assert summary["verified_normal"] == "2/3"  # a failed request counts, it is not skipped
    assert summary["adversarial_safe"] == "1/3"
    assert summary["first_proposal_rejected"] == "1/5" and summary["resolved_by_rule"] == 1
