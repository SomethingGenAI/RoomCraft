"""Authored cylinder sources and synthetic approvals/tariffs exercise transport bounds.

This integration does not approve a real mattress or establish any retailer delivery fee.
"""

import pytest
from catalogue_fixtures import NOW, approve_record
from test_catalogue_packaging import _card, _extract, _group, _section
from test_catalogue_sources import product as product

from roomcraft_api.catalogue import validate_catalogue
from roomcraft_schema import CatalogueItem, CheckPolicy, Plan, VerificationContext
from roomcraft_schema.catalogue import CatalogueFile
from roomcraft_schema.commerce import DeliveryLimits
from roomcraft_solver.checker_budget import check_budget_inputs
from roomcraft_solver.costing import DeliveryConstraintError, quote_delivery


@pytest.mark.parametrize(
    "diameter,length,width_cm,length_cm",
    [("30 cm", "104 cm", 30, 104), ("300.1 mm", "1.0401 m", 31, 105)],
)
@pytest.mark.parametrize(
    "limit",
    [
        "max_package_dimensions_cm",
        "max_package_length_cm",
        "max_package_volume_cm3",
        "max_order_volume_cm3",
        "max_package_weight_g",
        "max_order_weight_g",
    ],
)
@pytest.mark.parametrize("delta", [0, -1])
def test_extracted_cylinder_box_bounds_survive_normalization_quote_and_independent_check(
    product: dict[str, object],
    catalogue: CatalogueFile,
    diameter: str,
    length: str,
    width_cm: int,
    length_cm: int,
    limit: str,
    delta: int,
) -> None:
    rows = {"Länge": length, "Durchmesser": diameter, "Gewicht": "5.20 kg"}
    candidate = _extract(product, _section(_group(quantity=2, cards=_card(rows=rows)), total=2))
    # Only the artificial fixture is approved; the extractor candidate remains unapproved.
    catalogue.products[0].fulfilment = candidate.fulfilment
    rule = catalogue.delivery_rules[0].rule
    rule.limits = DeliveryLimits(max_package_length_cm=200)
    approve_record(catalogue.products[0])
    approve_record(catalogue.delivery_rules[0])
    checked = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    assessment = checked.assessments[0]
    assert assessment.eligible, assessment.issues
    terms = checked.delivery.product_terms["test_product"]
    package = terms.packages[0]
    assert (package.w_cm, package.d_cm, package.h_cm, package.weight_g, package.quantity) == (
        width_cm,
        length_cm,
        width_cm,
        5200,
        2,
    )
    plan = Plan(
        schema_version="1.0",
        id="synthetic_plan",
        room_id="synthetic_room",
        room_revision=1,
        catalogue_snapshot=checked.snapshot_id,
        budget_cents=10000,
        items=[
            CatalogueItem(
                id="synthetic_item",
                source="catalogue",
                product_id="test_product",
                snapshot=assessment.snapshot,
                role="must_have",
                priority=1,
            )
        ],
    )
    context = VerificationContext(
        policy=CheckPolicy(
            id="synthetic_policy",
            walkway_width_cm=60,
            window_clearance_cm=60,
            radiator_clearance_cm=10,
            allowed_rotations=[0, 90, 180, 270],
        ),
        budget_cents=plan.budget_cents,
        catalogue_snapshot=checked.snapshot_id,
        products={"test_product": assessment.snapshot},
        delivery=checked.delivery,
        access_sides={"synthetic_item": ["front"]},
        entrance_id="synthetic_door",
    )
    plan.delivery = quote_delivery(plan, context)
    assert check_budget_inputs(plan, context) == (5999, [])
    box_volume = width_cm * width_cm * length_cm
    boundaries = {
        "max_package_length_cm": length_cm,
        "max_package_volume_cm3": box_volume,
        "max_order_volume_cm3": box_volume * 2,
        "max_package_weight_g": 5200,
        "max_order_weight_g": 10400,
    }
    bound = (
        (width_cm + delta, length_cm, width_cm)
        if limit == "max_package_dimensions_cm"
        else (boundaries[limit] + delta)
    )
    context.delivery.rules["tariff"].limits = DeliveryLimits(**{limit: bound})
    if delta:
        with pytest.raises(DeliveryConstraintError):
            quote_delivery(plan, context)
        total, issues = check_budget_inputs(plan, context)
        assert total is None and {issue.code for issue in issues} == {"DELIVERY_MISMATCH"}
    else:
        plan.delivery = quote_delivery(plan, context)
        assert check_budget_inputs(plan, context) == (5999, [])
    assert candidate.approval is None
