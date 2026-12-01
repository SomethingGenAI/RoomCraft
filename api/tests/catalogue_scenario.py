"""Authored solver fixture extracted from source test_alternatives, without retrieval."""

from dataclasses import dataclass

from catalogue_fixtures import NOW

from roomcraft_api.catalogue import validate_catalogue
from roomcraft_api.catalogue_quotes import resolve_delivery
from roomcraft_schema import (
    CatalogueItem,
    CheckPolicy,
    DoorOpening,
    ItemPlacement,
    Plan,
    Point,
    Room,
    SolveLimits,
    VerificationContext,
)
from roomcraft_schema.catalogue import CatalogueFile
from roomcraft_solver.placement import solve_layout


@dataclass
class CatalogueScenario:
    catalogue: CatalogueFile
    room: Room
    source: Plan
    context: VerificationContext
    limits: SolveLimits


def make_scenario(catalogue: CatalogueFile, *, keep_other: bool = True) -> CatalogueScenario:
    checked = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    room = Room(
        schema_version="1.0",
        id="synthetic_room",
        revision=1,
        ceiling_height_cm=250,
        outline=[Point(x_cm=x, y_cm=y) for x, y in [(0, 0), (300, 0), (300, 300), (0, 300)]],
        openings=[
            DoorOpening(
                id="entry",
                kind="door",
                wall=3,
                offset_cm=20,
                width_cm=80,
                hinge="start",
                swing="inward",
            )
        ],
    )
    products = {a.product_id: a.snapshot for a in checked.assessments if a.eligible}
    pin = ItemPlacement(item="kept", x_cm=200, y_cm=100, rotation=0)
    context = VerificationContext(
        policy=CheckPolicy(
            id="synthetic",
            walkway_width_cm=60,
            window_clearance_cm=60,
            radiator_clearance_cm=10,
            allowed_rotations=[0, 90, 180, 270],
        ),
        budget_cents=20000,
        catalogue_snapshot=checked.snapshot_id,
        products=products,
        delivery=checked.delivery,
        required_item_ids=["target"],
        entrance_id="entry",
        pinned_placements=[pin] if keep_other else [],
        pinned_product_ids={"kept": "test_product"} if keep_other else {},
        access_sides={key: ["front"] for key in (["target", "kept"] if keep_other else ["target"])},
    )
    items = [
        CatalogueItem(
            id="target",
            source="catalogue",
            product_id="test_product",
            snapshot=products["test_product"],
            role="must_have",
            priority=1,
        )
    ]
    if keep_other:
        items.append(
            CatalogueItem(
                id="kept",
                source="catalogue",
                product_id="test_product",
                snapshot=products["test_product"],
                role="optional",
                priority=2,
                pinned=True,
            )
        )
    selection = Plan(
        schema_version="1.0",
        id="source_plan",
        room_id=room.id,
        room_revision=1,
        budget_cents=context.budget_cents,
        catalogue_snapshot=checked.snapshot_id,
        items=items,
    )
    limits = SolveLimits(time_limit_s=5, max_candidates=20)
    context.delivery = resolve_delivery(selection, checked)
    solved = solve_layout(room, selection, context, limits)
    assert solved.status == "verified", solved
    return CatalogueScenario(catalogue, room, solved.plan, context, limits)
