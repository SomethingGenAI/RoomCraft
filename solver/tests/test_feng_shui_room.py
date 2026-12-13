"""Authored role-aware soft preference cases; never held-out or human evaluation evidence."""

import pytest
from ortools.sat.python import cp_model
from pydantic import ValidationError

from roomcraft_schema import (
    DoorOpening,
    FengShuiConfig,
    FengShuiRelationship,
    FengShuiRoomConfig,
    FengShuiTarget,
    ItemPlacement,
    Plan,
    Point,
    Room,
    SolveLimits,
    VerificationContext,
)
from roomcraft_solver.checker import context_hash, preview_placement, verify_plan
from roomcraft_solver.feng_shui import score_feng_shui
from roomcraft_solver.feng_shui_room import OBJECTIVE_SCALE
from roomcraft_solver.placement import solve_layout
from roomcraft_solver.placement_model import PlacementModel


def _target(context: VerificationContext, role: str, **extra: object) -> FengShuiTarget:
    return FengShuiTarget(
        item_id="cabinet",
        product_id="test_product",
        catalogue_snapshot=context.catalogue_snapshot,
        role=role,
        semantics_confirmed=True,
        **extra,
    )


def _pin(plan: Plan, context: VerificationContext) -> None:
    for item in plan.items:
        if item.source == "catalogue":
            item.pinned = True
    context.pinned_placements = [p.model_copy() for p in plan.placements]
    context.pinned_product_ids = {i.id: i.product_id for i in plan.items if i.source == "catalogue"}


def _agreement(room: Room, plan: Plan, context: VerificationContext) -> object:
    report = verify_plan(room, plan, context)
    assert report.passed, report
    score = score_feng_shui(room, plan, context, report)
    _pin(plan, context)
    model = PlacementModel(room, plan, context)
    assert not model.model.validate()
    solver = cp_model.CpSolver()
    solver.parameters.num_search_workers = 1
    solver.parameters.max_time_in_seconds = 2
    assert solver.solve(model.model) == cp_model.OPTIMAL
    assert solver.objective_value == score.weighted_penalty * OBJECTIVE_SCALE
    return score


@pytest.mark.parametrize(
    "role",
    [
        "bed",
        "desk",
        "chair",
        "sofa",
        "stool",
        "coffee_table",
        "side_table",
        "storage",
        "open_storage_table",
        "mirror",
        "floor_lamp",
    ],
)
def test_all_roles_participate_without_invented_facts(
    room: Room, plan: Plan, context: VerificationContext, role: str
) -> None:
    context.feng_shui = FengShuiRoomConfig(targets=[_target(context, role)])
    score = _agreement(room, plan, context)
    assert next(r for r in score.rules if r.rule_id == "clear_entrance").status == "satisfied"
    assert all(r.status == "not_assessed" for r in score.rules if r.rule_id != "clear_entrance")


@pytest.mark.parametrize(
    "role,extra",
    [
        ("bed", {"support_side": "back"}),
        ("desk", {"use_side": "front"}),
        ("chair", {"facing_side": "front"}),
        ("sofa", {"facing_side": "front", "support_side": "back"}),
        ("stool", {"facing_side": "front"}),
    ],
)
@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
def test_confirmed_role_rotations_objective_matches_score(
    room: Room, plan: Plan, context: VerificationContext, role: str, extra: dict, rotation: int
) -> None:
    plan.placements[0].rotation = rotation
    context.feng_shui = FengShuiRoomConfig(targets=[_target(context, role, **extra)])
    score = _agreement(room, plan, context)
    assert score.not_assessed == 0


