"""Synthetic catalogue pairs. Product IDs deliberately differ from plan IDs."""

import pytest
from ortools.sat.python import cp_model

from roomcraft_schema import (
    CheckReport,
    ItemPlacement,
    Obstacle,
    OwnedItem,
    OwnedRef,
    Placement,
    Plan,
    Preference,
    Room,
    SolveLimits,
    VerificationContext,
    Violation,
)
from roomcraft_schema.common import footprint
from roomcraft_solver.checker import verify_plan
from roomcraft_solver.placement import solve_layout
from roomcraft_solver.placement_model import CHAIR_PULLBACK_CM, STORAGE_FRONT_CM, PlacementModel

CATEGORIES = {"test_product": "desk", "second": "chair"}
LIMITS = SolveLimits(time_limit_s=5, max_candidates=30)


@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
@pytest.mark.parametrize("explicit", [True, False])
@pytest.mark.parametrize("category", ["side_table", "floor_lamp"])
def test_accessory_reaches_the_head_of_an_owned_bed(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    rotation: int,
    explicit: bool,
    category: str,
) -> None:
    context.policy.require_walkway = False
    room.openings[0].swing = "outward"
    x, y = {0: (100, 0), 90: (100, 100), 180: (100, 100), 270: (0, 100)}[rotation]
    room.owned_items.append(
        OwnedItem(
            id="mine",
            label="My old bed",
            w_cm=100,
            d_cm=200,
            height_cm=50,
            mode="fixed",
            placement=Placement(x_cm=x, y_cm=y, rotation=rotation),
        )
    )
    plan.items.append(OwnedRef(id="existing", source="owned", owned_item_id="mine"))
    context.access_sides["existing"] = ["left", "right"]
    if explicit:
        plan.preferences = [Preference(type="near", item="cabinet", target="existing", weight=2)]
    result = solve_layout(
        room,
        plan,
        context,
        LIMITS,
        product_categories={"test_product": category},
        owned_categories={"mine": "bed"},
    )
    assert result.plan and verify_plan(room, result.plan, context).passed
    positions = {p.item: p for p in result.plan.placements}
    assert positions["existing"] == ItemPlacement(
        item="existing", x_cm=x, y_cm=y, rotation=rotation
    )
    accessory = positions["cabinet"]
    assert accessory.rotation == rotation
    head_gap = {
        0: accessory.y_cm,
        90: 250 - accessory.x_cm,
        180: 250 - accessory.y_cm,
        270: accessory.x_cm,
    }
    assert 0 <= head_gap[rotation] <= 20
    across = accessory.x_cm if rotation % 180 == 0 else accessory.y_cm
    assert 0 <= max(100 - across - 50, across - 200) <= 30


@pytest.fixture
def workstation(plan: Plan, context: VerificationContext) -> Plan:
    desk = plan.items[0]
    desk.snapshot.w_cm = 100
    desk.snapshot.price_cents = 4000
    seat = desk.model_copy(deep=True, update={"id": "seat", "product_id": "second", "priority": 2})
    seat.snapshot.w_cm = 41
    seat.snapshot.d_cm = 49
    plan.items.append(seat)
    plan.placements = []
    plan.preferences = [Preference(type="near", item="seat", target="cabinet", weight=2)]
    context.products = {item.product_id: item.snapshot for item in plan.items}
    context.required_item_ids.append("seat")
    context.access_sides["seat"] = ["front"]
    return plan


@pytest.mark.parametrize("angle,x,y", [(0, 100, 0), (90, 250, 100), (180, 100, 250), (270, 0, 80)])
def test_chair_faces_pinned_desk_across_access_gap(
    room: Room, workstation: Plan, context: VerificationContext, angle: int, x: int, y: int
) -> None:
    desk = ItemPlacement(item="cabinet", x_cm=x, y_cm=y, rotation=angle)
    context.pinned_placements = [desk]
    context.pinned_product_ids = {"cabinet": "test_product"}
    workstation.items[0].pinned = True
    result = solve_layout(room, workstation, context, LIMITS, product_categories=CATEGORIES)
    assert result.plan and verify_plan(room, result.plan, context).passed
    poses = {p.item: p for p in result.plan.placements}
    assert poses["cabinet"] == desk
    chair = poses["seat"]
    assert chair.rotation == (angle + 180) % 360
    w, d = footprint(41, 49, chair.rotation)
    dx, dy = chair.x_cm - x, chair.y_cm - y
    sideways = 2 * dy + d if angle % 180 else 2 * dx + w
    assert abs(sideways - 100) <= 1  # Closest integer pose for odd/even widths.
    gap = {0: dy - 50, 90: -dx - w, 180: -dy - d, 270: dx - 50}[angle]
    assert 60 <= gap <= 80


