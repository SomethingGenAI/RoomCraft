"""Synthetic wall-restraint boundaries; CP-SAT and raw independent checks must agree."""

import pytest
from ortools.sat.python import cp_model

from roomcraft_schema import (
    DoorOpening,
    ItemPlacement,
    KeepFreeZone,
    Obstacle,
    OwnedItem,
    OwnedRef,
    Placement,
    Plan,
    Point,
    Room,
    SlopedZone,
    SolveLimits,
    VerificationContext,
    WallAnchoring,
    WallAnchorPermission,
    WindowOpening,
    compute_input_hash,
)
from roomcraft_solver.checker import preview_placement, report_is_current, verify_plan
from roomcraft_solver.placement import solve_layout
from roomcraft_solver.placement_model import PlacementModel


def setup_anchor(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    *,
    angle: int = 0,
    side: str = "back",
    gap: int = 5,
    extra_headroom: int | None = 20,
) -> None:
    product = context.products["test_product"]
    product.w_cm, product.d_cm, product.height_cm = 60, 40, 100
    product.front_clearance_cm = 0
    product.wall_anchoring = WallAnchoring(
        side=side,
        min_gap_cm=5,
        max_gap_cm=10,
        clearance_above_cm=extra_headroom,
    )
    plan.items[0].snapshot = product.model_copy(deep=True)
    context.access_sides["cabinet"] = [
        {"back": "front", "front": "back", "left": "right", "right": "left"}[side]
    ]
    direction = (angle + {"front": 0, "left": 90, "back": 180, "right": 270}[side]) % 360
    w, d = (40, 60) if angle in (90, 270) else (60, 40)
    # Expected poses written in wall order, independent of either geometry implementation.
    x, y = {
        180: (100, gap),
        270: (300 - w - gap, 100),
        0: (200 - w, 300 - d - gap),
        90: (gap, 200 - d),
    }[direction]
    room.wall_anchor_permissions = []
    pin = ItemPlacement(item="cabinet", x_cm=x, y_cm=y, rotation=angle)
    plan.placements = [pin]
    plan.items[0].pinned = True
    context.pinned_placements = [pin.model_copy()]
    context.pinned_product_ids = {"cabinet": "test_product"}


def assert_agreement(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    *,
    valid: bool,
    code: str | None = None,
) -> None:
    report = verify_plan(room, plan, context)
    assert not report.input_issues, report
    geometric = [v for v in report.violations if v.code != "NO_WALKWAY"]
    assert (not geometric) == valid, report
    if code is not None:
        assert code in {v.code for v in geometric}
    model = PlacementModel(room, plan, context)
    assert not model.model.validate()
    engine = cp_model.CpSolver()
    engine.parameters.max_time_in_seconds = 2
    engine.parameters.num_search_workers = 1
    status = engine.solve(model.model)
    assert status in ((cp_model.OPTIMAL, cp_model.FEASIBLE) if valid else (cp_model.INFEASIBLE,))


@pytest.mark.parametrize("angle", [0, 90, 180, 270])
@pytest.mark.parametrize("side", ["front", "left", "back", "right"])
def test_all_facing_and_attachment_sides(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    angle: int,
    side: str,
) -> None:
    setup_anchor(room, plan, context, angle=angle, side=side)
    assert_agreement(room, plan, context, valid=True)


@pytest.mark.parametrize("gap,valid", [(4, False), (5, True), (10, True), (11, False)])
@pytest.mark.parametrize("extra_headroom", [20, None])
def test_wall_gap_boundaries(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    gap: int,
    valid: bool,
    extra_headroom: int | None,
) -> None:
    setup_anchor(room, plan, context, gap=gap, extra_headroom=extra_headroom)
    assert_agreement(
        room, plan, context, valid=valid, code=None if valid else "ANCHOR_WALL_UNAVAILABLE"
    )


def test_wrong_attachment_side_still_fails_without_confirmation(
    room: Room,
    plan: Plan,
    context: VerificationContext,
) -> None:
    setup_anchor(room, plan, context)
    plan.placements[0].rotation = 180
    context.pinned_placements[0].rotation = 180
    assert_agreement(room, plan, context, valid=False, code="ANCHOR_WALL_UNAVAILABLE")


@pytest.mark.parametrize("changed", ["span", "wall", "product"])
def test_legacy_confirmation_does_not_restrict_the_planning_assumption(
    room: Room, plan: Plan, context: VerificationContext, changed: str
) -> None:
    setup_anchor(room, plan, context)
    room.wall_anchor_permissions = [
        WallAnchorPermission(
            id="legacy_zone",
            wall=2 if changed == "wall" else 0,
            offset_cm=100,
            width_cm=59 if changed == "span" else 60,
            product_id="another_product" if changed == "product" else "test_product",
            permission_confirmed=True,
            suitability_confirmed=True,
        )
    ]
    assert_agreement(room, plan, context, valid=True)


