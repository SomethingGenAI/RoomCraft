"""Synthetic spatial-policy cases; no human preference or real-room evidence."""

from __future__ import annotations

import hashlib
import json

import pytest
from ortools.sat.python import cp_model
from pydantic import ValidationError

from roomcraft_schema import (
    DoorOpening,
    FengShuiBed,
    FengShuiConfig,
    FengShuiReport,
    ItemPlacement,
    OwnedItem,
    OwnedRef,
    Placement,
    Plan,
    Point,
    Room,
    SolveLimits,
    VerificationContext,
    WindowOpening,
)
from roomcraft_solver.checker import context_hash, preview_placement, verify_plan
from roomcraft_solver.feng_shui import OBJECTIVE_SCALE, score_feng_shui
from roomcraft_solver.placement import solve_layout
from roomcraft_solver.placement_model import PlacementModel


@pytest.fixture
def enabled(context: VerificationContext) -> VerificationContext:
    context.feng_shui = FengShuiConfig(
        beds=[
            FengShuiBed(
                item_id="cabinet",
                product_id="test_product",
                catalogue_snapshot=context.catalogue_snapshot,
                headboard_side="back",
                semantics_confirmed=True,
            )
        ]
    )
    return context


def _score(room: Room, plan: Plan, context: VerificationContext) -> FengShuiReport:
    report = verify_plan(room, plan, context)
    assert report.passed, report
    result = score_feng_shui(room, plan, context, report)
    assert result is not None
    return result


def _pin(plan: Plan, context: VerificationContext, x: int, y: int, rotation: int = 0) -> None:
    plan.items[0].pinned = True
    pose = ItemPlacement(item="cabinet", x_cm=x, y_cm=y, rotation=rotation)
    context.pinned_placements = [pose]
    context.pinned_product_ids = {"cabinet": "test_product"}
    plan.placements = [pose]


def _model_agrees(room: Room, plan: Plan, context: VerificationContext) -> None:
    report = _score(room, plan, context)
    model = PlacementModel(room, plan, context)
    assert not model.model.validate()
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 2
    solver.parameters.num_search_workers = 1
    assert solver.solve(model.model) == cp_model.OPTIMAL
    assert solver.objective_value == report.weighted_penalty * OBJECTIVE_SCALE


