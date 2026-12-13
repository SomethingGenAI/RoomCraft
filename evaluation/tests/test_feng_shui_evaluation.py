"""Authored aggregation/error fixtures and real dev smoke; never final KPI evidence."""

from pathlib import Path

import pytest

from evaluation import feng_shui as evaluation
from evaluation.benchmark import BenchmarkCase, CaseResult, evaluate_case
from roomcraft_schema import SolveLimits, VerificationContext
from roomcraft_schema.feng_shui import FengShuiFacts, FengShuiReport, FengShuiRuleResult
from roomcraft_solver.checker import report_is_current, verify_plan
from roomcraft_solver.feng_shui import score_feng_shui


@pytest.fixture(scope="module")
def cases() -> list[BenchmarkCase]:
    return evaluation.load_development_cases(SolveLimits(time_limit_s=3, max_candidates=40))


@pytest.fixture(scope="module")
def verified(cases: list[BenchmarkCase]) -> CaseResult:
    result = evaluate_case(cases[0])
    assert result.released and result.recheck_passed
    return result


def test_pairs_cover_allocated_development_rooms_and_three_budgets(
    cases: list[BenchmarkCase],
) -> None:
    assert len(cases) == 60 and len({case.source_group for case in cases}) == 20
    for group in {case.source_group for case in cases}:
        assert {c.context.budget_cents for c in cases if c.source_group == group} == {
            25000,
            50000,
            90000,
        }
    for case in cases:
        before = evaluation.case_payload(case)
        a, b = evaluation.make_pair(case)
        assert evaluation.case_payload(a, hard_only=True) == evaluation.case_payload(
            b, hard_only=True
        )
        assert evaluation.case_payload(case) == before
        assert a.context.feng_shui is None
        bed = b.context.feng_shui.beds[0]
        assert bed.item_id == "bed" and bed.product_id == "test_bed"
        assert bed.headboard_side == "back" and bed.semantics_confirmed
        assert bed.catalogue_snapshot == case.context.catalogue_snapshot
        assert a.input_hash() != b.input_hash()


def test_pair_models_do_not_share_mutable_inputs(cases: list[BenchmarkCase]) -> None:
    original = cases[0]
    before = evaluation.case_payload(original)
    a, b = evaluation.make_pair(original)
    b.room.ceiling_height_cm += 1
    b.context.products["test_bed"].price_cents += 1
    b.selection.items[0].snapshot.height_cm += 1
    b.limits.random_seed += 1
    assert evaluation.case_payload(a) == before == evaluation.case_payload(original)


@pytest.mark.parametrize(
    "field", ["room", "selection", "budget", "product", "policy", "pin", "limits"]
)
def test_input_parity_rejects_non_mode_differences(cases: list[BenchmarkCase], field: str) -> None:
    a, b = evaluation.make_pair(cases[0])
    if field == "room":
        b.room.revision += 1
    elif field == "selection":
        b.selection.preferences[0].weight += 1
    elif field == "budget":
        b.context.budget_cents += 1
    elif field == "product":
        b.context.products["test_bed"].height_cm += 1
    elif field == "policy":
        b.context.policy.window_clearance_cm += 5
    elif field == "pin":
        b.context.pinned_product_ids["bed"] = "test_bed"
    else:
        b.limits.max_candidates += 1
    with pytest.raises(ValueError, match="identical"):
        evaluation.assert_input_parity(a, b)


@pytest.mark.parametrize("field", ["snapshot", "product", "dimensions", "already_enabled"])
def test_real_or_unrelated_products_do_not_inherit_authored_semantics(
    cases: list[BenchmarkCase], field: str
) -> None:
    a, b = evaluation.make_pair(cases[0])
    if field == "snapshot":
        a.context.catalogue_snapshot = "real_catalogue"
    elif field == "product":
        a.selection.items[0].product_id = "real_bed"
    elif field == "dimensions":
        a.selection.items[0].snapshot.height_cm += 1
    else:
        a.context.feng_shui = b.context.feng_shui
    with pytest.raises(ValueError, match="synthetic test_bed"):
        evaluation.make_pair(a)


