"""Authored synthetic geometry fixtures, never retailer or real-room evidence."""

from datetime import date

import pytest

from roomcraft_schema import (
    CatalogueItem,
    CheckPolicy,
    DoorOpening,
    ItemPlacement,
    Plan,
    Point,
    ProductSnapshot,
    Room,
    VerificationContext,
)


@pytest.fixture
def room() -> Room:
    return Room(
        schema_version="1.0",
        id="test_room",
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


@pytest.fixture
def context() -> VerificationContext:
    return VerificationContext(
        policy=CheckPolicy(
            id="test_policy",
            walkway_width_cm=60,
            window_clearance_cm=60,
            radiator_clearance_cm=10,
            allowed_rotations=[0, 90, 180, 270],
        ),
        budget_cents=11000,
        catalogue_snapshot="synthetic-test-v1",
        products={
            "test_product": ProductSnapshot(
                w_cm=50,
                d_cm=50,
                height_cm=75,
                front_clearance_cm=20,
                price_cents=10000,
                delivery_fee_cents=1000,
                price_checked_at=date(2026, 11, 28),
            )
        },
        required_item_ids=["cabinet"],
        access_sides={"cabinet": ["front"]},
        entrance_id="entry",
    )


@pytest.fixture
def plan(room: Room, context: VerificationContext) -> Plan:
    return Plan(
        schema_version="1.0",
        id="test_plan",
        room_id=room.id,
        room_revision=room.revision,
        catalogue_snapshot=context.catalogue_snapshot,
        budget_cents=context.budget_cents,
        items=[
            CatalogueItem(
                id="cabinet",
                source="catalogue",
                product_id="test_product",
                snapshot=context.products["test_product"].model_copy(deep=True),
                role="must_have",
                priority=1,
            )
        ],
        placements=[ItemPlacement(item="cabinet", x_cm=100, y_cm=100, rotation=0)],
    )
