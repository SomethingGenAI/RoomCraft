"""CP-SAT boundary cases and its mandatory independent release gate."""

from __future__ import annotations

import pytest
from ortools.sat.python import cp_model

from roomcraft_schema import (
    ItemPlacement,
    KeepFreeZone,
    Obstacle,
    OwnedItem,
    OwnedRef,
    Placement,
    Plan,
    Point,
    Preference,
    Room,
    SlopedZone,
    SolveLimits,
    VerificationContext,
    Violation,
    WindowOpening,
    can_show_plan,
)
from roomcraft_solver.checker import report_is_current, verify_plan
from roomcraft_solver.placement import solve_layout
from roomcraft_solver.placement_model import PlacementModel


@pytest.fixture
def limits() -> SolveLimits:
    return SolveLimits(time_limit_s=5, max_candidates=30)


def test_grid_trial_preserves_exact_off_grid_pin(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    context.pinned_placements = [ItemPlacement(item="cabinet", x_cm=101, y_cm=103, rotation=0)]
    context.pinned_product_ids = {"cabinet": "test_product"}
    plan.items[0].pinned = True
    model = PlacementModel(room, plan, context)
    trial = model.grid_trial({"cabinet"}, 5)
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 1
    assert solver.solve(trial) in (cp_model.OPTIMAL, cp_model.FEASIBLE)
    assert solver.value(model.items["cabinet"].x) == 101
    assert solver.value(model.items["cabinet"].y) == 103


def _resize(plan: Plan, context: VerificationContext, **values: int) -> None:
    snapshot = context.products["test_product"].model_copy(update=values)
    context.products["test_product"] = snapshot
    plan.items[0].snapshot = snapshot


def _pin(plan: Plan, context: VerificationContext, x: int, y: int, rotation: int = 0) -> None:
    plan.items[0].pinned = True
    position = ItemPlacement(item="cabinet", x_cm=x, y_cm=y, rotation=rotation)
    context.pinned_placements = [position]
    context.pinned_product_ids = {"cabinet": "test_product"}
    plan.placements = [position]


def _geometry_agrees(room: Room, plan: Plan, context: VerificationContext, valid: bool) -> None:
    """Use fixed candidates to compare independent geometry, excluding walkway policy."""
    context.policy.walkway_width_cm = 1
    model = PlacementModel(room, plan, context)
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 2
    solver.parameters.num_search_workers = 1
    result = solver.solve(model.model)
    assert result in ((cp_model.OPTIMAL, cp_model.FEASIBLE) if valid else (cp_model.INFEASIBLE,))
    report = verify_plan(room, plan, context)
    assert not report.input_issues
    assert (not [v for v in report.violations if v.code != "NO_WALKWAY"]) == valid


def test_places_and_verifies_without_mutating_proposal(
    room: Room, plan: Plan, context: VerificationContext, limits: SolveLimits
) -> None:
    original = plan.model_dump()
    result = solve_layout(room, plan, context, limits)
    assert result.status == "verified", result
    assert result.attempts >= 1
    assert verify_plan(room, result.plan, context).passed
    assert report_is_current(result.report, room, result.plan, context)
    assert can_show_plan(result.plan, room, context)
    assert plan.model_dump() == original


@pytest.mark.parametrize("valid", [True, False])
@pytest.mark.parametrize(
    "constraint",
    [
        "wall",
        "ceiling",
        "obstacle",
        "radiator",
        "keep_free",
        "window",
        "door",
        "overlap",
        "clearance",
    ],
)
def test_hard_geometry_boundaries(
    room: Room, plan: Plan, context: VerificationContext, valid: bool, constraint: str
) -> None:
    x, y = 100, 100
    if constraint == "wall":
        x = 250 if valid else 251
    elif constraint == "ceiling":
        _resize(plan, context, height_cm=250 if valid else 251)
    elif constraint in ("obstacle", "radiator"):
        margin = 10 if constraint == "radiator" else 0
        room.obstacles = [
            Obstacle(
                id="block",
                kind="radiator" if margin else "pillar",
                x_cm=150 + margin if valid else 149 + margin,
                y_cm=100,
                w_cm=20,
                d_cm=20,
                height_cm=80,
            )
        ]
    elif constraint == "keep_free":
        room.keep_free_zones = [
            KeepFreeZone(id="reserve", x_cm=150 if valid else 149, y_cm=100, w_cm=20, d_cm=20)
        ]
    elif constraint == "window":
        room.openings.append(
            WindowOpening(
                id="window", kind="window", wall=0, offset_cm=100, width_cm=80, sill_height_cm=74
            )
        )
        y = 60 if valid else 59
    elif constraint == "door":
        x, y = (80 if valid else 79), 220
    elif constraint in ("overlap", "clearance"):
        # Free owned furniture is pinned by a fixed room position in this test.
        ox, oy = (
            ((150 if valid else 149), 100)
            if constraint == "overlap"
            else (100, 170 if valid else 169)
        )
        room.owned_items = [
            OwnedItem(
                id="own",
                label="test block",
                w_cm=20,
                d_cm=20,
                height_cm=50,
                mode="fixed",
                placement=Placement(x_cm=ox, y_cm=oy, rotation=0),
            )
        ]
        plan.items.append(OwnedRef(id="block", source="owned", owned_item_id="own"))
        context.access_sides["block"] = ["front"]
    _pin(plan, context, x, y)
    if room.owned_items:
        plan.placements.append(
            ItemPlacement(item="block", **room.owned_items[0].placement.model_dump())
        )
    _geometry_agrees(room, plan, context, valid)


@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
@pytest.mark.parametrize("valid", [True, False])
def test_operational_clearance_rotates(
    room: Room, plan: Plan, context: VerificationContext, rotation: int, valid: bool
) -> None:
    # Twenty cm operational clearance reaches the wall exactly, or extends one cm out.
    positions = {0: (100, 230), 90: (20, 100), 180: (100, 20), 270: (230, 100)}
    x, y = positions[rotation]
    dx, dy = {0: (0, 1), 90: (-1, 0), 180: (0, -1), 270: (1, 0)}[rotation]
    _pin(plan, context, x + (not valid) * dx, y + (not valid) * dy, rotation)
    _geometry_agrees(room, plan, context, valid)


@pytest.mark.parametrize("wall", [0, 1, 2, 3])
@pytest.mark.parametrize("valid", [True, False])
def test_roof_uses_whole_footprint_and_exact_height_boundary(
    room: Room, plan: Plan, context: VerificationContext, wall: int, valid: bool
) -> None:
    # 150 cm rise over 180 cm: a 200 cm item needs exactly 120 cm from the wall.
    room.sloped_zones = [SlopedZone(id="roof", wall=wall, low_height_cm=100, full_height_at_cm=180)]
    _resize(plan, context, height_cm=200, front_clearance_cm=0)
    positions = {0: (100, 120), 1: (130, 100), 2: (100, 130), 3: (120, 100)}
    x, y = positions[wall]
    dx, dy = {0: (0, -1), 1: (1, 0), 2: (0, 1), 3: (-1, 0)}[wall]
    _pin(plan, context, x + (not valid) * dx, y + (not valid) * dy)
    _geometry_agrees(room, plan, context, valid)


@pytest.mark.parametrize(
    "rotation,wall,x,y,dx,dy",
    [
        (0, 2, 100, 80, 0, 1),
        (90, 3, 170, 100, -1, 0),
        (180, 0, 100, 170, 0, -1),
        (270, 1, 80, 100, 1, 0),
    ],
)
@pytest.mark.parametrize("overrun", [0, 1])
def test_pinned_operating_volume_roof_boundary_is_enforced_by_solver(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    limits: SolveLimits,
    rotation: int,
    wall: int,
    x: int,
    y: int,
    dx: int,
    dy: int,
    overrun: int,
) -> None:
    _resize(plan, context, height_cm=200, front_clearance_cm=50)
    room.sloped_zones = [SlopedZone(id="roof", wall=wall, low_height_cm=100, full_height_at_cm=180)]
    _pin(plan, context, x + overrun * dx, y + overrun * dy, rotation)
    result = solve_layout(room, plan, context, limits)
    assert result.status == ("infeasible" if overrun else "verified"), result
    if overrun:
        assert result.plan is None
        assert {v.code for v in result.report.violations} == {"CLEARANCE_BLOCKED"}
    else:
        assert result.plan.placements == plan.placements
        assert verify_plan(room, result.plan, context).passed


@pytest.mark.parametrize("valid", [True, False])
def test_fractional_roof_threshold_rounds_up(
    room: Room, plan: Plan, context: VerificationContext, valid: bool
) -> None:
    room.sloped_zones = [SlopedZone(id="roof", wall=0, low_height_cm=100, full_height_at_cm=100)]
    _resize(plan, context, height_cm=200)
    _pin(plan, context, 100, 67 if valid else 66)
    _geometry_agrees(room, plan, context, valid)


@pytest.fixture
def l_room(room: Room) -> Room:
    room.outline = [
        Point(x_cm=x, y_cm=y)
        for x, y in [(0, 0), (300, 0), (300, 150), (150, 150), (150, 300), (0, 300)]
    ]
    room.openings[0].wall = 5
    return room


@pytest.mark.parametrize("valid", [True, False])
def test_concave_outline_excludes_missing_corner(
    l_room: Room, plan: Plan, context: VerificationContext, valid: bool
) -> None:
    _pin(plan, context, 100 if valid else 101, 160)
    _geometry_agrees(l_room, plan, context, valid)


@pytest.mark.parametrize(
    "field", ["budget", "product", "required", "pin", "access", "entrance", "target"]
)
def test_mismatched_inputs_never_release_a_plan(
    room: Room, plan: Plan, context: VerificationContext, limits: SolveLimits, field: str
) -> None:
    if field == "budget":
        plan.budget_cents += 1
    elif field == "product":
        plan.items[0].snapshot = plan.items[0].snapshot.model_copy(update={"price_cents": 1})
    elif field == "required":
        context.required_item_ids.append("missing")
    elif field == "pin":
        plan.items[0].pinned = True
    elif field == "access":
        context.access_sides.clear()
    elif field == "entrance":
        context.entrance_id = "missing"
    else:
        plan.preferences = [Preference(type="near", item="cabinet", target="missing", weight=1)]
    result = solve_layout(room, plan, context, limits)
    assert result.status == "invalid_input"
    assert result.plan is None


def test_budget_failure_precedes_placement(
    room: Room, plan: Plan, context: VerificationContext, limits: SolveLimits
) -> None:
    context.budget_cents = plan.budget_cents = 10999
    result = solve_layout(room, plan, context, limits)
    assert result.status == "infeasible" and result.attempts == 0
    assert any(v.code == "OVER_BUDGET" and v.amount_cents == 1 for v in result.report.violations)


def test_no_walkway_candidate_is_excluded(
    room: Room, plan: Plan, context: VerificationContext, limits: SolveLimits
) -> None:
    # Local access exists, but a full-height room divider disconnects it from the door.
    _pin(plan, context, 180, 100)
    room.obstacles = [
        Obstacle(id="divider", kind="pillar", x_cm=100, y_cm=0, w_cm=10, d_cm=300, height_cm=250)
    ]
    result = solve_layout(room, plan, context, limits)
    assert result.status == "infeasible", result
    assert result.attempts == 1
    assert {v.code for v in result.report.violations} == {"NO_WALKWAY"}


def test_candidate_limit_is_not_infeasibility(
    room: Room, plan: Plan, context: VerificationContext, limits: SolveLimits
) -> None:
    _pin(plan, context, 180, 100)
    room.obstacles = [
        Obstacle(id="divider", kind="pillar", x_cm=100, y_cm=0, w_cm=10, d_cm=300, height_cm=250)
    ]
    limits.max_candidates = 1
    result = solve_layout(room, plan, context, limits)
    assert result.status == "search_limit" and result.plan is None


def test_timeout_is_not_infeasibility(
    room: Room, plan: Plan, context: VerificationContext, limits: SolveLimits
) -> None:
    limits.time_limit_s = 1e-9
    result = solve_layout(room, plan, context, limits)
    assert result.status == "timeout" and result.plan is None


def test_verifier_resource_limit_blocks_release(
    room: Room, plan: Plan, context: VerificationContext, limits: SolveLimits
) -> None:
    context.policy.max_grid_nodes = 1
    result = solve_layout(room, plan, context, limits)
    assert result.status == "search_limit" and result.plan is None


def test_fixed_owned_and_trusted_pins_override_proposal_positions(
    room: Room, plan: Plan, context: VerificationContext, limits: SolveLimits
) -> None:
    _pin(plan, context, 100, 100)
    room.owned_items = [
        OwnedItem(
            id="own",
            label="owned",
            w_cm=50,
            d_cm=50,
            height_cm=60,
            mode="fixed",
            placement=Placement(x_cm=200, y_cm=0, rotation=0),
        )
    ]
    plan.items.append(OwnedRef(id="own_ref", source="owned", owned_item_id="own"))
    context.access_sides["own_ref"] = ["front"]
    plan.placements = []
    result = solve_layout(room, plan, context, limits)
    assert result.status == "verified", result
    actual = {p.item: p for p in result.plan.placements}
    assert actual["cabinet"] == context.pinned_placements[0]
    assert actual["own_ref"] == ItemPlacement(item="own_ref", x_cm=200, y_cm=0, rotation=0)


@pytest.mark.parametrize("kind", ["near", "far_from", "facing", "against_wall", "in_corner"])
def test_preferences_are_soft_and_solve_to_independent_validity(
    room: Room, plan: Plan, context: VerificationContext, limits: SolveLimits, kind: str
) -> None:
    target = None if kind in ("against_wall", "in_corner") else "entry"
    plan.preferences = [Preference(type=kind, item="cabinet", target=target, weight=5)]
    result = solve_layout(room, plan, context, limits)
    assert result.status == "verified", result
    assert verify_plan(room, result.plan, context).passed


@pytest.mark.parametrize(
    "x,y,expected_cm", [(0, 0, 0), (100, 0, 100), (100, 100, 150), (250, 100, 0)]
)
def test_corner_scores_real_convex_vertices_and_respects_pins(
    l_room: Room, plan: Plan, context: VerificationContext, x: int, y: int, expected_cm: int
) -> None:
    # The missing bottom right of this L creates a reflex vertex at (150, 150).
    _pin(plan, context, x, y, rotation=0 if y == 0 else 180)
    plan.preferences = [Preference(type="in_corner", item="cabinet", weight=1)]
    model = PlacementModel(l_room, plan, context)
    solver = cp_model.CpSolver()
    solver.parameters.num_search_workers = 1
    assert solver.solve(model.model) == cp_model.OPTIMAL
    assert solver.objective_value == 2 * expected_cm


@pytest.mark.parametrize("side", ["left", "right", "top", "bottom"])
@pytest.mark.parametrize("kind", ["against_wall", "long_side_against_wall"])
def test_requested_outer_wall_in_l_room(
    l_room: Room,
    plan: Plan,
    context: VerificationContext,
    limits: SolveLimits,
    kind: str,
    side: str,
) -> None:
    if side == "bottom":
        l_room.openings[0].wall = 0  # Leave the short bottom leg clear of the door swing.
    _resize(plan, context, w_cm=100, d_cm=50)
    plan.preferences = [Preference(type=kind, item="cabinet", weight=5, wall_side=side)]
    result = solve_layout(l_room, plan, context, limits)
    assert result.plan and verify_plan(l_room, result.plan, context).passed
    (pose,) = result.plan.placements
    w, d = (100, 50) if pose.rotation % 180 == 0 else (50, 100)
    gaps = {
        "left": pose.x_cm,
        "right": 300 - pose.x_cm - w,
        "top": pose.y_cm,
        "bottom": 300 - pose.y_cm - d,
    }
    assert gaps[side] == 0
    if kind == "long_side_against_wall":
        assert (w > d) == (side in ("top", "bottom"))


def test_requested_wall_never_overrides_pin(
    room: Room, plan: Plan, context: VerificationContext, limits: SolveLimits
) -> None:
    _pin(plan, context, 0, 80)
    plan.preferences = [
        Preference(type="against_wall", item="cabinet", weight=5, wall_side="right")
    ]
    result = solve_layout(room, plan, context, limits)
    assert result.plan and result.plan.placements == context.pinned_placements


@pytest.mark.parametrize("rotation,expected_cm", [(0, 100), (270, 0)])
def test_long_edge_distinguishes_which_side_touches_the_wall(
    room: Room, plan: Plan, context: VerificationContext, rotation: int, expected_cm: int
) -> None:
    _resize(plan, context, w_cm=100, d_cm=50)
    _pin(plan, context, x=0, y=100, rotation=rotation)
    plan.preferences = [Preference(type="long_side_against_wall", item="cabinet", weight=1)]
    model = PlacementModel(room, plan, context)
    solver = cp_model.CpSolver()
    assert solver.solve(model.model) == cp_model.OPTIMAL
    assert solver.objective_value == 2 * expected_cm


@pytest.mark.parametrize("wall", [0, 1, 2, 3])
def test_side_light_favors_a_seat_facing_along_the_window_wall(
    room: Room, plan: Plan, context: VerificationContext, limits: SolveLimits, wall: int
) -> None:
    room.openings.append(
        WindowOpening(
            id="win", kind="window", wall=wall, offset_cm=130, width_cm=80, sill_height_cm=100
        )
    )
    plan.preferences = [Preference(type="side_light", item="cabinet", target="win", weight=5)]
    result = solve_layout(room, plan, context, limits)
    assert result.plan and verify_plan(room, result.plan, context).passed
    seat = result.plan.placements[0]
    assert seat.rotation % 180 == (90 if wall in (0, 2) else 0)
    assert (seat.y_cm, 250 - seat.x_cm, 250 - seat.y_cm, seat.x_cm)[wall] == 0


def test_weight_changes_preferred_location(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    # Inspect the optimization independently of accessibility. Both targets are fixed openings.
    room.openings.append(
        WindowOpening(
            id="right", kind="window", wall=1, offset_cm=200, width_cm=80, sill_height_cm=100
        )
    )
    results = []
    for left_weight, right_weight in [(5, 1), (1, 5)]:
        plan.preferences = [
            Preference(type="near", item="cabinet", target="entry", weight=left_weight),
            Preference(type="near", item="cabinet", target="right", weight=right_weight),
        ]
        model = PlacementModel(room, plan, context)
        solver = cp_model.CpSolver()
        solver.parameters.num_search_workers = 1
        solver.parameters.max_time_in_seconds = 2
        assert solver.solve(model.model) == cp_model.OPTIMAL
        results.append(solver.value(model.items["cabinet"].x))
    assert results[0] < results[1]


@pytest.mark.parametrize("failure", ["geometry", "stale", "incomplete"])
def test_failed_independent_gate_never_releases_candidate(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    limits: SolveLimits,
    monkeypatch: pytest.MonkeyPatch,
    failure: str,
) -> None:
    # Deliberate checker fault injection tests the release gate, not production behaviour.
    def faulty_check(room: Room, candidate: Plan, context: VerificationContext):
        report = verify_plan(room, candidate, context)
        if len(candidate.placements) != len(candidate.items):
            return report
        if failure == "geometry":
            report.passed = False
            report.violations.append(Violation(code="OUT_OF_ROOM", items=["cabinet"]))
        elif failure == "stale":
            report.context_hash = "sha256:" + "0" * 64
        else:
            report.complete = report.passed = False
        return report

    monkeypatch.setattr("roomcraft_solver.placement.verify_plan", faulty_check)
    result = solve_layout(room, plan, context, limits)
    assert result.status == "error"
    assert result.plan is None


@pytest.mark.parametrize("change", ["policy", "pins", "access", "products"])
def test_display_gate_requires_the_exact_trusted_context(
    room: Room, plan: Plan, context: VerificationContext, change: str
) -> None:
    result = solve_layout(room, plan, context, SolveLimits(time_limit_s=5, max_candidates=30))
    assert result.status == "verified"
    assert not can_show_plan(result.plan, room)
    assert can_show_plan(result.plan, room, context)
    if change == "policy":
        context.policy.walkway_width_cm += 1
    elif change == "pins":
        context.pinned_placements = [result.plan.placements[0]]
        context.pinned_product_ids = {"cabinet": "test_product"}
    elif change == "access":
        context.access_sides["cabinet"] = ["back"]
    else:
        context.products["test_product"].price_cents += 1
    assert not can_show_plan(result.plan, room, context)


def test_search_deadline_still_verifies_the_best_feasible_candidate(
    room: Room, plan: Plan, context: VerificationContext, monkeypatch: pytest.MonkeyPatch
) -> None:
    now = 0.0
    real_solver = cp_model.CpSolver

    class FeasibleAtDeadline(real_solver):
        def solve(self, model: cp_model.CpModel) -> cp_model.CpSolverStatus:
            nonlocal now
            assert self.parameters.max_time_in_seconds == 2
            assert super().solve(model) in (cp_model.OPTIMAL, cp_model.FEASIBLE)
            now = 2.001
            return cp_model.FEASIBLE

    monkeypatch.setattr("roomcraft_solver.placement.monotonic", lambda: now)
    monkeypatch.setattr(cp_model, "CpSolver", FeasibleAtDeadline)
    limits = SolveLimits(time_limit_s=None, search_time_limit_s=2, max_candidates=30)

    result = solve_layout(room, plan, context, limits)

    assert result.status == "verified"
    assert result.plan is not None
    assert verify_plan(room, result.plan, context).passed