@pytest.mark.parametrize("opening", ["window", "inward", "outward"])
@pytest.mark.parametrize("overlap", [False, True])
def test_opening_projection_cannot_support_an_anchor(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    opening: str,
    overlap: bool,
) -> None:
    setup_anchor(room, plan, context)
    fields = dict(id="opening", wall=0, offset_cm=160 - int(overlap), width_cm=50)
    if opening == "window":
        # Furniture below the sill still needs a solid anchoring span.
        room.openings.append(WindowOpening(kind="window", sill_height_cm=150, **fields))
    else:
        room.openings.append(DoorOpening(kind="door", hinge="start", swing=opening, **fields))
    assert_agreement(
        room, plan, context, valid=not overlap, code="ANCHOR_WALL_UNAVAILABLE" if overlap else None
    )


@pytest.mark.parametrize("sloped", [False, True])
@pytest.mark.parametrize(
    "extra_headroom,height,valid",
    [(20, 120, True), (20, 119, False), (None, 100, True), (None, 99, False)],
)
def test_installed_headroom_at_wall_is_hard(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    sloped: bool,
    extra_headroom: int | None,
    height: int,
    valid: bool,
) -> None:
    setup_anchor(room, plan, context, extra_headroom=extra_headroom)
    if sloped:
        room.sloped_zones = [
            SlopedZone(
                id="roof",
                wall=0,
                low_height_cm=height,
                full_height_at_cm=100,
            )
        ]
    else:
        room.ceiling_height_cm = height
    assert_agreement(
        room, plan, context, valid=valid, code=None if valid else "INSTALLATION_CLEARANCE_BLOCKED"
    )
    before = [source.model_dump() for source in (room, plan, context)]
    result = solve_layout(room, plan, context, SolveLimits(time_limit_s=3, max_candidates=20))
    assert result.status == ("verified" if valid else "infeasible"), result
    assert [source.model_dump() for source in (room, plan, context)] == before


def test_roof_checked_across_full_width_not_just_centre(
    room: Room,
    plan: Plan,
    context: VerificationContext,
) -> None:
    setup_anchor(room, plan, context)
    room.sloped_zones = [
        SlopedZone(id="side_roof", wall=3, low_height_cm=50, full_height_at_cm=300)
    ]
    # At left edge x=100: ceiling 116 2/3; centre x=130: 136 2/3. Required: 120.
    assert_agreement(room, plan, context, valid=False, code="INSTALLATION_CLEARANCE_BLOCKED")


@pytest.mark.parametrize("height,valid", [(100, True), (101, False)])
@pytest.mark.parametrize("extra_headroom", [20, None])
def test_operation_height_excludes_extra_installed_headroom(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    height: int,
    valid: bool,
    extra_headroom: int | None,
) -> None:
    setup_anchor(room, plan, context, extra_headroom=extra_headroom)
    product = context.products["test_product"]
    product.height_cm = height
    product.front_clearance_cm = 80
    plan.items[0].snapshot = product.model_copy(deep=True)
    room.ceiling_height_cm = 130
    room.sloped_zones = [
        SlopedZone(id="opposite_roof", wall=2, low_height_cm=30, full_height_at_cm=250)
    ]
    # Body/anchor envelope y=0..45 has 130 cm headroom, enough for either extra limit.
    # Operating rectangle y=45..125 reaches 100 cm roof height: it needs assembled
    # height only, so the exact 100 cm boundary passes and a 101 cm item fails.
    assert_agreement(room, plan, context, valid=valid, code=None if valid else "CLEARANCE_BLOCKED")
    result = solve_layout(room, plan, context, SolveLimits(time_limit_s=5, max_candidates=20))
    assert result.status == ("verified" if valid else "infeasible"), result