@pytest.mark.parametrize("mutation", ["confirm", "product", "snapshot", "missing_side", "removed"])
def test_missing_and_stale_semantics_never_count_as_success(
    room: Room, plan: Plan, context: VerificationContext, mutation: str
) -> None:
    target = _target(context, "bed", support_side="back")
    context.feng_shui = FengShuiRoomConfig(targets=[target])
    if mutation == "confirm":
        target.semantics_confirmed = False
    elif mutation == "product":
        target.product_id = "different"
    elif mutation == "snapshot":
        target.catalogue_snapshot = "different"
    elif mutation == "missing_side":
        target.support_side = None
    else:
        target.item_id = "removed"
    score = _agreement(room, plan, context)
    assert all(r.status == "not_assessed" for r in score.rules if r.rule_id != "clear_entrance")


def test_v1_config_and_context_hash_are_unchanged(context: VerificationContext) -> None:
    context.feng_shui = FengShuiConfig()
    assert context.feng_shui.model_dump() == {"profile": "spatial-bedroom-v1", "beds": []}
    before = context_hash(context)
    restored = VerificationContext.model_validate(context.model_dump())
    assert context_hash(restored) == before
    assert type(restored.feng_shui) is FengShuiConfig


def test_v2_policy_is_bound_to_verification(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    context.feng_shui = FengShuiRoomConfig(targets=[_target(context, "chair", facing_side="front")])
    report = verify_plan(room, plan, context)
    context.feng_shui.policy.entry_depth_cm += 1
    with pytest.raises(ValueError, match="current"):
        score_feng_shui(room, plan, context, report)


@pytest.mark.parametrize(
    "vertices",
    [
        [(0, 0), (500, 0), (0, 500)],
        [(0, 0), (500, 0), (400, 500), (0, 500)],
        [(0, 0), (500, 0), (500, 500), (350, 500), (300, 300), (250, 500), (0, 500)],
    ],
)
def test_diagonal_rooms_are_assessed_and_optimized(
    room: Room, plan: Plan, context: VerificationContext, vertices: list[tuple[int, int]]
) -> None:
    room.outline = [Point(x_cm=x, y_cm=y) for x, y in vertices]
    room.openings = [
        DoorOpening(
            id="entry",
            kind="door",
            wall=0,
            offset_cm=20,
            width_cm=80,
            swing="inward",
            hinge="start",
        )
    ]
    context.feng_shui = FengShuiRoomConfig(targets=[_target(context, "bed", support_side="back")])
    score = _agreement(room, plan, context)
    assert score.not_assessed == 0


def test_actual_v2_solve_and_nonmutating_drag(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    context.feng_shui = FengShuiRoomConfig(targets=[_target(context, "bed", support_side="back")])
    original = plan.model_dump()
    result = solve_layout(room, plan, context, SolveLimits(time_limit_s=5, max_candidates=20))
    assert result.status == "verified", result
    assert result.feng_shui.profile == "spatial-room-v2"
    assert plan.model_dump() == original
    _, rejected = preview_placement(
        room, result.plan, context, ItemPlacement(item="cabinet", x_cm=290, y_cm=290, rotation=0)
    )
    assert not rejected.passed
    with pytest.raises(ValueError, match="successful"):
        score_feng_shui(room, result.plan, context, rejected)


def test_duplicate_and_self_relationships_rejected() -> None:
    with pytest.raises(ValidationError, match="different"):
        FengShuiRelationship(kind="conversation", item_id="a", target_item_id="a")
    with pytest.raises(ValidationError, match="unique"):
        FengShuiRoomConfig(
            relationships=[
                FengShuiRelationship(kind="conversation", item_id="a", target_item_id="b"),
                FengShuiRelationship(kind="conversation", item_id="b", target_item_id="a"),
            ]
        )


def _second(room: Room, plan: Plan, context: VerificationContext) -> None:
    from roomcraft_schema import CatalogueItem

    room.outline = [Point(x_cm=x, y_cm=y) for x, y in [(0, 0), (600, 0), (600, 600), (0, 600)]]
    room.openings = [
        DoorOpening(
            id="entry",
            kind="door",
            wall=0,
            offset_cm=20,
            width_cm=80,
            swing="outward",
            hinge="start",
        )
    ]
    context.budget_cents = plan.budget_cents = 22000
    context.products["test_product"].front_clearance_cm = 0
    plan.items[0].snapshot = context.products["test_product"].model_copy(deep=True)
    plan.items.append(
        CatalogueItem(
            id="second",
            source="catalogue",
            product_id="test_product",
            snapshot=context.products["test_product"],
            role="must_have",
            priority=2,
        )
    )
    context.required_item_ids.append("second")
    context.access_sides["second"] = ["front"]
    plan.placements = [
        ItemPlacement(item="cabinet", x_cm=200, y_cm=200, rotation=0),
        ItemPlacement(item="second", x_cm=200, y_cm=350, rotation=0),
    ]


def _pair(
    context: VerificationContext,
    kind: str,
    source_role: str,
    target_role: str,
    source_facing: str = "front",
    target_facing: str = "front",
) -> None:
    a = _target(context, source_role, facing_side=source_facing)
    b = _target(context, target_role, facing_side=target_facing, use_side="front")
    b.item_id = "second"
    if target_role == "bed":
        b.support_side = "back"
    context.feng_shui = FengShuiRoomConfig(
        targets=[a, b],
        relationships=[
            FengShuiRelationship(
                kind=kind, item_id="cabinet", target_item_id="second", confirmed=True
            )
        ],
    )


def _relation_status(room: Room, plan: Plan, context: VerificationContext) -> str:
    # Tests invalid soft layouts as well as valid hard layouts. No report/plan is released here.
    from roomcraft_solver.feng_shui_room import _room_rules

    _pin(plan, context)
    expected = _room_rules(room, plan, context)[-1]
    model = PlacementModel(room, plan, context)
    assert not model.model.validate()
    rules = _room_rules(room, plan, context, model)
    solver = cp_model.CpSolver()
    solver.parameters.num_search_workers = 1
    solver.parameters.max_time_in_seconds = 2
    assert solver.solve(model.model) == cp_model.OPTIMAL
    if expected.truth is None:
        assert rules[-1].truth is None
        return "not_assessed"
    assert solver.value(rules[-1].truth) == expected.truth
    return "satisfied" if expected.truth else "unsatisfied"


@pytest.mark.parametrize("gap,expected", [(39, False), (40, True), (60, True), (61, False)])
def test_coffee_table_gap_and_independent_other_side_access(
    room: Room, plan: Plan, context: VerificationContext, gap: int, expected: bool
) -> None:
    _second(room, plan, context)
    _pair(context, "coffee_table_seating", "coffee_table", "sofa")
    # Partial projection overlap leaves the sofa's required front approach beside the table.
    plan.placements = [
        ItemPlacement(item="cabinet", x_cm=240, y_cm=250 + gap, rotation=0),
        ItemPlacement(item="second", x_cm=200, y_cm=200, rotation=0),
    ]
    score = _agreement(room, plan, context)
    rule = next(r for r in score.rules if r.rule_id == "coffee_table_near_seating")
    assert (rule.status == "satisfied") == expected
    assert rule.facts.gap_cm == gap


@pytest.mark.parametrize("gap,expected", [(0, True), (40, True), (41, False)])
def test_side_table_boundaries(
    room: Room, plan: Plan, context: VerificationContext, gap: int, expected: bool
) -> None:
    _second(room, plan, context)
    _pair(context, "side_table_support", "side_table", "bed")
    plan.placements[0].x_cm, plan.placements[0].y_cm = 250 + gap, 350
    score = _agreement(room, plan, context)
    assert (
        next(r for r in score.rules if r.rule_id == "side_table_beside").status == "satisfied"
    ) == expected


@pytest.mark.parametrize(
    "gap,facing,expected",
    [(60, "back", True), (80, "back", True), (81, "back", False), (60, "front", False)],
)
def test_desk_chair_pair_uses_confirmed_side_and_facing(
    room: Room, plan: Plan, context: VerificationContext, gap: int, facing: str, expected: bool
) -> None:
    _second(room, plan, context)
    _pair(context, "desk_chair", "chair", "desk", source_facing=facing)
    plan.placements[0].y_cm = 400 + gap
    score = _agreement(room, plan, context)
    assert (
        next(r for r in score.rules if r.rule_id == "chair_at_desk").status == "satisfied"
    ) == expected


@pytest.mark.parametrize(
    "gap,facing,expected", [(250, "back", True), (251, "back", False), (100, "front", False)]
)
def test_conversation_distance_and_facing(
    room: Room, plan: Plan, context: VerificationContext, gap: int, facing: str, expected: bool
) -> None:
    _second(room, plan, context)
    _pair(context, "conversation", "stool", "sofa", source_facing=facing)
    plan.placements[1].y_cm = 100
    plan.placements[0].y_cm = 150 + gap
    score = _agreement(room, plan, context)
    assert (
        next(r for r in score.rules if r.rule_id == "seating_faces_together").status == "satisfied"
    ) == expected


@pytest.mark.parametrize("mutation", ["unconfirmed", "source", "target", "role", "side", "stale"])
def test_pairings_missing_semantics_are_unassessed(
    room: Room, plan: Plan, context: VerificationContext, mutation: str
) -> None:
    _second(room, plan, context)
    _pair(context, "desk_chair", "chair", "desk", source_facing="back")
    plan.placements[0].y_cm = 460
    if mutation == "unconfirmed":
        context.feng_shui.relationships[0].confirmed = False
    elif mutation == "source":
        context.feng_shui.targets.pop(0)
    elif mutation == "target":
        context.feng_shui.targets.pop()
    elif mutation == "role":
        context.feng_shui.targets[0].role = "mirror"
    elif mutation == "side":
        context.feng_shui.targets[1].use_side = None
    else:
        context.feng_shui.targets[1].catalogue_snapshot = "old"
    assert _relation_status(room, plan, context) == "not_assessed"


def _rotate(room: Room, plan: Plan, turn: int) -> None:
    size = room.bounding_box()[0]
    for _ in range(turn):
        room.outline = [Point(x_cm=size - p.y_cm, y_cm=p.x_cm) for p in room.outline]
        for p in plan.placements:
            p.x_cm, p.y_cm = size - p.y_cm - 50, p.x_cm
            p.rotation = (p.rotation + 90) % 360


@pytest.mark.parametrize("turn", [0, 1, 2, 3])
@pytest.mark.parametrize(
    "kind,source,target,facing",
    [
        ("desk_chair", "chair", "desk", "back"),
        ("conversation", "chair", "sofa", "back"),
        ("coffee_table_seating", "coffee_table", "sofa", "front"),
        ("side_table_support", "side_table", "bed", "front"),
    ],
)
def test_pairings_rotate_with_local_semantics(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    turn: int,
    kind: str,
    source: str,
    target: str,
    facing: str,
) -> None:
    _second(room, plan, context)
    _pair(context, kind, source, target, source_facing=facing)
    plan.placements[1].y_cm = 200
    plan.placements[0].x_cm, plan.placements[0].y_cm = (
        (300, 200) if kind == "side_table_support" else (240, 300)
    )
    if kind == "side_table_support":
        plan.placements[0].x_cm = 290
    _rotate(room, plan, turn)
    score = _agreement(room, plan, context)
    assert score.rules[-1].status == "satisfied", score.rules[-1]


@pytest.mark.parametrize("gap,expected", [(0, True), (5, True), (6, False)])
@pytest.mark.parametrize("turn", [0, 1, 2, 3])
def test_headboard_support_inclusive_gap(
    room: Room, plan: Plan, context: VerificationContext, gap: int, expected: bool, turn: int
) -> None:
    plan.placements[0].y_cm = gap
    context.feng_shui = FengShuiRoomConfig(targets=[_target(context, "bed", support_side="back")])
    _rotate(room, plan, turn)
    score = _agreement(room, plan, context)
    assert (
        next(r for r in score.rules if r.rule_id == "headboard_support").status == "satisfied"
    ) == expected


@pytest.mark.parametrize("offset,expected", [(150, True), (149, False)])
def test_headboard_window_projection_touching_endpoint(
    room: Room, plan: Plan, context: VerificationContext, offset: int, expected: bool
) -> None:
    from roomcraft_schema import WindowOpening

    room.openings.append(
        WindowOpening(
            id="window", kind="window", wall=0, offset_cm=offset, width_cm=80, sill_height_cm=100
        )
    )
    plan.placements[0].y_cm = 5
    context.feng_shui = FengShuiRoomConfig(targets=[_target(context, "bed", support_side="back")])
    score = _agreement(room, plan, context)
    assert (
        next(r for r in score.rules if r.rule_id == "headboard_away_from_window").status
        == "satisfied"
    ) == expected


@pytest.mark.parametrize("y,expected", [(5, True), (6, False)])
def test_full_edge_support_against_slight_diagonal_wall(
    room: Room, plan: Plan, context: VerificationContext, y: int, expected: bool
) -> None:
    room.outline = [Point(x_cm=x, y_cm=y) for x, y in [(0, 0), (300, 1), (300, 300), (0, 300)]]
    plan.placements[0].y_cm = y
    context.feng_shui = FengShuiRoomConfig(targets=[_target(context, "bed", support_side="back")])
    score = _agreement(room, plan, context)
    assert score.not_assessed == 0
    assert (
        next(r for r in score.rules if r.rule_id == "headboard_support").status == "satisfied"
    ) == expected


@pytest.mark.parametrize("x,expected", [(100, True), (99, False)])
def test_soft_entry_buffer_boundary_does_not_change_hard_door_reservation(
    room: Room, plan: Plan, context: VerificationContext, x: int, expected: bool
) -> None:
    snapshot = context.products["test_product"].model_copy(update={"front_clearance_cm": 0})
    context.products["test_product"] = plan.items[0].snapshot = snapshot
    plan.placements[0] = ItemPlacement(item="cabinet", x_cm=x, y_cm=210, rotation=90)
    context.feng_shui = FengShuiRoomConfig()
    score = _agreement(room, plan, context)
    assert (score.rules[0].status == "satisfied") == expected


@pytest.mark.parametrize("diagonal", [False, True])
def test_actual_on_off_solve_preserves_hard_gate(
    room: Room, plan: Plan, context: VerificationContext, diagonal: bool
) -> None:
    if diagonal:
        room.outline = [Point(x_cm=x, y_cm=y) for x, y in [(0, 0), (400, 0), (0, 400)]]
        room.openings = [
            DoorOpening(
                id="entry",
                kind="door",
                wall=1,
                offset_cm=100,
                width_cm=100,
                hinge="start",
                swing="outward",
            )
        ]
    off = solve_layout(room, plan, context, SolveLimits(time_limit_s=5, max_candidates=20))
    assert off.status == "verified", off
    context.feng_shui = FengShuiRoomConfig(targets=[_target(context, "desk", use_side="front")])
    on = solve_layout(room, plan, context, SolveLimits(time_limit_s=5, max_candidates=20))
    assert on.status == "verified", on
    assert verify_plan(room, on.plan, context).passed
    assert on.feng_shui.not_assessed == 0


def test_v2_grid_fallback_reports_final_objective(
    room: Room, plan: Plan, context: VerificationContext, monkeypatch: pytest.MonkeyPatch
) -> None:
    from roomcraft_schema import CheckReport, Violation

    context.feng_shui = FengShuiRoomConfig(targets=[_target(context, "bed", support_side="back")])
    rejected = False

    def reject_first(room: Room, candidate: Plan, context: VerificationContext) -> CheckReport:
        nonlocal rejected
        report = verify_plan(room, candidate, context)
        if candidate.placements and not rejected:
            rejected = True
            report.passed = False
            report.violations.append(Violation(code="NO_WALKWAY", items=["cabinet"]))
        return report

    monkeypatch.setattr("roomcraft_solver.placement.verify_plan", reject_first)
    result = solve_layout(room, plan, context, SolveLimits(time_limit_s=5, max_candidates=20))
    assert result.status == "verified", result
    assert result.feng_shui.objective_mode == "grid_feasibility_without_soft_objective"
    assert any("cleared every soft objective" in x for x in result.feng_shui.limitations)
    report = verify_plan(room, result.plan, context)
    assert result.feng_shui.rules == score_feng_shui(room, result.plan, context, report).rules


@pytest.mark.parametrize("x,y,clear", [(150, 10, True), (150, 11, False), (85, 20, True)])
def test_diagonal_entry_buffer_uses_actual_strip(
    room: Room, plan: Plan, context: VerificationContext, x: int, y: int, clear: bool
) -> None:
    room.outline = [Point(x_cm=x, y_cm=y) for x, y in [(0, 0), (300, 0), (0, 400)]]
    room.openings = [
        DoorOpening(
            id="entry",
            kind="door",
            wall=1,
            offset_cm=100,
            width_cm=100,
            hinge="start",
            swing="outward",
        )
    ]
    snapshot = context.products["test_product"].model_copy(
        update={"w_cm": 10, "d_cm": 10, "front_clearance_cm": 0}
    )
    context.products["test_product"] = plan.items[0].snapshot = snapshot
    plan.placements[0] = ItemPlacement(item="cabinet", x_cm=x, y_cm=y, rotation=0)
    context.feng_shui = FengShuiRoomConfig()
    score = _agreement(room, plan, context)
    assert (score.rules[0].status == "satisfied") == clear


@pytest.mark.parametrize("stale", [False, True])
def test_owned_role_confirmation_binds_room_revision(
    room: Room, plan: Plan, context: VerificationContext, stale: bool
) -> None:
    from roomcraft_schema import OwnedItem, OwnedRef, Placement

    room.owned_items = [
        OwnedItem(
            id="owned_seat",
            label="Authored seat",
            w_cm=50,
            d_cm=50,
            height_cm=75,
            mode="fixed",
            placement=Placement(x_cm=100, y_cm=100, rotation=0),
        )
    ]
    plan.items = [OwnedRef(id="cabinet", source="owned", owned_item_id="owned_seat")]
    context.feng_shui = FengShuiRoomConfig(
        targets=[
            FengShuiTarget(
                item_id="cabinet",
                owned_item_id="owned_seat",
                room_revision=room.revision + int(stale),
                role="chair",
                facing_side="front",
                semantics_confirmed=True,
            )
        ]
    )
    score = _agreement(room, plan, context)
    rule = next(r for r in score.rules if r.rule_id == "entrance_in_front")
    assert rule.status == ("not_assessed" if stale else "satisfied")


def test_unconfirmed_pair_never_invented_from_proximity(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    _second(room, plan, context)
    _pair(context, "desk_chair", "chair", "desk", source_facing="back")
    context.feng_shui.relationships = []
    score = _agreement(room, plan, context)
    assert not any(r.rule_id == "chair_at_desk" for r in score.rules)


def test_pin_edit_invalidates_spatial_report(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    context.feng_shui = FengShuiRoomConfig(targets=[_target(context, "bed", support_side="back")])
    report = verify_plan(room, plan, context)
    _pin(plan, context)
    with pytest.raises(ValueError, match="current"):
        score_feng_shui(room, plan, context, report)
    assert score_feng_shui(room, plan, context, verify_plan(room, plan, context)) is not None


def test_side_by_side_seats_are_not_claimed_to_face_each_other(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    _second(room, plan, context)
    _pair(context, "conversation", "chair", "sofa")
    plan.placements[0].x_cm, plan.placements[0].y_cm = 100, 350
    score = _agreement(room, plan, context)
    assert score.rules[-1].status == "unsatisfied"


def _window_fixture(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    *,
    offset: int,
    width: int,
    diagonal: bool = True,
    y: int = 17,
    wall_rise: int = 30,
) -> None:
    """Synthetic reviewer repro and boundary variants, never sourced or held-out data."""
    from roomcraft_schema import WindowOpening

    room.outline = [
        Point(x_cm=x, y_cm=z)
        for x, z in [(0, 0), (300, wall_rise if diagonal else 0), (300, 300), (0, 300)]
    ]
    room.openings = [
        DoorOpening(
            id="entry",
            kind="door",
            wall=2,
            offset_cm=20,
            width_cm=80,
            hinge="start",
            swing="outward",
        ),
        WindowOpening(
            id="window", kind="window", wall=0, offset_cm=offset, width_cm=width, sill_height_cm=150
        ),
    ]
    context.products["test_product"].front_clearance_cm = 0
    plan.items[0].snapshot = context.products["test_product"].model_copy(deep=True)
    plan.placements = [ItemPlacement(item="cabinet", x_cm=100, y_cm=y, rotation=0)]
    context.feng_shui = FengShuiRoomConfig(targets=[_target(context, "bed", support_side="back")])


@pytest.mark.parametrize(
    "offset,width,expected", [(125, 40, "unsatisfied"), (100, 10, "satisfied")]
)
@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
def test_diagonal_window_checks_only_the_overlapping_headboard_part(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    offset: int,
    width: int,
    expected: str,
    rotation: int,
) -> None:
    _window_fixture(room, plan, context, offset=offset, width=width)

    def rotate(x: int, y: int) -> tuple[int, int]:
        return [(x, y), (300 - y, x), (300 - x, 300 - y), (y, 300 - x)][rotation // 90]

    room.outline = [
        Point(x_cm=x, y_cm=y) for point in room.outline for x, y in [rotate(point.x_cm, point.y_cm)]
    ]
    pose = plan.placements[0]
    corners = [
        rotate(x, y) for x in (pose.x_cm, pose.x_cm + 50) for y in (pose.y_cm, pose.y_cm + 50)
    ]
    pose.x_cm, pose.y_cm, pose.rotation = (
        min(x for x, _ in corners),
        min(y for _, y in corners),
        rotation,
    )
    score = _agreement(room, plan, context)
    rules = {rule.rule_id: rule for rule in score.rules}
    assert rules["headboard_support"].status == "unsatisfied"
    assert rules["headboard_away_from_window"].status == expected
    assert rules["headboard_away_from_window"].facts.opening_ids == (
        ["window"] if expected == "unsatisfied" else []
    )


@pytest.mark.parametrize(
    "offset,width,y,expected",
    [(125, 40, 5, "unsatisfied"), (125, 40, 6, "satisfied"), (150, 40, 5, "satisfied")],
)
def test_window_proximity_is_inclusive_but_projection_needs_positive_length(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    offset: int,
    width: int,
    y: int,
    expected: str,
) -> None:
    _window_fixture(room, plan, context, offset=offset, width=width, diagonal=False, y=y)
    score = _agreement(room, plan, context)
    rule = next(rule for rule in score.rules if rule.rule_id == "headboard_away_from_window")
    assert rule.status == expected


@pytest.mark.parametrize("width,expected", [(10, "satisfied"), (11, "unsatisfied")])
def test_diagonal_window_near_band_touch_requires_a_positive_shared_interval(
    room: Room, plan: Plan, context: VerificationContext, width: int, expected: str
) -> None:
    # The 300/225 wall has length375. At y118, x149 is exactly5cm from it
    # and has wall projection190cm. A window ending there only touches the near band.
    _window_fixture(room, plan, context, offset=180, width=width, y=118, wall_rise=225)
    score = _agreement(room, plan, context)
    assert (
        next(rule for rule in score.rules if rule.rule_id == "headboard_support").status
        == "unsatisfied"
    )
    assert (
        next(rule for rule in score.rules if rule.rule_id == "headboard_away_from_window").status
        == expected
    )