def test_unavailable_facing_still_allows_verified_plan(
    room: Room, workstation: Plan, context: VerificationContext
) -> None:
    context.policy.allowed_rotations = [0]
    result = solve_layout(room, workstation, context, LIMITS, product_categories=CATEGORIES)
    assert result.plan and verify_plan(room, result.plan, context).passed
    assert all(p.rotation == 0 for p in result.plan.placements)


@pytest.mark.parametrize("expire_on", [2, 3])
def test_scored_retry_timeout_preserves_fallback(
    room: Room,
    workstation: Plan,
    context: VerificationContext,
    monkeypatch: pytest.MonkeyPatch,
    expire_on: int,
) -> None:
    elapsed = 0.0
    calls = 0
    solve = cp_model.CpSolver.solve

    def run(solver: cp_model.CpSolver, model: cp_model.CpModel) -> cp_model.CpSolverStatus:
        nonlocal elapsed, calls
        calls += 1
        budget = solver.parameters.max_time_in_seconds
        if calls == expire_on:
            assert model.has_objective()
            elapsed += budget
            return cp_model.UNKNOWN
        if calls > expire_on:
            assert not model.has_objective()
            assert LIMITS.time_limit_s / 2 <= budget <= LIMITS.time_limit_s - elapsed
        return solve(solver, model)

    def check(room: Room, plan: Plan, context: VerificationContext) -> CheckReport:
        report = verify_plan(room, plan, context)
        if 0 < calls < expire_on:
            report.passed = False
            report.violations.append(Violation(code="NO_WALKWAY", items=["seat"]))
        return report

    monkeypatch.setattr(cp_model.CpSolver, "solve", run)
    monkeypatch.setattr("roomcraft_solver.placement.monotonic", lambda: elapsed)
    monkeypatch.setattr("roomcraft_solver.placement.verify_plan", check)
    result = solve_layout(room, workstation, context, LIMITS, product_categories=CATEGORIES)
    assert calls > expire_on and result.status == "verified"


@pytest.mark.parametrize(
    "rejections,blocked_aisle", [(1, False), (2, False), (2, True), (3, False)]
)
def test_walkway_retries_for_workstation(
    room: Room,
    workstation: Plan,
    context: VerificationContext,
    monkeypatch: pytest.MonkeyPatch,
    rejections: int,
    blocked_aisle: bool,
) -> None:
    workstation.preferences = [Preference(type="facing", item="seat", target="cabinet", weight=3)]
    if blocked_aisle:
        # The desk can stay here but the entrance wall cannot be kept clear.
        context.pinned_placements = [ItemPlacement(item="cabinet", x_cm=0, y_cm=0, rotation=0)]
        context.pinned_product_ids = {"cabinet": "test_product"}
        workstation.items[0].pinned = True
    rejected = 0

    def reject_first(room: Room, candidate: Plan, context: VerificationContext) -> CheckReport:
        nonlocal rejected
        report = verify_plan(room, candidate, context)
        if len(candidate.placements) == len(candidate.items) and rejected < rejections:
            rejected += 1
            report.passed = False
            report.violations.append(Violation(code="NO_WALKWAY", items=["seat"]))
        return report

    monkeypatch.setattr("roomcraft_solver.placement.verify_plan", reject_first)
    result = solve_layout(room, workstation, context, LIMITS, product_categories=CATEGORIES)
    assert (
        result.grid_search_attempted
        and result.plan
        and verify_plan(room, result.plan, context).passed
    )
    poses = {p.item: p for p in result.plan.placements}
    assert result.rejected_candidates >= rejections
    if blocked_aisle:
        assert poses["cabinet"] == context.pinned_placements[0]
    elif rejections <= 2:
        assert result.attempts == rejections + 1
        assert (poses["seat"].rotation - poses["cabinet"].rotation) % 360 == 180
        if rejections == 2:
            assert min(p.x_cm for p in poses.values()) >= context.policy.walkway_width_cm


