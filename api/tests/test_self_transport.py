"""Self-transport planning keeps price/fit checks and declares unconfirmed store stock."""

from datetime import timedelta

import pytest
from catalogue_fixtures import NOW, OBSERVED, approve_record
from pydantic import ValidationError
from test_catalogue_assembly import make_assembly

from roomcraft_api.catalogue import catalogue_snapshot_id, validate_catalogue
from roomcraft_api.catalogue_quotes import resolve_delivery
from roomcraft_schema import (
    CatalogueItem,
    CheckPolicy,
    Plan,
    Point,
    Room,
    SolveLimits,
    VerificationContext,
)
from roomcraft_schema.catalogue import CatalogueFile
from roomcraft_schema.commerce import DeliveryContext, DeliverySummary
from roomcraft_solver.checker import context_hash, report_is_current, verify_plan
from roomcraft_solver.checker_budget import check_budget_inputs
from roomcraft_solver.costing import quote_delivery
from roomcraft_solver.placement import solve_layout


def _scenario(catalogue: CatalogueFile, budget: int = 4999):
    checked = validate_catalogue(
        catalogue,
        postal_code="10115",
        as_of=NOW,
        fulfilment_mode="self_transport",
        pickup_store_id="planned_store",
    )
    assessment = checked.assessments[0]
    assert assessment.eligible, assessment.issues
    room = Room(
        schema_version="1.0",
        id="room",
        revision=1,
        ceiling_height_cm=250,
        outline=[Point(x_cm=x, y_cm=y) for x, y in [(0, 0), (300, 0), (300, 300), (0, 300)]],
        openings=[
            dict(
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
    context = VerificationContext(
        policy=CheckPolicy(
            id="authored",
            walkway_width_cm=60,
            standing_headroom_cm=200,
            window_clearance_cm=60,
            radiator_clearance_cm=10,
            allowed_rotations=[0, 90, 180, 270],
        ),
        budget_cents=budget,
        catalogue_snapshot=checked.snapshot_id,
        products={assessment.product_id: assessment.snapshot},
        delivery=checked.delivery,
        required_item_ids=["cabinet"],
        access_sides={"cabinet": assessment.access_sides},
        entrance_id="entry",
    )
    selection = Plan(
        schema_version="1.0",
        id="plan",
        room_id=room.id,
        room_revision=1,
        budget_cents=budget,
        catalogue_snapshot=checked.snapshot_id,
        items=[
            CatalogueItem(
                id="cabinet",
                source="catalogue",
                product_id=assessment.product_id,
                snapshot=assessment.snapshot,
                role="must_have",
                priority=1,
            )
        ],
    )
    return room, selection, context, checked


@pytest.mark.parametrize("stock", ["missing", "unknown", "unavailable", "stale"])
def test_planning_does_not_claim_store_inventory_or_require_a_delivery_quote(
    catalogue: CatalogueFile, stock: str
) -> None:
    product = catalogue.products[0]
    product.delivery_rule_id = None
    catalogue.delivery_rules = []
    if stock == "missing":
        product.availability = None
    elif stock == "stale":
        product.availability.evidence.observed_at -= timedelta(days=2)
    else:
        product.availability.state = stock
    approve_record(product)
    before = catalogue.model_dump()
    failed = validate_catalogue(catalogue, postal_code="10115", as_of=NOW)
    assert not failed.assessments[0].eligible
    room, plan, context, checked = _scenario(catalogue)
    assert resolve_delivery(plan, checked).fulfilment_mode == "self_transport"
    result = solve_layout(room, plan, context, SolveLimits(time_limit_s=5, max_candidates=30))
    assert result.status == "verified", result
    assert result.report.total_cents == 4999
    assert result.plan.delivery.orders == []
    assert result.plan.delivery.product_subtotal_cents == 4999
    assert verify_plan(room, result.plan, context).passed
    assert catalogue.model_dump() == before


@pytest.mark.parametrize("problem", ["price_stale", "missing_dimensions", "unreviewed"])
def test_planning_keeps_required_product_facts_and_fresh_price_gate(
    catalogue: CatalogueFile, problem: str
) -> None:
    product = catalogue.products[0]
    if problem == "price_stale":
        product.price.evidence.observed_at = OBSERVED - timedelta(days=2)
    elif problem == "missing_dimensions":
        product.dimensions = None
    approve_record(product)
    if problem == "unreviewed":
        product.approval = None
    checked = validate_catalogue(
        catalogue, postal_code="10115", as_of=NOW, fulfilment_mode="self_transport"
    )
    assert not checked.assessments[0].eligible
    assert checked.assessments[0].snapshot is None


def test_complete_component_cost_and_budget_boundary_are_independent(
    catalogue: CatalogueFile,
) -> None:
    make_assembly(catalogue)
    base = catalogue.products[0]
    base.assembly.parts[0].availability.state = "unavailable"
    base.assembly.parts[0].delivery_rule_id = None
    approve_record(base)
    room, plan, context, _ = _scenario(catalogue, budget=8999)
    result = solve_layout(room, plan, context, SolveLimits(time_limit_s=5, max_candidates=30))
    assert result.status == "verified", result
    assert result.report.total_cents == 4999 + 2 * 2000
    assert check_budget_inputs(result.plan, context) == (8999, [])
    context.budget_cents -= 1
    plan.budget_cents -= 1
    denied = solve_layout(room, plan, context, SolveLimits(time_limit_s=5, max_candidates=30))
    assert denied.plan is None
    assert any(v.code == "OVER_BUDGET" for v in denied.report.violations)


def test_stale_component_price_blocks_self_transport(catalogue: CatalogueFile) -> None:
    make_assembly(catalogue)
    base = catalogue.products[0]
    base.assembly.parts[0].price.evidence.observed_at -= timedelta(days=2)
    approve_record(base)
    checked = validate_catalogue(
        catalogue, postal_code="10115", as_of=NOW, fulfilment_mode="self_transport"
    )
    assert not checked.assessments[0].eligible
    assert any(
        i.field.startswith("assembly.") and i.code == "STALE" for i in checked.assessments[0].issues
    )


def test_mode_and_store_changes_invalidate_existing_verification(catalogue: CatalogueFile) -> None:
    room, plan, context, _ = _scenario(catalogue)
    result = solve_layout(room, plan, context, SolveLimits(time_limit_s=5, max_candidates=30))
    assert result.status == "verified"
    original = context_hash(context)
    context.delivery.pickup_store_id = "another_store"
    assert context_hash(context) != original
    assert not report_is_current(result.report, room, result.plan, context)
    assert not verify_plan(room, result.plan, context).passed
    context.delivery = DeliveryContext(postal_code="10115", rules={}, product_rule_ids={})
    assert not report_is_current(result.report, room, result.plan, context)
    assert not verify_plan(room, result.plan, context).passed


def test_counterfeit_subtotal_is_rejected_by_schema_and_independent_checker(
    catalogue: CatalogueFile,
) -> None:
    _, plan, context, _ = _scenario(catalogue)
    plan.delivery = quote_delivery(plan, context)
    plan.delivery.product_subtotal_cents -= 1
    with pytest.raises(ValidationError):
        Plan.model_validate(plan.model_dump())
    total, issues = check_budget_inputs(plan, context)
    assert total == 4999
    assert issues and issues[0].code == "DELIVERY_MISMATCH"


def test_default_delivery_serialization_and_snapshot_identity_are_preserved(
    catalogue: CatalogueFile,
) -> None:
    original = catalogue_snapshot_id(catalogue)
    checked = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    assert "fulfilment_mode" not in checked.delivery.model_dump()
    assert "pickup_store_id" not in checked.delivery.model_dump()
    assert DeliverySummary(postal_code="80331", orders=[]).model_dump() == {
        "postal_code": "80331",
        "orders": [],
    }
    assert catalogue_snapshot_id(catalogue) == original


def test_self_transport_cannot_smuggle_a_delivery_tariff(catalogue: CatalogueFile) -> None:
    with pytest.raises(ValidationError):
        DeliveryContext(
            postal_code="80331",
            fulfilment_mode="self_transport",
            rules={"tariff": catalogue.delivery_rules[0].rule},
            product_rule_ids={catalogue.products[0].id: "tariff"},
        )


def test_real_numeric_store_identifiers_are_preserved() -> None:
    context = DeliveryContext(
        postal_code="80331",
        rules={},
        product_rule_ids={},
        fulfilment_mode="self_transport",
        pickup_store_id="063",
    )
    summary = DeliverySummary(
        postal_code="80331",
        orders=[],
        fulfilment_mode="self_transport",
        product_subtotal_cents=1234,
        pickup_store_id="063",
    )
    assert context.pickup_store_id == summary.pickup_store_id == "063"
