"""Deterministic order quotation from trusted rules, including repeated products."""

from __future__ import annotations

from collections import defaultdict

from roomcraft_schema import CatalogueItem, Plan, VerificationContext
from roomcraft_schema.commerce import DeliveryOrder, DeliverySummary


def quote_delivery(selection: Plan, context: VerificationContext) -> DeliverySummary | None:
    """Requote after every selection change; never use a candidate's claimed fees."""
    delivery = context.delivery
    if delivery is None:
        if any(
            context.products.get(i.product_id) is not None
            and context.products[i.product_id].delivery_mode == "order"
            for i in selection.items
            if isinstance(i, CatalogueItem)
        ):
            raise ValueError("order-priced products require a trusted delivery context")
        return None
    groups: dict[str, list[CatalogueItem]] = defaultdict(list)
    for item in selection.items:
        if not isinstance(item, CatalogueItem):
            continue
        rule_id = delivery.product_rule_ids.get(item.product_id)
        if rule_id is None or item.product_id not in context.products:
            raise ValueError("selected product has no trusted delivery rule or price")
        if (
            context.products[item.product_id].delivery_fee_cents
            or context.products[item.product_id].delivery_mode != "order"
        ):
            raise ValueError("order delivery cannot use per-item snapshot fees")
        groups[rule_id].append(item)
    orders = []
    for rule_id, items in sorted(groups.items()):
        rule = delivery.rules[rule_id]
        if delivery.postal_code not in rule.postal_codes:
            raise ValueError("delivery is not validated for this destination")
        subtotal = sum(context.products[i.product_id].price_cents for i in items)
        fee = rule.fee_cents * (len(items) if rule.mode == "per_item" else 1)
        if rule.free_at_subtotal_cents is not None and subtotal >= rule.free_at_subtotal_cents:
            fee = 0
        orders.append(
            DeliveryOrder(
                rule_id=rule_id,
                retailer_id=rule.retailer_id,
                item_ids=sorted(i.id for i in items),
                subtotal_cents=subtotal,
                fee_cents=fee,
            )
        )
    return DeliverySummary(postal_code=delivery.postal_code, orders=orders)