def test_mode_off_preserves_context_hash_and_model(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    legacy_data = context.model_dump(mode="json", exclude={"feng_shui"})
    del legacy_data["policy"]["standing_headroom_cm"]
    for product in legacy_data["products"].values():
        for field in ("left_clearance_cm", "back_clearance_cm", "right_clearance_cm"):
            del product[field]
    legacy_hash = (
        "sha256:"
        + hashlib.sha256(
            json.dumps(legacy_data, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
    )
    assert context_hash(context) == legacy_hash
    assert score_feng_shui(room, plan, context, verify_plan(room, plan, context)) is None
    limits = SolveLimits(time_limit_s=5, max_candidates=30)
    a = solve_layout(room, plan, context, limits)
    b = solve_layout(room, plan, context.model_copy(update={"feng_shui": None}), limits)
    assert a.status == b.status == "verified"
    assert a.plan.placements == b.plan.placements
    assert a.feng_shui is b.feng_shui is None


@pytest.mark.parametrize(
    "rotation,x,y", [(0, 100, 0), (90, 250, 100), (180, 100, 250), (270, 0, 100)]
)
@pytest.mark.parametrize("local", ["front", "left", "back", "right"])
def test_complete_headboard_edge_rotates_from_explicit_side(
    room: Room, plan: Plan, enabled: VerificationContext, rotation: int, x: int, y: int, local: str
) -> None:
    # Hold the physical headboard direction fixed while changing the confirmed local side.
    offset = {"front": 0, "left": 90, "back": 180, "right": 270}
    adjusted = (rotation + 180 - offset[local]) % 360
    enabled.feng_shui.beds[0].headboard_side = local
    enabled.access_sides["cabinet"] = [
        {0: "back", 90: "right", 180: "front", 270: "left"}[offset[local]]
    ]
    product = enabled.products["test_product"].model_copy(update={"front_clearance_cm": 0})
    enabled.products["test_product"] = product
    plan.items[0].snapshot = product
    _pin(plan, enabled, x, y, adjusted)
    result = _score(room, plan, enabled)
    assert result.rules[0].status == "satisfied"
    assert result.rules[0].facts.headboard_direction == (rotation + 180) % 360
    _model_agrees(room, plan, enabled)


@pytest.mark.parametrize("gap,expected", [(0, "satisfied"), (5, "satisfied"), (6, "unsatisfied")])
def test_support_gap_boundary(
    room: Room, plan: Plan, enabled: VerificationContext, gap: int, expected: str
) -> None:
    _pin(plan, enabled, 100, gap)
    result = _score(room, plan, enabled)
    assert result.rules[0].status == expected
    assert result.rules[0].facts.minimum_wall_gap_cm == gap
    _model_agrees(room, plan, enabled)


@pytest.mark.parametrize("offset,overlap", [(150, 0), (149, 1), (100, 50)])
@pytest.mark.parametrize("kind", ["window", "door"])
def test_openings_break_solid_support_with_strict_projection_boundary(
    room: Room, plan: Plan, enabled: VerificationContext, offset: int, overlap: int, kind: str
) -> None:
    opening = (
        WindowOpening(
            id="head_opening",
            kind="window",
            wall=0,
            offset_cm=offset,
            width_cm=50,
            sill_height_cm=100,
        )
        if kind == "window"
        else DoorOpening(
            id="head_opening",
            kind="door",
            wall=0,
            offset_cm=offset,
            width_cm=50,
            hinge="start",
            swing="outward",
        )
    )
    room.openings.append(opening)
    _pin(plan, enabled, 100, 0)
    result = _score(room, plan, enabled)
    assert result.rules[0].status == ("unsatisfied" if overlap else "satisfied")
    assert result.rules[0].facts.maximum_opening_overlap_cm == overlap
    assert result.rules[1].status == (
        "unsatisfied" if overlap and kind == "window" else "satisfied"
    )
    _model_agrees(room, plan, enabled)


@pytest.mark.parametrize("offset,overlap", [(200, 0), (199, 1), (150, 50)])
def test_foot_strip_door_alignment_boundary(
    room: Room, plan: Plan, enabled: VerificationContext, offset: int, overlap: int
) -> None:
    room.openings.append(
        DoorOpening(
            id="foot_door",
            kind="door",
            wall=2,
            offset_cm=offset,
            width_cm=50,
            hinge="start",
            swing="outward",
        )
    )
    _pin(plan, enabled, 100, 0)
    result = _score(room, plan, enabled)
    assert result.rules[2].status == ("unsatisfied" if overlap else "satisfied")
    assert result.rules[2].facts.maximum_opening_overlap_cm == overlap
    _model_agrees(room, plan, enabled)


def test_partial_wall_at_concave_corner_is_not_full_support(
    room: Room, plan: Plan, enabled: VerificationContext
) -> None:
    room.outline = [
        Point(x_cm=x, y_cm=y)
        for x, y in [(0, 0), (300, 0), (300, 300), (150, 300), (150, 150), (0, 150)]
    ]
    room.openings = [
        DoorOpening(
            id="entry",
            kind="door",
            wall=0,
            offset_cm=200,
            width_cm=80,
            hinge="start",
            swing="outward",
        )
    ]
    product = enabled.products["test_product"].model_copy(
        update={"w_cm": 100, "front_clearance_cm": 0}
    )
    enabled.products["test_product"] = product
    plan.items[0].snapshot = product
    enabled.feng_shui.beds[0].headboard_side = "front"
    enabled.access_sides["cabinet"] = ["back"]
    _pin(plan, enabled, 100, 100)
    result = _score(room, plan, enabled)
    assert result.rules[0].status == "unsatisfied"
    _model_agrees(room, plan, enabled)


@pytest.mark.parametrize(
    "change", ["missing_side", "unconfirmed", "product", "snapshot", "no_snapshot", "absent"]
)
def test_unknown_or_changed_semantics_are_not_assessed(
    room: Room, plan: Plan, enabled: VerificationContext, change: str
) -> None:
    target = enabled.feng_shui.beds[0]
    if change == "missing_side":
        target.headboard_side = None
    elif change == "unconfirmed":
        target.semantics_confirmed = False
    elif change == "product":
        target.product_id = "old_product"
    elif change == "snapshot":
        target.catalogue_snapshot = "old_snapshot"
    elif change == "no_snapshot":
        target.catalogue_snapshot = None
    else:
        target.item_id = "removed_bed"
    result = _score(room, plan, enabled)
    assert result.not_assessed == 3
    assert result.satisfied == result.unsatisfied == result.weighted_penalty == 0
    assert not PlacementModel(room, plan, enabled).model.has_objective()


def test_no_bed_targets_does_not_claim_success(
    room: Room, plan: Plan, enabled: VerificationContext
) -> None:
    enabled.feng_shui.beds = []
    report = _score(room, plan, enabled)
    assert report.rules == []
    assert report.satisfied == report.unsatisfied == report.not_assessed == 0


def test_owned_confirmation_binds_room_revision(
    room: Room, plan: Plan, enabled: VerificationContext
) -> None:
    room.owned_items = [
        OwnedItem(
            id="my_bed",
            label="Synthetic bed",
            w_cm=50,
            d_cm=50,
            height_cm=50,
            mode="fixed",
            placement=Placement(x_cm=100, y_cm=0, rotation=0),
        )
    ]
    plan.items = [OwnedRef(id="cabinet", source="owned", owned_item_id="my_bed")]
    plan.placements = [ItemPlacement(item="cabinet", x_cm=100, y_cm=0, rotation=0)]
    enabled.feng_shui.beds = [
        FengShuiBed(
            item_id="cabinet",
            owned_item_id="my_bed",
            room_revision=room.revision,
            headboard_side="back",
            semantics_confirmed=True,
        )
    ]
    assert _score(room, plan, enabled).not_assessed == 0
    enabled.feng_shui.beds[0].room_revision += 1
    assert _score(room, plan, enabled).not_assessed == 3


def test_context_confirmation_changes_invalidate_reports(
    room: Room, plan: Plan, enabled: VerificationContext
) -> None:
    report = verify_plan(room, plan, enabled)
    previous_hash = context_hash(enabled)
    enabled.feng_shui.beds[0].headboard_side = "front"
    assert context_hash(enabled) != previous_hash
    with pytest.raises(ValueError, match="current successful"):
        score_feng_shui(room, plan, enabled, report)


def test_drag_requires_new_passed_report_and_recomputes_soft_rules(
    room: Room, plan: Plan, enabled: VerificationContext
) -> None:
    plan.placements[0].y_cm = 0
    original = _score(room, plan, enabled)
    assert original.rules[0].status == "satisfied"
    moved, report = preview_placement(
        room, plan, enabled, ItemPlacement(item="cabinet", x_cm=100, y_cm=50, rotation=0)
    )
    result = score_feng_shui(room, moved, enabled, report)
    assert result.rules[0].status == "unsatisfied"
    assert result.objective_mode == "recheck_only"
    bad, rejected = preview_placement(
        room, plan, enabled, ItemPlacement(item="cabinet", x_cm=280, y_cm=50, rotation=0)
    )
    with pytest.raises(ValueError, match="current successful"):
        score_feng_shui(room, bad, enabled, rejected)
    assert plan.placements[0].y_cm == 0


def test_pins_keep_valid_unmet_preferences_and_budget_hard(
    room: Room, plan: Plan, enabled: VerificationContext
) -> None:
    _pin(plan, enabled, 100, 100)
    limits = SolveLimits(time_limit_s=5, max_candidates=30)
    result = solve_layout(room, plan, enabled, limits)
    assert result.status == "verified"
    assert result.plan.placements == plan.placements
    assert result.feng_shui.unsatisfied == 1
    assert result.report.total_cents == 11000
    enabled.budget_cents = plan.budget_cents = 10999
    rejected = solve_layout(room, plan, enabled, limits)
    assert rejected.status == "infeasible"
    assert rejected.plan is rejected.feng_shui is None


def test_soft_preferences_do_not_relax_access(
    room: Room, plan: Plan, enabled: VerificationContext
) -> None:
    _pin(plan, enabled, 100, 0)
    enabled.access_sides["cabinet"] = ["back"]
    result = solve_layout(room, plan, enabled, SolveLimits(time_limit_s=5, max_candidates=30))
    assert result.status == "infeasible"
    assert result.plan is result.feng_shui is None


def test_paired_on_off_uses_same_hard_inputs_and_on_really_optimizes(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    limits = SolveLimits(time_limit_s=5, max_candidates=30)
    off = solve_layout(room, plan, context, limits)
    context.feng_shui = FengShuiConfig(
        beds=[
            FengShuiBed(
                item_id="cabinet",
                product_id="test_product",
                catalogue_snapshot=context.catalogue_snapshot,
                headboard_side="back",
                semantics_confirmed=True,
            )
        ]
    )
    standard_score = _score(room, off.plan, context)
    on = solve_layout(room, plan, context, limits)
    assert on.status == off.status == "verified"
    assert on.report.total_cents == off.report.total_cents
    assert on.plan.items == off.plan.items
    assert on.feng_shui.weighted_penalty <= standard_score.weighted_penalty
    assert on.feng_shui.weighted_penalty == 0
    assert on.feng_shui.objective_mode == "spatial_soft_objective"
    assert on.feng_shui.input_hash == on.report.input_hash
    assert on.feng_shui.context_hash == on.report.context_hash


@pytest.mark.parametrize("value", ["yes", 1])
def test_confirmation_is_strict_boolean(value: str | int) -> None:
    with pytest.raises(ValidationError):
        FengShuiBed(item_id="bed", product_id="p", semantics_confirmed=value)


def test_ambiguous_identity_and_duplicate_targets_are_rejected() -> None:
    with pytest.raises(ValidationError):
        FengShuiBed(item_id="bed", product_id="p", owned_item_id="own")
    bed = FengShuiBed(item_id="bed", product_id="p")
    with pytest.raises(ValidationError):
        FengShuiConfig(beds=[bed, bed])


@pytest.mark.parametrize("mirror", [False, True])
@pytest.mark.parametrize("turn", [0, 1, 2, 3])
def test_rule_scores_and_objective_survive_rotation_and_reflection(
    room: Room, plan: Plan, enabled: VerificationContext, mirror: bool, turn: int
) -> None:
    # Transform a non-square bed, headboard window and aligned foot door together.
    product = enabled.products["test_product"].model_copy(
        update={"w_cm": 80, "d_cm": 40, "front_clearance_cm": 0}
    )
    enabled.products["test_product"] = product
    plan.items[0].snapshot = product
    original = [
        ((0, 0), (300, 0)),
        ((300, 0), (300, 300)),
        ((300, 300), (0, 300)),
        ((0, 300), (0, 0)),
    ]

    def transform(point: tuple[int, int]) -> tuple[int, int]:
        x, y = point
        if mirror:
            x = 300 - x
        for _ in range(turn):
            x, y = 300 - y, x
        return x, y

    def opening_wall_and_offset(wall: int, offset: int, width: int) -> tuple[int, int]:
        (ax, ay), (bx, by) = original[wall]
        dx, dy = (bx - ax) // 300, (by - ay) // 300
        endpoints = [transform((ax + dx * t, ay + dy * t)) for t in (offset, offset + width)]
        for index, ((cx, cy), (ex, ey)) in enumerate(original):
            if cx == ex and all(x == cx for x, _ in endpoints):
                return index, min(abs(y - cy) for _, y in endpoints)
            if cy == ey and all(y == cy for _, y in endpoints):
                return index, min(abs(x - cx) for x, _ in endpoints)
        raise AssertionError("opening did not remain on an outline wall")

    room.openings = []
    for identifier, wall, offset, width, kind in (
        ("entry", 3, 20, 80, "door"),
        ("head_window", 0, 179, 40, "window"),
        ("foot_door", 2, 199, 50, "door"),
    ):
        wall, offset = opening_wall_and_offset(wall, offset, width)
        common = dict(id=identifier, wall=wall, offset_cm=offset, width_cm=width)
        room.openings.append(
            WindowOpening(**common, kind="window", sill_height_cm=100)
            if kind == "window"
            else DoorOpening(**common, kind="door", hinge="start", swing="outward")
        )
    corners = [transform((x, y)) for x, y in [(100, 0), (180, 0), (180, 40), (100, 40)]]
    # Horizontal reflection leaves the original north-facing headboard unchanged.
    rotation = turn * 90
    _pin(plan, enabled, min(x for x, _ in corners), min(y for _, y in corners), rotation)
    result = _score(room, plan, enabled)
    assert [r.status for r in result.rules] == ["unsatisfied"] * 3
    assert result.rules[1].facts.maximum_opening_overlap_cm == 1
    assert result.rules[2].facts.maximum_opening_overlap_cm == 1
    _model_agrees(room, plan, enabled)


def test_grid_fallback_reports_that_final_objective_was_cleared(
    room: Room, plan: Plan, enabled: VerificationContext, monkeypatch: pytest.MonkeyPatch
) -> None:
    from roomcraft_schema import CheckReport, Violation

    rejected_once = False

    def reject_first_candidate(
        room: Room, candidate: Plan, context: VerificationContext
    ) -> CheckReport:
        nonlocal rejected_once
        report = verify_plan(room, candidate, context)
        if candidate.placements and not rejected_once:
            rejected_once = True
            # Fault injection exercises the real grid fallback and final scoring path.
            report.passed = False
            report.violations.append(Violation(code="NO_WALKWAY", items=["cabinet"]))
        return report

    monkeypatch.setattr("roomcraft_solver.placement.verify_plan", reject_first_candidate)
    result = solve_layout(room, plan, enabled, SolveLimits(time_limit_s=5, max_candidates=30))
    assert result.status == "verified"
    assert result.grid_search_attempted
    assert result.feng_shui.objective_mode == "grid_feasibility_without_soft_objective"
    assert any("cleared every soft objective" in line for line in result.feng_shui.limitations)
    assert result.feng_shui.rules == _score(room, result.plan, enabled).rules


def test_recovery_substitution_does_not_inherit_bed_confirmation(
    room: Room, plan: Plan, enabled: VerificationContext
) -> None:
    from roomcraft_schema import RecoveryFeedback
    from roomcraft_solver.recovery import solve_with_recovery

    enabled.products["smaller"] = enabled.products["test_product"].model_copy(deep=True)
    too_large = enabled.products["test_product"].model_copy(update={"w_cm": 400, "d_cm": 400})
    enabled.products["test_product"] = too_large
    plan.items[0].snapshot = too_large

    def substitute(proposal: Plan, feedback: RecoveryFeedback) -> Plan:
        proposal.items[0].product_id = "smaller"
        proposal.items[0].snapshot = enabled.products["smaller"]
        return proposal

    result = solve_with_recovery(
        room, plan, enabled, SolveLimits(time_limit_s=5, max_candidates=30), substitute=substitute
    )
    assert result.status == "verified"
    final = result.attempts[-1].result
    assert final.plan.items[0].product_id == "smaller"
    assert final.feng_shui.not_assessed == 3
    assert final.feng_shui.satisfied == 0


def test_recovery_removed_bed_target_stays_not_assessed(
    room: Room, plan: Plan, enabled: VerificationContext
) -> None:
    from roomcraft_schema import CatalogueItem
    from roomcraft_solver.recovery import solve_with_recovery

    plan.items.append(
        CatalogueItem(
            id="optional_bed",
            source="catalogue",
            product_id="test_product",
            snapshot=enabled.products["test_product"],
            role="optional",
            priority=2,
        )
    )
    enabled.access_sides["optional_bed"] = ["front"]
    enabled.feng_shui.beds[0].item_id = "optional_bed"
    result = solve_with_recovery(
        room, plan, enabled, SolveLimits(time_limit_s=5, max_candidates=30)
    )
    assert result.status == "verified"
    assert result.attempts[-1].removed_item_id == "optional_bed"
    assert result.attempts[-1].result.feng_shui.not_assessed == 3
    assert result.attempts[-1].result.feng_shui.satisfied == 0


def test_solve_result_rejects_mismatched_or_failed_spatial_report(
    room: Room, plan: Plan, enabled: VerificationContext
) -> None:
    from roomcraft_schema import SolveResult

    result = solve_layout(room, plan, enabled, SolveLimits(time_limit_s=5, max_candidates=30))
    data = result.model_dump()
    data["feng_shui"]["context_hash"] = "sha256:" + "0" * 64
    with pytest.raises(ValidationError, match="verification inputs"):
        SolveResult.model_validate(data)
    data = result.model_dump()
    data["status"] = "timeout"
    data["plan"] = None
    with pytest.raises(ValidationError, match="verified final layout"):
        SolveResult.model_validate(data)


def test_failed_grid_trial_does_not_claim_final_objective_was_cleared(
    room: Room, plan: Plan, enabled: VerificationContext, monkeypatch: pytest.MonkeyPatch
) -> None:
    from roomcraft_schema import CheckReport, Violation

    rejected_once = False
    original_grid = PlacementModel.grid_trial

    def reject_first_candidate(
        room: Room, candidate: Plan, context: VerificationContext
    ) -> CheckReport:
        nonlocal rejected_once
        report = verify_plan(room, candidate, context)
        if candidate.placements and not rejected_once:
            rejected_once = True
            report.passed = False
            report.violations.append(Violation(code="NO_WALKWAY", items=["cabinet"]))
        return report

    def impossible_grid(
        self: PlacementModel, fixed_item_ids: set[str], grid_cm: int
    ) -> cp_model.CpModel:
        trial = original_grid(self, fixed_item_ids, grid_cm)
        trial.add_bool_or([])
        return trial

    monkeypatch.setattr("roomcraft_solver.placement.verify_plan", reject_first_candidate)
    monkeypatch.setattr(PlacementModel, "grid_trial", impossible_grid)
    result = solve_layout(room, plan, enabled, SolveLimits(time_limit_s=5, max_candidates=30))
    assert result.status == "verified"
    assert result.grid_search_attempted
    assert result.feng_shui.objective_mode == "spatial_soft_objective"
    assert not any("cleared every soft objective" in line for line in result.feng_shui.limitations)


def test_soft_preferences_do_not_relax_operating_clearance(
    room: Room, plan: Plan, enabled: VerificationContext
) -> None:
    _pin(plan, enabled, 100, 0)
    enabled.products["test_product"].back_clearance_cm = 20
    plan.items[0].snapshot.back_clearance_cm = 20
    result = solve_layout(room, plan, enabled, SolveLimits(time_limit_s=5, max_candidates=30))
    assert result.status == "infeasible"
    assert result.plan is result.feng_shui is None