@pytest.mark.parametrize(
    "override", ["far_from", "facing", "unrelated", "ambiguous", "side_access"]
)
def test_no_inferred_pair_overrides_other_intent(
    room: Room, workstation: Plan, context: VerificationContext, override: str
) -> None:
    if override == "unrelated":
        workstation.preferences = []
    elif override == "ambiguous":
        extra = workstation.items[1].model_copy(update={"id": "other", "priority": 3})
        workstation.items.append(extra)
        context.access_sides["other"] = ["front"]
    elif override == "side_access":
        context.access_sides["seat"] = ["right"]
    else:
        target = "entry" if override == "facing" else "cabinet"
        workstation.preferences.append(
            Preference(type=override, item="seat", target=target, weight=5)
        )
    generic = PlacementModel(room, workstation, context)
    informed = PlacementModel(room, workstation, context, product_categories=CATEGORIES)
    assert str(informed.model.proto) == str(generic.model.proto)


@pytest.mark.parametrize(
    "gap,offset,preferred",
    [(0, 0, False), (9, 0, False), (10, 0, True), (30, 1, True), (31, 0, False), (20, 50, False)],
)
def test_furniture_near_scores_edges_and_overhang(
    room: Room,
    workstation: Plan,
    context: VerificationContext,
    gap: int,
    offset: int,
    preferred: bool,
) -> None:
    # Both fronts remain accessible even when the two sides touch.
    model = PlacementModel(room, workstation, context)
    for item, x, y in [("cabinet", 50, 30), ("seat", 150 + gap, 30 + offset)]:
        pose = model.items[item]
        model.model.add(pose.x == x)
        model.model.add(pose.y == y)
        model.model.add(pose.rotation == 0)
    solver = cp_model.CpSolver()
    solver.parameters.num_search_workers = 1
    assert solver.solve(model.model) == cp_model.OPTIMAL
    assert (solver.objective_value == 0) == preferred


@pytest.mark.parametrize("angle", [0, 90, 180, 270])
@pytest.mark.parametrize(
    "anchor,relation",
    [
        ("desk", "near"),
        ("armchair", "near"),
        ("armchair", "near_reversed"),
        ("armchair", "beside_left"),
        ("armchair", "beside_right"),
    ],
)
def test_lamp_beside_rotated_furniture(
    room: Room,
    workstation: Plan,
    context: VerificationContext,
    angle: int,
    anchor: str,
    relation: str,
) -> None:
    if relation == "near_reversed":
        workstation.preferences = [Preference(type="near", item="cabinet", target="seat", weight=2)]
    else:
        workstation.preferences = [
            Preference(type=relation, item="seat", target="cabinet", weight=2)
        ]
    context.pinned_placements = [ItemPlacement(item="cabinet", x_cm=100, y_cm=100, rotation=angle)]
    workstation.items[0].pinned = True
    context.pinned_product_ids = {"cabinet": "test_product"}
    result = solve_layout(
        room,
        workstation,
        context,
        LIMITS,
        product_categories={"test_product": anchor, "second": "floor_lamp"},
    )
    assert result.plan and verify_plan(room, result.plan, context).passed
    lamp = next(p for p in result.plan.placements if p.item == "seat")
    w, d = footprint(41, 49, lamp.rotation)
    along, across, length, depth = (
        (lamp.x_cm, lamp.y_cm, w, d) if angle % 180 == 0 else (lamp.y_cm, lamp.x_cm, d, w)
    )
    assert 10 <= max(along - 200, 100 - along - length) <= 30
    assert 100 <= across and across + depth <= 150
    if relation == "beside_left":
        assert (along > 200) == (angle in (0, 90))
    elif relation == "beside_right":
        assert (along > 200) == (angle in (180, 270))


