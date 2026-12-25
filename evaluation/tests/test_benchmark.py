"""Benchmark integrity tests; aggregate numbers here are synthetic examples, not results."""

import json
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

from evaluation.benchmark import (
    CaseResult,
    SyntheticProfile,
    _augment,
    build_cases,
    evaluate_case,
    main,
    summarize,
)
from evaluation.dataset import SourceSplit
from evaluation.prepare_data import validate_development
from roomcraft_schema import DoorOpening, Room, SolveLimits
from roomcraft_solver.checker import _headroom_deficits, _wall_strip

DATA = Path(__file__).resolve().parents[1] / "data"


def _cases():
    split = SourceSplit.model_validate_json((DATA / "source-split.json").read_text())
    records = validate_development(DATA / "dev", split)
    profile = SyntheticProfile.model_validate_json(
        (DATA / "synthetic-engine-profile.json").read_text()
    )
    return build_cases(records, profile, SolveLimits(time_limit_s=3, max_candidates=40), split)


def test_each_dev_source_keeps_all_budgets_in_one_partition() -> None:
    cases = _cases()
    assert len(cases) == 60 and len({c.id for c in cases}) == 60
    assert len({c.source_group for c in cases}) == 20
    for source in {c.source_group for c in cases}:
        group = [c for c in cases if c.source_group == source]
        assert {c.context.budget_cents for c in group} == {25000, 50000, 90000}
        assert len({c.variant for c in group}) == 1
    assert {c.variant for c in cases} == {"flat", "slope", "radiator", "keep_free"}
    assert len({c.input_hash() for c in cases}) == 60
    assert [c.input_hash() for c in _cases()] == [c.input_hash() for c in cases]


def test_real_engine_smoke_preserves_recovery_and_rechecks_plan() -> None:
    result = evaluate_case(_cases()[0])
    assert result.outcome == "verified", result
    assert result.released and result.recheck_passed
    assert result.revision_rounds == 1 and result.resolved_by == "rule"
    assert result.recovery.attempts[0].result.status == "infeasible"
    assert result.independent_recheck.passed
    assert result.model_calls == 0 and result.cost_scope == "engine_only_no_model_calls"


@pytest.mark.parametrize("reserve", [0, 5])
def test_cli_records_explicit_recovery_candidate_limit(
    reserve: int, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    output = tmp_path / "smoke"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "benchmark",
            "--max-cases",
            "1",
            "--max-recovery-candidates",
            str(reserve),
            "--output",
            str(output),
        ],
    )
    assert main() == 0
    manifest = json.loads((output / "manifest.json").read_text())
    assert manifest["limits"]["max_candidates"] == 40
    assert manifest["limits"]["max_recovery_candidates"] == reserve
    assert manifest["selected_case_count"] == 1 and manifest["full_case_count"] == 60
    summary = json.loads((output / "summary.json").read_text())
    assert summary["requests"] == 1 and summary["total_candidates"] <= 40 + reserve


def test_all_development_slopes_leave_full_door_approaches_at_standing_height() -> None:
    for case in _cases():
        if case.variant != "slope":
            continue
        for door in case.room.openings:
            if isinstance(door, DoorOpening):
                approach = _wall_strip(
                    case.room,
                    door.wall,
                    door.offset_cm,
                    door.width_cm,
                    case.context.policy.walkway_width_cm,
                )
                assert not _headroom_deficits(case.room, approach, 200), case.id


@pytest.mark.parametrize("wall", range(4))
@pytest.mark.parametrize("offset", [0, 210])
def test_slope_augmentation_preserves_corner_doorways(wall: int, offset: int) -> None:
    room = Room(
        schema_version="1.0",
        id="corner",
        revision=1,
        ceiling_height_cm=250,
        outline=[{"x_cm": x, "y_cm": y} for x, y in [(0, 0), (300, 0), (300, 300), (0, 300)]],
        openings=[
            DoorOpening(
                id="entry",
                kind="door",
                wall=wall,
                offset_cm=offset,
                width_cm=90,
                hinge="start",
                swing="inward",
            )
        ],
    )
    before = room.model_dump()
    augmented, variant = _augment(room, 1)
    assert variant == "slope"
    assert augmented.sloped_zones[0].wall != wall
    assert not _headroom_deficits(augmented, _wall_strip(room, wall, offset, 90, 60), 200)
    assert room.model_dump() == before


