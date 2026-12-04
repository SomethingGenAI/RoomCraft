"""Authored exact-basket quotes, never retailer or physical-evaluation evidence."""

import pytest

from roomcraft_schema import (
    CatalogueItem,
    DeliveryContext,
    DeliveryRule,
    ItemPlacement,
    Plan,
    Room,
    SolveLimits,
    VerificationContext,
)
from roomcraft_schema.commerce import DeliveryOrder, DeliverySummary, PurchaseLine
from roomcraft_solver.checker import context_hash, report_is_current, verify_plan
from roomcraft_solver.checker_budget import check_budget_inputs
from roomcraft_solver.costing import quote_delivery
from roomcraft_solver.placement import solve_layout
from roomcraft_solver.recovery import solve_with_recovery


@pytest.fixture
def basket_case(plan: Plan, context: VerificationContext) -> tuple[Plan, VerificationContext]:
    template = context.products["test_product"].model_copy(deep=True)
    template.delivery_mode, template.delivery_fee_cents = "order", 0
    template.w_cm = template.d_cm = 25
    template.front_clearance_cm = 0
    context.products = {}
    plan.items = []
    plan.placements = []
    context.access_sides = {}
    for index, (item_id, sku, price) in enumerate(
        [("cabinet", "desk_sku", 2000), ("bed", "frame_sku", 13500), ("seat", "chair_sku", 2999)]
    ):
        facts = template.model_copy(deep=True, update={"price_cents": price})
        if sku == "frame_sku":
            facts.purchase_lines = [
                PurchaseLine(
                    product_id=part,
                    title="Authored component",
                    product_url=f"https://example.test/{part}",
                    quantity=1,
                    unit_price_cents=unit_price,
                    price_checked_at=facts.price_checked_at,
                )
                for part, unit_price in [
                    ("frame_sku", 7000),
                    ("base_sku", 2500),
                    ("mattress_sku", 4000),
                ]
            ]
        context.products[sku] = facts
        plan.items.append(
            CatalogueItem(
                id=item_id,
                source="catalogue",
                product_id=sku,
                snapshot=facts.model_copy(deep=True),
                role="optional" if item_id == "seat" else "must_have",
                priority=index + 1,
            )
        )
        plan.placements.append(
            ItemPlacement(
                item=item_id,
                x_cm=100 + (index % 2) * 100,
                y_cm=100 + (index // 2) * 100,
                rotation=0,
            )
        )
        context.access_sides[item_id] = ["front"]
    context.required_item_ids = ["cabinet", "bed"]
    context.budget_cents = plan.budget_cents = 24399
    rule = DeliveryRule(
        id="basket_quote",
        retailer_id="authored_shop",
        postal_codes=["80331"],
        mode="per_order",
        fee_cents=5900,
        exact_basket=[
            {"product_id": sku, "quantity": 1, "unit_price_cents": price}
            for sku, price in [
                ("desk_sku", 2000),
                ("chair_sku", 2999),
                ("frame_sku", 7000),
                ("base_sku", 2500),
                ("mattress_sku", 4000),
            ]
        ],
    )
    context.delivery = DeliveryContext(
        postal_code="80331",
        rules={rule.id: rule},
        product_rule_ids={sku: rule.id for sku in context.products},
    )
    plan.delivery = _claimed_quote(plan)
    return plan, context


def _claimed_quote(plan: Plan) -> DeliverySummary:
    """Construct a candidate claim without using the solver's quotation implementation."""
    return DeliverySummary(
        postal_code="80331",
        orders=[
            DeliveryOrder(
                rule_id="basket_quote",
                retailer_id="authored_shop",
                item_ids=[i.id for i in plan.items],
                subtotal_cents=sum(i.snapshot.price_cents for i in plan.items),
                fee_cents=5900,
            )
        ],
    )


def test_exact_assembly_basket_passes_both_paths(
    room: Room, basket_case: tuple[Plan, VerificationContext], monkeypatch: pytest.MonkeyPatch
) -> None:
    plan, context = basket_case
    quoted = quote_delivery(plan, context)
    assert quoted.orders[0].subtotal_cents == 18499
    assert quoted.orders[0].fee_cents == 5900
    assert set(quoted.orders[0].item_ids) == {"cabinet", "bed", "seat"}

    def forbidden(*args: object, **kwargs: object) -> None:
        raise AssertionError("The independent checker must not quote through the solver.")

    monkeypatch.setattr("roomcraft_solver.costing.quote_delivery", forbidden)
    report = verify_plan(room, plan, context)
    assert report.passed and report.total_cents == 24399


@pytest.mark.parametrize(
    "change",
    [
        "subset",
        "superset",
        "duplicate_item",
        "component_quantity",
        "component_price",
        "offsetting_prices",
        "component_sku",
    ],
)
def test_changed_purchases_fail_even_with_plausible_stored_fee(
    room: Room, basket_case: tuple[Plan, VerificationContext], change: str
) -> None:
    plan, context = basket_case
    if change == "subset":
        plan.items.pop()
        plan.placements.pop()
        context.access_sides.pop("seat")
    elif change in {"superset", "duplicate_item"}:
        extra = plan.items[0].model_copy(deep=True, update={"id": "extra", "priority": 4})
        if change == "superset":
            extra.product_id = "extra_sku"
            context.products[extra.product_id] = extra.snapshot.model_copy(deep=True)
            context.delivery.product_rule_ids[extra.product_id] = "basket_quote"
        plan.items.append(extra)
    elif change == "offsetting_prices":
        context.products["desk_sku"].price_cents += 1
        context.products["chair_sku"].price_cents -= 1
    else:
        facts = context.products["frame_sku"]
        if change == "component_quantity":
            facts.purchase_lines[1].quantity += 1
        elif change == "component_price":
            facts.purchase_lines[1].unit_price_cents += 1
        else:
            facts.purchase_lines[1].product_id = "other_base_sku"
        facts.price_cents = sum(p.quantity * p.unit_price_cents for p in facts.purchase_lines)
    for item in plan.items:
        item.snapshot = context.products[item.product_id].model_copy(deep=True)
    plan.delivery = _claimed_quote(plan)
    with pytest.raises(ValueError, match="exact quoted retailer basket"):
        quote_delivery(plan, context)
    report = verify_plan(room, plan, context)
    assert not report.passed and not report.complete and report.total_cents is None
    assert "DELIVERY_MISMATCH" in {i.code for i in report.input_issues}


@pytest.mark.parametrize("other_retailer", [False, True])
def test_exact_quote_cannot_hide_retailer_superset_in_another_group(
    room: Room, basket_case: tuple[Plan, VerificationContext], other_retailer: bool
) -> None:
    plan, context = basket_case
    extra = plan.items[0].model_copy(
        deep=True, update={"id": "extra", "product_id": "extra_sku", "priority": 4}
    )
    plan.items.append(extra)
    context.products[extra.product_id] = extra.snapshot.model_copy(deep=True)
    context.delivery.rules["other_rule"] = DeliveryRule(
        id="other_rule",
        retailer_id="other_shop" if other_retailer else "authored_shop",
        postal_codes=["80331"],
        mode="per_order",
        fee_cents=100,
    )
    context.delivery.product_rule_ids[extra.product_id] = "other_rule"
    plan.delivery.orders.append(
        DeliveryOrder(
            rule_id="other_rule",
            retailer_id=context.delivery.rules["other_rule"].retailer_id,
            item_ids=["extra"],
            subtotal_cents=extra.snapshot.price_cents,
            fee_cents=100,
        )
    )
    if other_retailer:
        assert quote_delivery(plan, context).orders[0].fee_cents == 5900
        assert check_budget_inputs(plan, context) == (26499, [])
    else:
        with pytest.raises(ValueError, match="exact quoted retailer basket"):
            quote_delivery(plan, context)
        report = verify_plan(room, plan, context)
        assert not report.complete and report.total_cents is None
        assert any(i.code == "DELIVERY_MISMATCH" for i in report.input_issues)


def test_quote_counts_a_shared_sku_across_assembly_and_standalone_purchase(
    basket_case: tuple[Plan, VerificationContext],
) -> None:
    plan, context = basket_case
    facts = context.products["desk_sku"].model_copy(deep=True, update={"price_cents": 2500})
    context.products["base_sku"] = facts
    context.delivery.product_rule_ids["base_sku"] = "basket_quote"
    plan.items.append(
        CatalogueItem(
            id="spare",
            source="catalogue",
            product_id="base_sku",
            snapshot=facts,
            role="optional",
            priority=4,
        )
    )
    rule = context.delivery.rules["basket_quote"]
    next(line for line in rule.exact_basket if line.product_id == "base_sku").quantity = 2
    plan.delivery = _claimed_quote(plan)
    assert quote_delivery(plan, context).orders[0].subtotal_cents == 20999
    assert check_budget_inputs(plan, context) == (26899, [])


def test_fee_tampering_fails_independent_reconstruction(
    room: Room, basket_case: tuple[Plan, VerificationContext]
) -> None:
    plan, context = basket_case
    plan.delivery.orders[0].fee_cents = 0
    assert quote_delivery(plan, context).orders[0].fee_cents == 5900
    report = verify_plan(room, plan, context)
    assert not report.passed and report.total_cents == 24399
    assert any(i.code == "DELIVERY_MISMATCH" for i in report.input_issues)


def test_exact_scope_changes_invalidate_the_check(
    room: Room, basket_case: tuple[Plan, VerificationContext]
) -> None:
    plan, context = basket_case
    report = verify_plan(room, plan, context)
    assert report.passed
    before = context_hash(context)
    context.delivery.rules["basket_quote"].exact_basket[0].quantity += 1
    assert context_hash(context) != before
    assert not report_is_current(report, room, plan, context)


def test_optional_recovery_cannot_reuse_a_whole_basket_quote(
    room: Room, basket_case: tuple[Plan, VerificationContext]
) -> None:
    plan, context = basket_case
    context.budget_cents = plan.budget_cents = 23000
    result = solve_with_recovery(
        room, plan, context, SolveLimits(time_limit_s=2, max_candidates=10)
    )
    assert result.status == "stopped", result
    assert all(attempt.result.plan is None for attempt in result.attempts)
    assert result.attempts[-1].result.status == "invalid_input"
    assert len(result.attempts) == 2


def test_valid_exact_basket_reaches_actual_solver(
    room: Room, basket_case: tuple[Plan, VerificationContext]
) -> None:
    plan, context = basket_case
    result = solve_layout(room, plan, context, SolveLimits(time_limit_s=2, max_candidates=20))
    assert result.status == "verified", result
    assert result.report.total_cents == 24399
