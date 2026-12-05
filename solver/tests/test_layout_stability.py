"""Advisory previous poses prefer stable layouts while every hard check still runs."""

from __future__ import annotations

import pytest
from ortools.sat.python import cp_model

from roomcraft_schema import (
    ItemPlacement,
    Obstacle,
    Plan,
    Preference,
    Room,
    SolveLimits,
    VerificationContext,
)
from roomcraft_solver.checker import verify_plan
from roomcraft_solver.placement import solve_layout
from roomcraft_solver.placement_model import PlacementModel


def _solve(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    previous: list[ItemPlacement],
) -> Plan:
    result = solve_layout(
        room,
        plan,
        context,
        SolveLimits(time_limit_s=5, max_candidates=30),
        previous_placements=previous,
    )
    assert result.status == "verified", result
    assert result.plan is not None
    assert verify_plan(room, result.plan, context).passed
    return result.plan


@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
def test_feasible_previous_pose_is_retained_without_becoming_a_pin(
    room: Room, plan: Plan, context: VerificationContext, rotation: int
) -> None:
    previous = ItemPlacement(item="cabinet", x_cm=101, y_cm=103, rotation=rotation)
    original = previous.model_dump()
    actual = _solve(room, plan, context, [previous])
    assert actual.placements == [previous]
    assert not actual.items[0].pinned and context.pinned_placements == []
    assert previous.model_dump() == original


def test_new_obstacle_overrides_previous_pose(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    previous = ItemPlacement(item="cabinet", x_cm=100, y_cm=100, rotation=0)
    room.obstacles = [
        Obstacle(
            id="new_pillar", kind="pillar", x_cm=100, y_cm=100, w_cm=50, d_cm=50, height_cm=250
        )
    ]
    actual = _solve(room, plan, context, [previous])
    assert actual.placements != [previous]
    assert not actual.items[0].pinned


def test_hard_pin_overrides_conflicting_advisory_pose(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    pin = ItemPlacement(item="cabinet", x_cm=101, y_cm=103, rotation=0)
    plan.items[0].pinned = True
    context.pinned_placements = [pin]
    context.pinned_product_ids = {"cabinet": "test_product"}
    actual = _solve(
        room, plan, context, [ItemPlacement(item="cabinet", x_cm=200, y_cm=200, rotation=270)]
    )
    assert actual.placements == [pin]


def test_adding_an_item_keeps_unrelated_feasible_positions(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    second = plan.items[0].model_copy(update={"id": "second", "role": "optional", "priority": 2})
    new = plan.items[0].model_copy(update={"id": "new", "role": "optional", "priority": 3})
    plan.items.extend([second, new])
    plan.budget_cents = context.budget_cents = 33000
    context.access_sides.update({"second": ["front"], "new": ["front"]})
    previous = [
        ItemPlacement(item="cabinet", x_cm=120, y_cm=100, rotation=0),
        ItemPlacement(item="second", x_cm=200, y_cm=100, rotation=0),
    ]
    actual = _solve(room, plan, context, previous)
    poses = {p.item: p for p in actual.placements}
    assert all(poses[p.item] == p for p in previous)
    assert "new" in poses


@pytest.mark.parametrize("grid_trial", [False, True])
def test_explicit_preference_dominates_complete_movement_cost(
    room: Room, plan: Plan, context: VerificationContext, grid_trial: bool
) -> None:
    plan.preferences = [Preference(type="against_wall", item="cabinet", weight=1)]
    previous = ItemPlacement(item="cabinet", x_cm=100, y_cm=100, rotation=0)
    model = PlacementModel(room, plan, context, previous_placements=[previous])
    trial = model.grid_trial(set(), 5) if grid_trial else model.model
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 2
    solver.parameters.num_search_workers = 1
    assert solver.solve(trial) == cp_model.OPTIMAL
    item = model.items["cabinet"]
    x, y, x1, y1 = (solver.value(edge) for edge in item.box)
    assert min(x, y, model.width - x1, model.depth - y1) == 0
    assert (x, y) != (previous.x_cm, previous.y_cm)


def test_grid_trial_prefers_nearest_grid_pose_and_same_rotation(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    previous = ItemPlacement(item="cabinet", x_cm=102, y_cm=103, rotation=180)
    model = PlacementModel(room, plan, context, previous_placements=[previous])
    trial = model.grid_trial(set(), 5)
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 2
    solver.parameters.num_search_workers = 1
    assert solver.solve(trial) == cp_model.OPTIMAL
    item = model.items["cabinet"]
    assert (solver.value(item.x), solver.value(item.y), solver.value(item.rotation)) == (
        100,
        105,
        180,
    )


@pytest.mark.parametrize("stale", ["removed", "out_of_bounds", "duplicate"])
def test_irrelevant_advisory_positions_add_no_objective_or_constraints(
    room: Room, plan: Plan, context: VerificationContext, stale: str
) -> None:
    pose = ItemPlacement(item="cabinet", x_cm=100, y_cm=100, rotation=0)
    if stale == "removed":
        pose.item = "removed"
    elif stale == "out_of_bounds":
        pose.x_cm = 1000000000000000000000
    previous = [pose, pose.model_copy()] if stale == "duplicate" else [pose]
    model = PlacementModel(room, plan, context, previous_placements=previous)
    assert not model.has_movement_preference
    assert model.model.validate() == ""
    assert _solve(room, plan, context, previous).verification.passed


def test_mutated_invalid_advisory_schema_is_rejected(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    pose = ItemPlacement(item="cabinet", x_cm=100, y_cm=100, rotation=0)
    pose.rotation = 45
    result = solve_layout(
        room,
        plan,
        context,
        SolveLimits(time_limit_s=5, max_candidates=30),
        previous_placements=[pose],
    )
    assert result.status == "invalid_input" and result.plan is None
