"""Independent budget reconstruction. Does not import solver quotation/preprocessing."""

from __future__ import annotations

from roomcraft_schema import CatalogueItem, InputIssue, Plan, VerificationContext


def check_budget_inputs(
    plan: Plan, context: VerificationContext
) -> tuple[int | None, list[InputIssue]]:
    """Compare the stored quotation with independently recomputed trusted charges."""
    catalogue = [i for i in plan.items if isinstance(i, CatalogueItem)]
    issues: list[InputIssue] = []

    def mismatch(detail: str) -> None:
        issues.append(InputIssue(code="DELIVERY_MISMATCH", detail=detail))

    if any(i.product_id not in context.products for i in catalogue):
        return None, issues  # The main checker supplies UNKNOWN_PRODUCT.
    if context.delivery is None:
        if any(context.products[i.product_id].delivery_mode == "order" for i in catalogue):
            mismatch("Order-priced products have no trusted delivery context.")
            return None, issues
        if plan.delivery is not None:
            mismatch("Order quotation has no matching trusted delivery context.")
        return sum(
            context.products[i.product_id].price_cents
            + context.products[i.product_id].delivery_fee_cents
            for i in catalogue
        ), issues
    delivery = context.delivery
    amounts: dict[str, int] = {}
    item_ids: dict[str, set[str]] = {}
    for item in catalogue:
        rule_id = delivery.product_rule_ids.get(item.product_id)
        if rule_id is None:
            mismatch("A selected product has no validated delivery rule.")
            return None, issues
        if (
            context.products[item.product_id].delivery_fee_cents
            or context.products[item.product_id].delivery_mode != "order"
        ):
            mismatch("Order delivery conflicts with legacy per-item snapshot fees.")
        amounts[rule_id] = amounts.get(rule_id, 0) + context.products[item.product_id].price_cents
        item_ids.setdefault(rule_id, set()).add(item.id)
    summary = plan.delivery
    if summary is None or summary.postal_code != delivery.postal_code:
        mismatch("Missing order quotation or destination mismatch.")
    stored = {order.rule_id: order for order in summary.orders} if summary is not None else {}
    if set(stored) != set(amounts):
        mismatch("Quoted fulfilment groups differ from the selection.")
    total = 0
    for rule_id, subtotal in amounts.items():
        rule = delivery.rules[rule_id]
        if delivery.postal_code not in rule.postal_codes:
            mismatch("Delivery has not been validated for the destination.")
        fee = rule.fee_cents
        if rule.mode == "per_item":
            fee *= len(item_ids[rule_id])
        if rule.free_at_subtotal_cents is not None and subtotal >= rule.free_at_subtotal_cents:
            fee = 0
        total += subtotal + fee
        order = stored.get(rule_id)
        if order is None or (
            set(order.item_ids),
            order.retailer_id,
            order.subtotal_cents,
            order.fee_cents,
        ) != (item_ids[rule_id], rule.retailer_id, subtotal, fee):
            mismatch("Stored delivery details differ from trusted prices and tariff.")
    return total, issues