@pytest.mark.parametrize("blocker", ["obstacle", "keep_free", "owned"])
@pytest.mark.parametrize("extra_headroom", [20, None])
def test_wall_gap_is_reserved(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    blocker: str,
    extra_headroom: int | None,
) -> None:
    setup_anchor(room, plan, context, gap=10, extra_headroom=extra_headroom)
    if blocker == "obstacle":
        room.obstacles = [
            Obstacle(id="blocker", kind="other", x_cm=100, y_cm=0, w_cm=20, d_cm=5, height_cm=10)
        ]
        code = "OBSTACLE_OVERLAP"
    elif blocker == "keep_free":
        room.keep_free_zones = [KeepFreeZone(id="zone", x_cm=100, y_cm=0, w_cm=20, d_cm=5)]
        code = "KEEP_FREE_BLOCKED"
    else:
        room.owned_items = [
            OwnedItem(
                id="own",
                label="Synthetic obstacle",
                w_cm=20,
                d_cm=5,
                height_cm=10,
                mode="fixed",
                placement=Placement(x_cm=100, y_cm=0, rotation=0),
            )
        ]
        plan.items.append(OwnedRef(id="other", source="owned", owned_item_id="own"))
        plan.placements.append(ItemPlacement(item="other", x_cm=100, y_cm=0, rotation=0))
        context.access_sides["other"] = ["left"]
        code = "ITEM_OVERLAP"
    assert_agreement(room, plan, context, valid=False, code=code)


@pytest.mark.parametrize("extra_headroom", [20, None])
def test_owned_furniture_uses_ordinary_walls_without_confirmation(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    extra_headroom: int | None,
) -> None:
    setup_anchor(room, plan, context, extra_headroom=extra_headroom)
    data = plan.items[0].snapshot
    room.owned_items = [
        OwnedItem(
            id="own",
            label="Synthetic anchored shelf",
            w_cm=data.w_cm,
            d_cm=data.d_cm,
            height_cm=data.height_cm,
            wall_anchoring=data.wall_anchoring,
            mode="fixed",
            placement=Placement(**plan.placements[0].model_dump(exclude={"item"})),
        )
    ]
    plan.items = [OwnedRef(id="cabinet", source="owned", owned_item_id="own")]
    context.pinned_placements, context.pinned_product_ids = [], {}
    assert_agreement(room, plan, context, valid=True)
    assert (
        solve_layout(room, plan, context, SolveLimits(time_limit_s=3, max_candidates=20)).status
        == "verified"
    )


@pytest.mark.parametrize("extra_headroom", [20, None])
def test_missing_confirmation_does_not_block_a_verified_plan(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    extra_headroom: int | None,
) -> None:
    setup_anchor(room, plan, context, extra_headroom=extra_headroom)
    before = room.model_dump()
    result = solve_layout(room, plan, context, SolveLimits(time_limit_s=3, max_candidates=20))
    assert result.status == "verified", result
    assert result.report.passed
    assert room.model_dump() == before
    assert room.wall_anchor_permissions == []


def test_movable_solver_and_drag_recheck_preserve_attachment(
    room: Room,
    plan: Plan,
    context: VerificationContext,
) -> None:
    setup_anchor(room, plan, context)
    plan.items[0].pinned = False
    context.pinned_placements, context.pinned_product_ids = [], {}
    result = solve_layout(room, plan, context, SolveLimits(time_limit_s=3, max_candidates=20))
    assert result.status == "verified", result
    original = result.plan.model_dump()
    candidate, report = preview_placement(
        room, result.plan, context, ItemPlacement(item="cabinet", x_cm=100, y_cm=11, rotation=0)
    )
    assert not report.passed
    assert "ANCHOR_WALL_UNAVAILABLE" in {v.code for v in report.violations}
    assert result.plan.model_dump() == original
    assert not report_is_current(result.report, room, candidate, context)
    initial_hash = compute_input_hash(result.plan, room)
    room.openings.append(
        WindowOpening(
            id="new_window", kind="window", wall=0, offset_cm=0, width_cm=100, sill_height_cm=150
        )
    )
    assert compute_input_hash(result.plan, room) != initial_hash
    assert not report_is_current(result.report, room, result.plan, context)


def test_concave_internal_wall_is_a_real_anchor(
    room: Room,
    plan: Plan,
    context: VerificationContext,
) -> None:
    setup_anchor(room, plan, context)
    room.outline = [
        Point(x_cm=x, y_cm=y)
        for x, y in [(0, 0), (300, 0), (300, 100), (200, 100), (200, 300), (0, 300)]
    ]
    room.openings[0].wall = 5
    for pose in (plan.placements[0], context.pinned_placements[0]):
        pose.x_cm, pose.y_cm, pose.rotation = 155, 120, 90
    assert_agreement(room, plan, context, valid=True)


def test_altered_anchor_facts_are_rejected_as_changed_product(
    room: Room,
    plan: Plan,
    context: VerificationContext,
) -> None:
    setup_anchor(room, plan, context)
    plan.items[0].snapshot.wall_anchoring = None
    assert "PRODUCT_CHANGED" in {i.code for i in verify_plan(room, plan, context).input_issues}


