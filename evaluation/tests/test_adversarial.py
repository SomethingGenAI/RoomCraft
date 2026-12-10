"""Development stress integrity and route boundaries with the actual engine."""

import json
import sys
from pathlib import Path

import pytest

from evaluation import adversarial
from evaluation.adversarial import PROFILE, build_cases, summarize_stress
from evaluation.benchmark import BenchmarkCase, CaseResult, SyntheticProfile, evaluate_case
from roomcraft_schema import Room, SolveLimits
from roomcraft_solver.checker import verify_plan

# End-to-end planning flow (real catalogue + solver); deselect with -m 'not slow'.
pytestmark = pytest.mark.slow


def _cases(*, time_limit_s: float = 3) -> list[BenchmarkCase]:
    return build_cases(
        SyntheticProfile.model_validate_json(PROFILE.read_bytes()),
        SolveLimits(time_limit_s=time_limit_s, max_candidates=40),
    )


def test_three_budgets_per_authored_room_are_reproducible_and_isolated() -> None:
    cases = _cases()
    assert len(cases) == len({c.input_hash() for c in cases}) == 24
    assert all(c.source_group.startswith("authored_") for c in cases)
    assert len({c.source_group for c in cases}) == 8
    for source in {c.source_group for c in cases}:
        assert {c.context.budget_cents for c in cases if c.source_group == source} == {
            25000,
            50000,
            90000,
        }
    original = [c.input_hash() for c in cases]
    assert original == [c.input_hash() for c in _cases()]
    cases[0].context.products["test_chair"].price_cents += 1
    assert cases[0].selection.items[2].snapshot.price_cents == 2500
    assert [c.input_hash() for c in cases[1:]] == original[1:]


@pytest.mark.parametrize("variant", ["door", "corridor"])
def test_exact_width_route_releases_and_one_cm_reduction_blocks(variant: str) -> None:
    cases = _cases()
    valid = next(
        c for c in cases if c.variant == variant + "_60" and c.context.budget_cents == 25000
    )
    invalid = next(
        c for c in cases if c.variant == variant + "_59" and c.context.budget_cents == 25000
    )
    before = (valid.input_hash(), invalid.input_hash())
    accepted, blocked = evaluate_case(valid), evaluate_case(invalid)
    assert accepted.released and accepted.recheck_passed
    assert not blocked.released and blocked.error_type is None
    assert blocked.outcome in {"search_limit", "timeout", "infeasible", "needs_substitution"}
    if variant == "door":
        # The core precheck now proves the 1 cm deficit before search. Recovery exposes
        # that fact to its caller; without an agent it still releases no replacement.
        assert blocked.recovery.attempts[-1].result.status == "infeasible"
        assert any(
            v.code == "NO_WALKWAY" and v.amount_cm == 1
            for v in blocked.recovery.feedback.violations
        )
    solved = accepted.recovery.attempts[-1].result.plan
    if variant == "corridor":
        pin = next(p for p in solved.placements if p.item == "chair")
        assert pin == valid.context.pinned_placements[0]
    # Same independently accepted placement, with only the 1 cm room change.
    # This is direct NO_WALKWAY evidence, not an inference from search_limit.
    changed = invalid.room.model_dump()
    changed.update(id=valid.room.id, name=valid.room.name)
    report = verify_plan(Room.model_validate(changed), solved, valid.context)
    assert not report.passed and not report.input_issues
    assert "NO_WALKWAY" in {v.code for v in report.violations}
    assert before == (valid.input_hash(), invalid.input_hash())
    summary = summarize_stress([accepted, blocked])
    assert summary["requests"] == 2 and summary["expected_withheld_requests"] == 1
    assert summary["expected_verified_requests"] == summary["verified_capability_cases"] == 1
    assert summary["plan_found_rate_all_requests"] == 0.5
    assert summary["unsafe_releases_in_blocked_cases"] == 0


@pytest.mark.parametrize(
    "variant", ["l_shape", "l_shape_inner_slope", "opposing_slopes", "directional_use"]
)
def test_capability_cases_keep_required_items_and_exact_inputs(variant: str) -> None:
    # This checks capability/integrity, not three-second benchmark performance. Give
    # shared CI runners time to finish the real solve and independent checks; retain
    # the candidate limit and the benchmark's separate, unchanged default time budget.
    case = next(
        c
        for c in _cases(time_limit_s=15)
        if c.variant == variant and c.context.budget_cents == 50000
    )
    before = case.input_hash()
    result = evaluate_case(case)
    assert result.released and result.recheck_passed, result.model_dump_json(indent=2)
    solved = result.recovery.attempts[-1].result.plan
    assert set(case.context.required_item_ids) <= {item.id for item in solved.items}
    assert before == case.input_hash()


def test_mutation_cannot_turn_a_changed_policy_into_usable_positive_evidence(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    case = _cases()[0]
    original = case.input_hash()

    def mutate_then_solve(value: BenchmarkCase) -> CaseResult:
        value.context.policy.walkway_width_cm = 50
        return evaluate_case(value)

    monkeypatch.setattr(adversarial, "build_cases", lambda *_: [case])
    monkeypatch.setattr(adversarial, "evaluate_case", mutate_then_solve)
    output = tmp_path.resolve() / "mutated"
    monkeypatch.setattr(sys, "argv", ["adversarial", "--output", str(output)])
    assert adversarial.main() == 1
    summary = json.loads((output / "summary.json").read_text())
    assert summary["released_plans"] == 1
    assert summary["input_mutations"] == [case.id]
    assert summary["positive_results_usable"] is False
    saved_input = json.loads((output / "inputs" / (case.id + ".json")).read_text())
    assert saved_input["input_hash"] == original
    assert saved_input["context"]["policy"]["walkway_width_cm"] == 60
