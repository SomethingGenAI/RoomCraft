"""Compiler-to-solver/checker synthetic boundaries; no held-out or physical evidence."""

import pytest
from catalogue_fixtures import NOW, approve_record, source_length

from api.tests.test_catalogue_motion_clearance import make_motion_catalogue
from roomcraft_api.catalogue import validate_catalogue
from roomcraft_schema import (
    CatalogueItem,
    CheckPolicy,
    ItemPlacement,
    Obstacle,
    Plan,
    Room,
    SlopedZone,
    SolveLimits,
    VerificationContext,
    compute_input_hash,
)
from roomcraft_schema.catalogue import CatalogueFile
from roomcraft_solver.checker import (
    context_hash,
    report_is_current,
    verify_plan,
)
from roomcraft_solver.costing import quote_delivery
from roomcraft_solver.placement import solve_layout


def _geometry(
    catalogue: CatalogueFile, rotation: int = 0, penetration: int = 0
) -> tuple[Room, Plan, VerificationContext]:
    make_motion_catalogue(catalogue)
    product = catalogue.products[0]
    product.dimensions.width = source_length("36")
    product.dimensions.depth = source_length("58")
    product.dimensions.height = source_length("70")
    approve_record(product)
    compiled = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    assessed = compiled.assessments[0]
    assert assessed.eligible, assessed.issues
    assert assessed.snapshot.front_clearance_cm == 118
    room = Room(
        schema_version="1.0",
        id="synthetic_motion_room",
        revision=1,
        ceiling_height_cm=250,
        outline=[{"x_cm": x, "y_cm": y} for x, y in [(0, 0), (400, 0), (400, 400), (0, 400)]],
        openings=[
            dict(
                id="entry",
                kind="door",
                wall=0,
                offset_cm=20,
                width_cm=80,
                hinge="start",
                swing="outward",
            )
        ],
    )
    x, y = {
        0: (180, 400 - 58 - 118 + penetration),
        90: (118 - penetration, 180),
        180: (180, 118 - penetration),
        270: (400 - 58 - 118 + penetration, 180),
    }[rotation]
    pose = ItemPlacement(item="cabinet", x_cm=x, y_cm=y, rotation=rotation)
    context = VerificationContext(
        policy=CheckPolicy(
            id="synthetic_motion_policy",
            walkway_width_cm=60,
            standing_headroom_cm=200,
            window_clearance_cm=60,
            radiator_clearance_cm=10,
            allowed_rotations=[0, 90, 180, 270],
        ),
        budget_cents=6000,
        catalogue_snapshot=compiled.snapshot_id,
        products={product.id: assessed.snapshot},
        delivery=compiled.delivery,
        required_item_ids=["cabinet"],
        access_sides={"cabinet": assessed.access_sides},
        entrance_id="entry",
        pinned_placements=[pose.model_copy()],
        pinned_product_ids={"cabinet": product.id},
    )
    plan = Plan(
        schema_version="1.0",
        id="synthetic_motion_plan",
        room_id=room.id,
        room_revision=room.revision,
        budget_cents=context.budget_cents,
        catalogue_snapshot=compiled.snapshot_id,
        placements=[pose],
        items=[
            CatalogueItem(
                id="cabinet",
                source="catalogue",
                product_id=product.id,
                snapshot=assessed.snapshot.model_copy(deep=True),
                role="must_have",
                priority=1,
                pinned=True,
            )
        ],
    )
    plan.delivery = quote_delivery(plan, context)
    return room, plan, context


def _pose(plan: Plan, context: VerificationContext, x: int, y: int, rotation: int) -> None:
    pose = ItemPlacement(item="cabinet", x_cm=x, y_cm=y, rotation=rotation)
    plan.placements = [pose]
    context.pinned_placements = [pose.model_copy()]


def _assert_agree(
    room: Room, plan: Plan, context: VerificationContext, passes: bool, code: str | None = None
) -> None:
    before = [value.model_dump() for value in (room, plan, context)]
    report = verify_plan(room, plan, context)
    assert not report.input_issues, report
    assert report.passed == passes, report
    result = solve_layout(room, plan, context, SolveLimits(time_limit_s=3, max_candidates=20))
    assert result.status == ("verified" if passes else "infeasible"), result
    assert [value.model_dump() for value in (room, plan, context)] == before
    if passes:
        assert verify_plan(room, result.plan, context).passed
        assert result.plan.items[0].snapshot.front_clearance_cm == 118
    else:
        assert result.plan is None
        if code is not None:
            assert code in {violation.code for violation in report.violations}


@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
@pytest.mark.parametrize("penetration", [0, 1])
def test_compiled_combined_clearance_at_wall_boundary_in_every_rotation(
    catalogue: CatalogueFile, rotation: int, penetration: int
) -> None:
    room, plan, context = _geometry(catalogue, rotation, penetration)
    _assert_agree(room, plan, context, penetration == 0, "CLEARANCE_BLOCKED")