def test_blocked_side_yields_to_a_pin(
    room: Room, workstation: Plan, context: VerificationContext
) -> None:
    anchor = ItemPlacement(item="cabinet", x_cm=200, y_cm=0, rotation=0)
    context.pinned_placements = [anchor]
    context.pinned_product_ids = {"cabinet": "test_product"}
    workstation.items[0].pinned = True
    workstation.preferences = [
        Preference(type="beside_left", item="seat", target="cabinet", weight=5)
    ]
    result = solve_layout(room, workstation, context, LIMITS)
    assert result.plan and verify_plan(room, result.plan, context).passed
    assert anchor in result.plan.placements


@pytest.mark.parametrize("explicit", [False, True])
def test_compact_desk_pair_respects_product_clearance(
    room: Room, workstation: Plan, context: VerificationContext, explicit: bool
) -> None:
    context.policy.require_walkway = False
    if not explicit:
        workstation.preferences = []
    desk = ItemPlacement(item="cabinet", x_cm=100, y_cm=0, rotation=0)
    context.pinned_placements = [desk]
    context.pinned_product_ids = {"cabinet": "test_product"}
    workstation.items[0].pinned = True
    result = solve_layout(room, workstation, context, LIMITS, product_categories=CATEGORIES)
    assert result.plan and verify_plan(room, result.plan, context).passed
    poses = {p.item: p for p in result.plan.placements}
    chair = poses["seat"]
    assert chair.rotation == 180
    assert chair.y_cm == 70  # 50 cm desk + mandatory 20 cm product clearance
    assert abs(chair.x_cm + 20 - 150) <= 1


@pytest.mark.parametrize("category", ["bed", "wardrobe"])
def test_prefer_back_to_wall_without_explicit_preferences(
    room: Room, plan: Plan, context: VerificationContext, category: str
) -> None:
    context.policy.require_walkway = False
    context.policy.allowed_rotations = [0]
    plan.placements = []
    result = solve_layout(
        room, plan, context, LIMITS, product_categories={"test_product": category}
    )
    assert result.plan and verify_plan(room, result.plan, context).passed
    assert result.plan.placements[0].y_cm == 0


@pytest.mark.parametrize("wall", [0, 1, 2, 3])
@pytest.mark.parametrize("category", ["bed", "wardrobe"])
def test_entrance_space_breaks_ties_without_floating_furniture(
    room: Room, plan: Plan, context: VerificationContext, wall: int, category: str
) -> None:
    # 80 cm door, exactly 60 cm spare along the same wall, 160 cm of furniture.
    context.policy.require_walkway = False
    context.policy.allowed_rotations = [wall * 90]
    door = room.openings[0]
    door.wall, door.offset_cm = wall, 0
    plan.items[0].snapshot.w_cm = context.products["test_product"].w_cm = 160
    plan.placements = []
    result = solve_layout(
        room, plan, context, LIMITS, product_categories={"test_product": category}
    )
    assert result.plan and verify_plan(room, result.plan, context).passed
    p = result.plan.placements[0]
    assert (p.x_cm, p.y_cm) == [(140, 0), (250, 140), (0, 250), (0, 0)][wall]


@pytest.mark.parametrize("width", [161, 220])
def test_entrance_preference_never_rules_out_a_tight_fit(
    room: Room, plan: Plan, context: VerificationContext, width: int
) -> None:
    # At width 220 the only flush headboard sits right next to the hinge.
    context.policy.require_walkway = False
    context.policy.allowed_rotations = [0]
    door = room.openings[0]
    door.wall, door.offset_cm, door.hinge = 0, 0, "end"
    plan.items[0].snapshot.w_cm = context.products["test_product"].w_cm = width
    plan.items[0].snapshot.d_cm = context.products["test_product"].d_cm = 200
    plan.placements = []
    result = solve_layout(room, plan, context, LIMITS, product_categories={"test_product": "bed"})
    assert result.plan and verify_plan(room, result.plan, context).passed
    p = result.plan.placements[0]
    assert p.y_cm == 0 and 80 <= p.x_cm <= 300 - width