def test_no_safe_slope_wall_is_explicitly_labelled_without_changing_source() -> None:
    room = Room(
        schema_version="1.0",
        id="four_doors",
        revision=1,
        ceiling_height_cm=250,
        outline=[{"x_cm": x, "y_cm": y} for x, y in [(0, 0), (300, 0), (300, 300), (0, 300)]],
        openings=[
            DoorOpening(
                id=f"entry_{wall}",
                kind="door",
                wall=wall,
                offset_cm=100,
                width_cm=90,
                hinge="start",
                swing="inward",
            )
            for wall in range(4)
        ],
    )
    augmented, variant = _augment(room, 1)
    assert variant == "slope_skipped_no_safe_wall"
    assert augmented.model_dump() == room.model_dump()


@pytest.mark.parametrize("room_id", ["hf_gen003715", "hf_gen001198", "hf_gen000840"])
def test_grid_fallback_resolves_measured_development_failures(room_id: str) -> None:
    case = next(c for c in _cases() if c.room.id == room_id and c.context.budget_cents == 25000)
    before = case.selection.model_dump()
    result = evaluate_case(case)
    assert result.outcome == "verified" and result.recheck_passed, result
    assert result.recovery.attempts[-1].result.grid_search_attempted
    solved = result.recovery.attempts[-1].result
    assert solved.rejected_candidates >= 1
    assert not solved.first_candidate_rejection.passed
    assert solved.candidate_rejection_codes["NO_WALKWAY"] >= 1
    assert case.selection.model_dump() == before


def test_infeasible_grid_trial_does_not_claim_unrestricted_infeasibility(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from ortools.sat.python import cp_model

    from roomcraft_solver.placement import solve_layout
    from roomcraft_solver.placement_model import PlacementModel

    case = next(
        c for c in _cases() if c.room.id == "hf_gen003715" and c.context.budget_cents == 50000
    )
    case.limits.max_candidates = 2

    def impossible_trial(*args: object) -> cp_model.CpModel:
        model = cp_model.CpModel()
        model.add_bool_or([])
        return model

    monkeypatch.setattr(PlacementModel, "grid_trial", impossible_trial)
    # Test the unrestricted solve itself. Recovery may legitimately find a plan
    # after removing optional furniture, which does not establish infeasibility.
    result = solve_layout(case.room, case.selection, case.context, case.limits)
    assert result.status == "search_limit"
    assert result.grid_search_attempted


def test_summary_keeps_errors_timeouts_and_missing_plans_in_denominator() -> None:
    common = {
        "source_group": "synthetic_source",
        "variant": "flat",
        "budget_cents": 25000,
        "input_hash": "synthetic_hash",
        "revision_rounds": 0,
        "resolved_by": None,
    }
    results = [
        CaseResult(
            **common,
            case_id="ok",
            outcome="verified",
            elapsed_s=1,
            released=True,
            recheck_passed=True,
        ),
        CaseResult(
            **common,
            case_id="timeout",
            outcome="timeout",
            elapsed_s=3,
            released=False,
            recheck_passed=False,
        ),
        CaseResult(
            **common,
            case_id="error",
            outcome="error",
            elapsed_s=2,
            released=False,
            recheck_passed=False,
        ),
        CaseResult(
            **common,
            case_id="bad",
            outcome="verified",
            elapsed_s=2,
            released=True,
            recheck_passed=False,
        ),
    ]
    summary = summarize(results)
    assert summary["requests"] == 4 and summary["released_plans"] == 2
    assert summary["pass_rate_of_released"] == 0.5
    assert summary["plan_found_rate_all_requests"] == 0.25
    assert summary["release_gate_failures"] == 1
    assert summary["median_engine_seconds"] == 2 and summary["p95_engine_seconds_nearest_rank"] == 3


def test_empty_results_do_not_claim_perfect_verification() -> None:
    summary = summarize([])
    assert summary["pass_rate_of_released"] is None
    assert summary["plan_found_rate_all_requests"] is None
    assert summary["median_engine_seconds"] is None


def test_profile_cannot_silently_drop_a_budget_band() -> None:
    profile = SyntheticProfile.model_validate_json(
        (DATA / "synthetic-engine-profile.json").read_text()
    )
    payload = profile.model_dump()
    payload["budgets_cents"] = [30000, 50000, 90000]
    with pytest.raises(ValidationError, match="three proposal budget bands"):
        SyntheticProfile.model_validate(payload)