@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
@pytest.mark.parametrize("penetration", [0, 1])
def test_compiled_combined_clearance_at_obstacle_boundary_in_every_rotation(
    catalogue: CatalogueFile, rotation: int, penetration: int
) -> None:
    room, plan, context = _geometry(catalogue, rotation)
    _pose(plan, context, 150, 150, rotation)
    x, y, width, depth = {
        0: (150, 326 - penetration, 36, 10),
        90: (22 + penetration, 150, 10, 36),
        180: (150, 22 + penetration, 36, 10),
        270: (326 - penetration, 150, 10, 36),
    }[rotation]
    room.obstacles = [
        Obstacle(id="block", kind="pillar", x_cm=x, y_cm=y, w_cm=width, d_cm=depth, height_cm=100)
    ]
    _assert_agree(room, plan, context, penetration == 0, "CLEARANCE_BLOCKED")
    if penetration:
        assert any(
            violation.code == "CLEARANCE_BLOCKED"
            and violation.target == "block"
            and violation.amount_cm == 1
            for violation in verify_plan(room, plan, context).violations
        )


@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
@pytest.mark.parametrize("penetration", [0, 1])
@pytest.mark.parametrize("standing", [False, True])
def test_compiled_motion_retains_mechanical_roof_and_standing_roof_checks(
    catalogue: CatalogueFile, rotation: int, penetration: int, standing: bool
) -> None:
    room, plan, context = _geometry(catalogue, rotation)
    # At rotation 180 the strip's outer edge is y=30 (70 cm mechanical headroom)
    # or y=100 (200 cm standing headroom). The furniture itself is in the high area.
    x, y, width, depth = 180, (218 if standing else 148) - penetration, 36, 58
    turns = ((rotation - 180) % 360) // 90
    for _ in range(turns):
        x, y, width, depth = 400 - y - depth, x, depth, width
    _pose(plan, context, x, y, rotation)
    room.openings[0].wall = (3 + turns) % 4
    room.sloped_zones = [
        SlopedZone(
            id="roof",
            wall=turns,
            low_height_cm=100 if standing else 10,
            full_height_at_cm=150 if standing else 120,
        )
    ]
    if not standing:
        context.policy.standing_headroom_cm = None
    report = verify_plan(room, plan, context)
    assert "CEILING_TOO_LOW" not in {violation.code for violation in report.violations}
    _assert_agree(room, plan, context, penetration == 0, "CLEARANCE_BLOCKED")
    if penetration and standing:
        context.policy.standing_headroom_cm = None
        assert verify_plan(room, plan, context).passed


@pytest.mark.parametrize("height,passes", [(200, True), (199, False)])
def test_compiled_low_furniture_does_not_waive_flat_standing_requirement(
    catalogue: CatalogueFile, height: int, passes: bool
) -> None:
    room, plan, context = _geometry(catalogue)
    room.ceiling_height_cm = height
    _assert_agree(room, plan, context, passes, "CLEARANCE_BLOCKED")


@pytest.mark.parametrize("corridor", [60, 59])
def test_clear_local_compound_space_still_requires_continuous_corridor(
    catalogue: CatalogueFile, corridor: int
) -> None:
    room, plan, context = _geometry(catalogue)
    _pose(plan, context, 240, 200, 0)
    room.obstacles = [
        Obstacle(id="top", kind="pillar", x_cm=120, y_cm=0, w_cm=20, d_cm=170, height_cm=100),
        Obstacle(
            id="bottom",
            kind="pillar",
            x_cm=120,
            y_cm=170 + corridor,
            w_cm=20,
            d_cm=400 - 170 - corridor,
            height_cm=100,
        ),
    ]
    report = verify_plan(room, plan, context)
    assert not report.input_issues
    assert report.passed == (corridor == 60), report
    result = solve_layout(room, plan, context, SolveLimits(time_limit_s=3, max_candidates=1))
    if corridor == 60:
        assert result.status == "verified", result
        assert verify_plan(room, result.plan, context).passed
    else:
        assert {violation.code for violation in report.violations} == {"NO_WALKWAY"}
        assert result.plan is None and result.status == "search_limit", result
        assert result.candidate_rejection_codes == {"NO_WALKWAY": 1}


@pytest.mark.parametrize("change", ["mechanical", "human"])
def test_changed_compound_terms_invalidate_exact_verified_plan_identity(
    catalogue: CatalogueFile, change: str
) -> None:
    room, plan, context = _geometry(catalogue)
    original_report = verify_plan(room, plan, context)
    assert original_report.passed
    original_input, original_context = compute_input_hash(plan, room), context_hash(context)
    if change == "mechanical":
        catalogue.products[0].clearance.extent.value = "59"
        approve_record(catalogue.products[0])
    else:
        catalogue.policy.heuristics["human_use"].allowance_cm = 61
        approve_record(catalogue.policy)
    compiled = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    assessed = compiled.assessments[0]
    assert assessed.eligible and assessed.snapshot.front_clearance_cm == 119
    plan.items[0].snapshot = assessed.snapshot.model_copy(deep=True)
    plan.catalogue_snapshot = compiled.snapshot_id
    context.products[assessed.product_id] = assessed.snapshot
    context.catalogue_snapshot = compiled.snapshot_id
    assert compute_input_hash(plan, room) != original_input
    assert context_hash(context) != original_context
    assert not report_is_current(original_report, room, plan, context)
    _assert_agree(room, plan, context, False, "CLEARANCE_BLOCKED")