def test_requested_wall_beats_outward_door_preference(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    context.policy.require_walkway = False
    context.policy.allowed_rotations = [0]
    door = room.openings[0]
    door.wall, door.offset_cm, door.swing = 0, 0, "outward"
    plan.preferences = [Preference(type="against_wall", item="cabinet", wall_side="left", weight=1)]
    plan.placements = []
    result = solve_layout(room, plan, context, LIMITS, product_categories={"test_product": "bed"})
    assert result.plan and verify_plan(room, result.plan, context).passed
    p = result.plan.placements[0]
    assert (p.x_cm, p.y_cm) == (0, 0)


def test_standing_space_is_soft_and_does_not_certify_reachability(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    context.policy.require_walkway = False
    plan.items[0].pinned = True
    context.pinned_product_ids = {"cabinet": "test_product"}
    context.pinned_placements = [ItemPlacement(item="cabinet", x_cm=180, y_cm=230, rotation=0)]
    plan.placements = []
    result = solve_layout(
        room, plan, context, LIMITS, product_categories={"test_product": "wardrobe"}
    )
    assert result.plan and verify_plan(room, result.plan, context).passed
    context.policy.require_walkway = True
    assert "NO_WALKWAY" in {v.code for v in verify_plan(room, result.plan, context).violations}


def test_storage_prefers_a_usable_front_even_if_clearance_alone_fits(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    context.policy.require_walkway = False
    context.policy.allowed_rotations = [0]
    # The upper left satisfies the 20 cm operating clearance, but a person
    # cannot stand there. The upper right permits a 60 cm square.
    room.obstacles = [
        Obstacle(id="low", kind="pillar", x_cm=0, y_cm=80, w_cm=180, d_cm=10, height_cm=50)
    ]
    plan.placements = []
    result = solve_layout(
        room, plan, context, LIMITS, product_categories={"test_product": "wardrobe"}
    )
    assert result.plan and verify_plan(room, result.plan, context).passed
    pose = result.plan.placements[0]
    assert pose.y_cm == 0
    assert pose.x_cm + 50 >= 180 + 30


@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
@pytest.mark.parametrize("gap", [44, 45])
def test_storage_front_is_a_preference_at_each_rotation(
    room: Room, plan: Plan, context: VerificationContext, rotation: int, gap: int
) -> None:
    context.policy.require_walkway = False
    room.openings[0].swing = "outward"
    far = 300 - 50 - gap
    x, y = {0: (120, far), 90: (gap, 120), 180: (120, gap), 270: (far, 120)}[rotation]
    model = PlacementModel(room, plan, context)
    cabinet = model.items["cabinet"]
    model.model.add(cabinet.rotation == rotation)
    model.model.add(cabinet.x == x)
    model.model.add(cabinet.y == y)
    blocked = model._use_space_cost("cabinet", room, STORAGE_FRONT_CM)
    model.model.minimize(blocked)
    solver = cp_model.CpSolver()
    assert solver.solve(model.model) == cp_model.OPTIMAL
    assert solver.value(blocked) == (gap < 45)


@pytest.mark.parametrize("relation", [None, "facing", "near"])
def test_coffee_table_in_front_of_a_sofa_facing_the_room(
    room: Room, workstation: Plan, context: VerificationContext, relation: str | None
) -> None:
    """A table facing the arm of a sofa previously tied with one in front of it."""
    room.openings = []
    context.entrance_id = None
    context.policy.require_walkway = False
    sofa, table = workstation.items
    sofa.snapshot.w_cm, sofa.snapshot.d_cm = 180, 88
    table.snapshot.w_cm = table.snapshot.d_cm = 90
    for item in (sofa, table):
        item.snapshot.front_clearance_cm = 0
        context.products[item.product_id] = item.snapshot
    workstation.preferences = [Preference(type="against_wall", item=sofa.id, weight=4)]
    if relation:
        workstation.preferences.append(
            Preference(type=relation, item=table.id, target=sofa.id, weight=4)
        )
    result = solve_layout(
        room,
        workstation,
        context,
        LIMITS,
        product_categories={"test_product": "sofa", "second": "coffee_table"},
    )
    assert result.plan and verify_plan(room, result.plan, context).passed
    poses = {p.item: p for p in result.plan.placements}
    seat, top = poses[sofa.id], poses[table.id]
    facing = seat.rotation
    # Measure from the back wall towards the middle for each rotation.
    wall_offset, table_offset, centre_delta = {
        0: (seat.y_cm, top.y_cm, top.x_cm - seat.x_cm),
        90: (300 - seat.x_cm - 88, 300 - top.x_cm - 90, top.y_cm - seat.y_cm),
        180: (300 - seat.y_cm - 88, 300 - top.y_cm - 90, top.x_cm - seat.x_cm),
        270: (seat.x_cm, top.x_cm, top.y_cm - seat.y_cm),
    }[facing]
    assert wall_offset == 0
    assert 30 <= table_offset - 88 <= 50
    assert abs(centre_delta - 45) <= 5


def test_storage_prefers_space_for_both_doors_even_when_one_side_is_usable(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    context.policy.require_walkway = False
    context.policy.allowed_rotations = [0]
    plan.items[0].snapshot.w_cm = context.products["test_product"].w_cm = 118
    # The first 50 cm of one possible front would have only 20 cm free.
    # This leaves 68 cm to stand at the other end, enough for the standing score.
    room.obstacles = [
        Obstacle(id="low", kind="pillar", x_cm=0, y_cm=70, w_cm=50, d_cm=10, height_cm=50)
    ]
    plan.placements = []
    result = solve_layout(
        room, plan, context, LIMITS, product_categories={"test_product": "wardrobe"}
    )
    assert result.plan and verify_plan(room, result.plan, context).passed
    pose = result.plan.placements[0]
    assert pose.y_cm == 0 and pose.x_cm >= 50


@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
@pytest.mark.parametrize("gap", [34, 35])
def test_pullback_is_a_preference_only_at_each_rotation(
    room: Room, workstation: Plan, context: VerificationContext, rotation: int, gap: int
) -> None:
    """A fixed chair can stay even when its preferred pull-back space is missing."""
    context.policy.require_walkway = False
    # Position the chair so its rear edge is exactly 'gap' cm from a wall.
    point = {0: (120, gap), 90: (300 - 49 - gap, 120), 180: (120, 300 - 49 - gap), 270: (gap, 120)}
    x, y = point[rotation]
    model = PlacementModel(room, workstation, context)
    chair = model.items["seat"]
    model.model.add(chair.rotation == rotation)
    model.model.add(chair.x == x)
    model.model.add(chair.y == y)
    blocked = model._use_space_cost("seat", room, CHAIR_PULLBACK_CM, behind=True)
    model.model.minimize(blocked)
    solver = cp_model.CpSolver()
    assert solver.solve(model.model) == cp_model.OPTIMAL
    assert solver.value(blocked) == (gap < 35)


def test_desk_chair_has_room_to_slide_away_from_a_bed(
    room: Room, workstation: Plan, context: VerificationContext
) -> None:
    context.policy.require_walkway = False
    context.budget_cents = workstation.budget_cents = 14_000
    bed = workstation.items[0].model_copy(
        deep=True, update={"id": "bed", "product_id": "third", "priority": 3}
    )
    bed.snapshot.w_cm = 130
    bed.snapshot.d_cm = 200
    bed.snapshot.price_cents = 1000
    bed.snapshot.front_clearance_cm = 0
    workstation.items.append(bed)
    context.products["third"] = bed.snapshot
    context.access_sides["bed"] = ["left", "right"]
    context.required_item_ids.append("bed")
    result = solve_layout(
        room, workstation, context, LIMITS, product_categories={**CATEGORIES, "third": "bed"}
    )
    assert result.plan and verify_plan(room, result.plan, context).passed
    poses = {p.item: p for p in result.plan.placements}
    chair = poses["seat"]
    mattress = poses["bed"]
    w, d = (41, 49) if chair.rotation % 180 == 0 else (49, 41)
    dx, dy = {0: (0, -35), 90: (35, 0), 180: (0, 35), 270: (-35, 0)}[chair.rotation]
    x, y = chair.x_cm + dx, chair.y_cm + dy
    assert 0 <= x <= 300 - w and 0 <= y <= 300 - d
    bw, bd = (130, 200) if mattress.rotation % 180 == 0 else (200, 130)
    assert (
        x + w <= mattress.x_cm
        or mattress.x_cm + bw <= x
        or y + d <= mattress.y_cm
        or mattress.y_cm + bd <= y
    )