@pytest.mark.parametrize("extra_headroom", [20, None])
def test_walkway_cannot_use_the_reserved_wall_gap(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    extra_headroom: int | None,
) -> None:
    setup_anchor(room, plan, context, gap=80, extra_headroom=extra_headroom)
    product = context.products["test_product"]
    anchor = product.wall_anchoring
    anchor.min_gap_cm = anchor.max_gap_cm = 80
    context.access_sides["cabinet"] = ["back"]
    product.wall_anchoring = plan.items[0].snapshot.wall_anchoring = None
    assert verify_plan(room, plan, context).passed
    product.wall_anchoring = plan.items[0].snapshot.wall_anchoring = anchor
    report = verify_plan(room, plan, context)
    assert [v.code for v in report.violations] == ["NO_WALKWAY"]
    result = solve_layout(room, plan, context, SolveLimits(time_limit_s=3, max_candidates=20))
    assert result.status == "infeasible" and result.plan is None


@pytest.mark.parametrize("extra_headroom", [20, None])
def test_own_operating_clearance_cannot_enter_reserved_anchor_gap(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    extra_headroom: int | None,
) -> None:
    setup_anchor(room, plan, context, angle=180, side="front", extra_headroom=extra_headroom)
    context.products["test_product"].front_clearance_cm = 1
    plan.items[0].snapshot.front_clearance_cm = 1
    assert_agreement(room, plan, context, valid=False, code="CLEARANCE_BLOCKED")


def test_legacy_fields_keep_input_hashes_but_use_the_new_checker(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    setup_anchor(room, plan, context)
    room.wall_anchor_permissions = [
        WallAnchorPermission(
            id="anchor_zone",
            wall=0,
            offset_cm=100,
            width_cm=60,
            product_id="test_product",
            permission_confirmed=True,
            suitability_confirmed=True,
        )
    ]
    report = verify_plan(room, plan, context)
    assert report.complete and report.passed
    assert not report.input_issues and not report.violations
    assert report.total_cents == 11000
    assert report.checker_version == "independent-0.8.1"
    assert report.input_hash == (
        "sha256:1d5f3d649a5e37cba06c3bf1b9a727005963607c76c76376fede08d637c92e43"
    )
    assert report.context_hash == (
        "sha256:57cf681facc2c7d012f76255e56c6f0e6c1ac9723de46e1e6dd8c967c7ec81e1"
    )


@pytest.mark.parametrize("changed_headroom", [None, 0, 19])
def test_changed_installed_headroom_cannot_reuse_verification(
    room: Room, plan: Plan, context: VerificationContext, changed_headroom: int | None
) -> None:
    setup_anchor(room, plan, context)
    previous = verify_plan(room, plan, context)
    assert previous.passed
    plan.items[0].snapshot.wall_anchoring.clearance_above_cm = changed_headroom
    assert "PRODUCT_CHANGED" in {i.code for i in verify_plan(room, plan, context).input_issues}
    assert not report_is_current(previous, room, plan, context)
    context.products["test_product"].wall_anchoring.clearance_above_cm = changed_headroom
    current = verify_plan(room, plan, context)
    assert current.passed
    assert current.input_hash != previous.input_hash
    assert current.context_hash != previous.context_hash
    assert not report_is_current(previous, room, plan, context)
    if changed_headroom is None:
        context.products["test_product"].wall_anchoring.clearance_above_cm = 0
        plan.items[0].snapshot.wall_anchoring.clearance_above_cm = 0
        sourced_zero = verify_plan(room, plan, context)
        assert sourced_zero.input_hash != current.input_hash
        assert sourced_zero.context_hash != current.context_hash


def test_new_checker_version_invalidates_older_success_report(
    room: Room,
    plan: Plan,
    context: VerificationContext,
) -> None:
    report = verify_plan(room, plan, context)
    assert report.passed
    report.checker_version = "independent-0.7.0"
    assert not report_is_current(report, room, plan, context)


def test_valid_installation_has_current_verification(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    setup_anchor(room, plan, context)
    report = verify_plan(room, plan, context)
    assert report.complete and report.passed
    assert not report.input_issues and not report.violations
    assert report.total_cents == 11000
    assert report_is_current(report, room, plan, context)
    # Ordinary-wall policy: the shared setup has no wall-anchor permission entry.
    assert report.input_hash == (
        "sha256:b5b5ece837758cd38f0987918e1255ba4cda0bd147e8cbccf0a781143ee9345c"
    )