def test_standard_plan_is_freshly_verified_for_scoring_without_mutation(
    cases: list[BenchmarkCase],
    verified: CaseResult,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    a, b = evaluation.make_pair(cases[0])
    engine = verified.model_copy(deep=True)
    original = engine.model_dump()
    final = engine.recovery.attempts[-1].result
    assert not report_is_current(final.report, a.room, final.plan, b.context)
    with pytest.raises(ValueError, match="current successful"):
        score_feng_shui(a.room, final.plan, b.context, final.report)
    monkeypatch.setattr(evaluation, "evaluate_case", lambda _: engine)
    calls = []

    def score(*args: object, **kwargs: object) -> FengShuiReport | None:
        calls.append(args[3])
        return score_feng_shui(*args, **kwargs)

    monkeypatch.setattr(evaluation, "score_feng_shui", score)
    raw = tmp_path / "standard.json"
    result = evaluation.evaluate_mode(a, b.context, raw_path=raw)
    assert result.assessment_state == "scored" and result.scoring_check.passed
    assert result.assessment.objective_mode == "recheck_only"
    assert calls == [result.scoring_check] and calls[0] != final.report
    assert engine.model_dump() == original
    assert CaseResult.model_validate_json(raw.read_text()).model_dump() == original


def test_failed_rescoring_check_is_retained_and_never_repaired(
    cases: list[BenchmarkCase], verified: CaseResult, monkeypatch: pytest.MonkeyPatch
) -> None:
    a, b = evaluation.make_pair(cases[0])
    engine = verified.model_copy(deep=True)
    before = engine.model_dump()
    monkeypatch.setattr(evaluation, "evaluate_case", lambda _: engine)
    bad = verify_plan(a.room, a.selection, b.context)  # Real unplaced candidate fails.
    assert not bad.passed
    monkeypatch.setattr(evaluation, "verify_plan", lambda *_: bad)

    def forbidden(*args: object, **kwargs: object) -> None:
        pytest.fail("failed hard checks must not enter scoring")

    monkeypatch.setattr(evaluation, "score_feng_shui", forbidden)
    result = evaluation.evaluate_mode(a, b.context)
    assert result.assessment_state == "recheck_failed" and result.scoring_check == bad
    assert result.assessment is None and engine.model_dump() == before


def test_scoring_exception_does_not_erase_original_engine_result(
    cases: list[BenchmarkCase],
    verified: CaseResult,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    a, b = evaluation.make_pair(cases[0])
    monkeypatch.setattr(evaluation, "evaluate_case", lambda _: verified.model_copy(deep=True))

    def fail(*args: object, **kwargs: object) -> None:
        raise RuntimeError("authored evaluation failure")

    monkeypatch.setattr(evaluation, "score_feng_shui", fail)
    raw = tmp_path / "raw.json"
    result = evaluation.evaluate_mode(a, b.context, raw_path=raw)
    assert result.assessment_state == "error" and result.assessment_error_type == "RuntimeError"
    assert result.engine.recheck_passed and result.scoring_check.passed
    assert CaseResult.model_validate_json(raw.read_text()) == verified


def test_pair_respects_requested_order_and_identical_context_for_scoring(
    cases: list[BenchmarkCase], monkeypatch: pytest.MonkeyPatch
) -> None:
    a, b = evaluation.make_pair(cases[0])
    calls = []

    def fake(
        case: BenchmarkCase, context: VerificationContext, **kwargs: object
    ) -> evaluation.ModeEvaluation:
        calls.append((case.context.feng_shui is not None, context))
        return _mode(case.id, found=False)

    monkeypatch.setattr(evaluation, "evaluate_mode", fake)
    result = evaluation.evaluate_pair(a, b, enabled_first=True)
    assert [call[0] for call in calls] == [True, False]
    assert calls[0][1] == calls[1][1] == b.context
    assert calls[0][1] is not calls[1][1]
    assert result.run_order == "enabled_then_standard"


def _mode(
    case_id: str, *, found: bool, statuses: list[str] | None = None, released: bool | None = None
) -> evaluation.ModeEvaluation:
    engine = CaseResult(
        case_id=case_id,
        source_group="authored_source",
        variant="flat",
        budget_cents=25000,
        input_hash="authored_hash",
        outcome="verified" if found else "timeout",
        elapsed_s=1,
        revision_rounds=0,
        resolved_by="initial" if found else None,
        released=found if released is None else released,
        recheck_passed=found,
    )
    assessment = None
    if statuses is not None:
        rules = [
            FengShuiRuleResult(
                item_id="bed",
                rule_id=rule,
                status=status,
                reason="Authored unit fixture",
                weight=1,
                source_ids=["authored_fixture"],
                facts=FengShuiFacts(),
            )
            for rule, status in zip(evaluation.RULE_IDS, statuses, strict=False)
        ]
        assessment = FengShuiReport(
            profile="spatial-bedroom-v1",
            input_hash="authored_hash",
            context_hash="authored_context",
            objective_mode="recheck_only",
            rules=rules,
            satisfied=statuses.count("satisfied"),
            unsatisfied=statuses.count("unsatisfied"),
            not_assessed=statuses.count("not_assessed"),
            weighted_penalty=statuses.count("unsatisfied"),
            limitations=["Authored aggregation test only"],
        )
    return evaluation.ModeEvaluation(
        engine=engine,
        assessment_state="scored" if assessment else "no_released_plan",
        assessment=assessment,
        assessment_elapsed_s=0,
    )


def _pair(
    case_id: str, a: evaluation.ModeEvaluation, b: evaluation.ModeEvaluation
) -> evaluation.PairEvaluation:
    return evaluation.PairEvaluation(
        case_id=case_id,
        source_group="authored_source",
        hard_inputs_hash="authored_inputs",
        run_order="standard_then_enabled",
        standard=a,
        enabled=b,
    )


def test_failures_missing_rules_and_explicit_unknowns_keep_denominators() -> None:
    yes, no, unknown = "satisfied", "unsatisfied", "not_assessed"
    pairs = [
        _pair(
            "improved",
            _mode("improved", found=True, statuses=[no, yes, yes]),
            _mode("improved", found=True, statuses=[yes, yes, yes]),
        ),
        _pair(
            "lost", _mode("lost", found=True, statuses=[yes, yes, yes]), _mode("lost", found=False)
        ),
        _pair(
            "unknown",
            _mode("unknown", found=True, statuses=[yes, unknown, yes]),
            _mode("unknown", found=True, statuses=[no, no, no]),
        ),
        _pair(
            "missing",
            _mode("missing", found=True, statuses=[yes]),
            _mode("missing", found=True, statuses=[no, no, no]),
        ),
        _pair(
            "both_fail",
            _mode("both_fail", found=False, released=True),
            _mode("both_fail", found=False),
        ),
    ]
    result = evaluation.summarize(pairs)
    assert result["requested_pairs"] == 5
    assert result["paired_plan_found"] == {
        "both_verified": 3,
        "standard_only": 1,
        "enabled_only": 0,
        "neither": 1,
    }
    assert result["standard"]["engine"]["pass_rate_of_released"] == 4 / 5
    assert result["enabled"]["engine"]["plan_found_rate_all_requests"] == 3 / 5
    assert result["standard"]["engine"]["release_gate_failures"] == 1
    assert result["enabled_minus_standard_verified_requests"] == -1
    rule = result["standard"]["rules"]["avoid_headboard_window"]
    assert rule == {
        "expected": 5,
        "assessed": 2,
        "satisfied": 2,
        "unsatisfied": 0,
        "not_assessed_including_missing": 3,
        "missing_report_or_rule": 2,
    }
    assert result["both_verified_and_all_rules_assessed_pairs"] == 1
    assert result["incomparable_penalty_pairs"] == 4
    assert result["conditional_penalty_comparison"]["enabled_lower"] == 1
    assert result["no_loss_k1_k2_claim"] is None


def test_empty_comparison_and_missing_scores_never_claim_success() -> None:
    empty = evaluation.summarize([])
    assert empty["standard"]["engine"]["pass_rate_of_released"] is None
    assert empty["conditional_penalty_comparison"]["mean_standard"] is None
    failed = evaluation.summarize(
        [_pair("none", _mode("none", found=False), _mode("none", found=False))]
    )
    assert failed["enabled"]["engine"]["plan_found_rate_all_requests"] == 0
    assert failed["conditional_penalty_comparison"]["mean_enabled_minus_standard"] is None
    assert failed["incomparable_penalty_pairs"] == 1
    for counts in failed["enabled"]["rules"].values():
        assert counts["expected"] == counts["missing_report_or_rule"] == 1


def test_duplicate_pairs_rejected() -> None:
    pair = _pair("same", _mode("same", found=False), _mode("same", found=False))
    with pytest.raises(ValueError, match="duplicate"):
        evaluation.summarize([pair, pair])
