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
    if delivery.fulfilment_mode == "self_transport":
        total = 0
        for item in catalogue:
            facts = context.products[item.product_id]
            total += (
                sum(line.quantity * line.unit_price_cents for line in facts.purchase_lines)
                if facts.purchase_lines
                else facts.price_cents
            )
        summary = plan.delivery
        if summary is None or (
            summary.fulfilment_mode != "self_transport"
            or summary.postal_code != delivery.postal_code
            or summary.pickup_store_id != delivery.pickup_store_id
            or summary.product_subtotal_cents != total
            or summary.orders
        ):
            mismatch(
                "Self-transport details differ from the trusted selection or user transport mode."
            )
        return total, issues
    if plan.delivery is not None and plan.delivery.fulfilment_mode != "delivery":
        mismatch("Stored fulfilment mode differs from the selected delivery service.")
    amounts: dict[str, int] = {}
    reference_values: dict[str, int] = {}
    purchase_units: dict[str, int] = {}
    surcharges: dict[str, int] = {}
    weights: dict[str, int] = {}
    volumes: dict[str, int] = {}
    item_ids: dict[str, set[str]] = {}
    sku_units: dict[str, dict[str, int]] = {}
    sku_prices: dict[str, dict[str, set[int]]] = {}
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
        item_ids.setdefault(rule_id, set()).add(item.id)
        rule = delivery.rules[rule_id]
        facts = context.products[item.product_id]
        lines = [
            (item.product_id, facts.price_cents, 1, delivery.product_terms.get(item.product_id))
        ]
        if facts.purchase_lines:
            lines = [
                (p.product_id, p.unit_price_cents, p.quantity, p.delivery_terms)
                for p in facts.purchase_lines
            ]
        for product_id, unit_price, quantity, terms in lines:
            quantities = sku_units.setdefault(rule_id, {})
            quantities[product_id] = quantities.get(product_id, 0) + quantity
            sku_prices.setdefault(rule_id, {}).setdefault(product_id, set()).add(unit_price)
            amounts[rule_id] = amounts.get(rule_id, 0) + quantity * unit_price
            purchase_units[rule_id] = purchase_units.get(rule_id, 0) + quantity
            if rule.subtotal_basis == "reference":
                if (
                    terms is None
                    or terms.reference_price_cents is None
                    or terms.reference_price_cents < unit_price
                ):
                    mismatch("Reference value for delivery is missing or below the purchase price.")
                    return None, issues
                reference_values[rule_id] = (
                    reference_values.get(rule_id, 0) + quantity * terms.reference_price_cents
                )
                if rule.regular_price_only and unit_price != terms.reference_price_cents:
                    mismatch("The selected delivery tariff excludes discounted purchases.")
                    return None, issues
            if rule.product_surcharges:
                if terms is None or terms.surcharge_cents is None:
                    mismatch("A selected product's delivery surcharge is unknown.")
                    return None, issues
                surcharges[rule_id] = surcharges.get(rule_id, 0) + quantity * terms.surcharge_cents
            limits = rule.limits
            if limits is not None:
                if terms is None or not terms.packages:
                    mismatch("Delivery restrictions require complete package measurements.")
                    return None, issues
                for package in terms.packages:
                    dimensions = [package.w_cm, package.d_cm, package.h_cm]
                    volume = package.w_cm * package.d_cm * package.h_cm
                    invalid = (
                        (
                            limits.max_package_weight_g is not None
                            and package.weight_g > limits.max_package_weight_g
                        )
                        or (
                            limits.max_package_volume_cm3 is not None
                            and volume > limits.max_package_volume_cm3
                        )
                        or (
                            limits.max_package_length_cm is not None
                            and max(dimensions) > limits.max_package_length_cm
                        )
                    )
                    if limits.max_package_dimensions_cm is not None:
                        actual, ceiling = (
                            sorted(dimensions),
                            sorted(limits.max_package_dimensions_cm),
                        )
                        invalid = invalid or any(actual[axis] > ceiling[axis] for axis in range(3))
                    if invalid:
                        mismatch("A selected package is outside the validated delivery limits.")
                        return None, issues
                    weights[rule_id] = (
                        weights.get(rule_id, 0) + package.weight_g * package.quantity * quantity
                    )
                    volumes[rule_id] = (
                        volumes.get(rule_id, 0) + volume * package.quantity * quantity
                    )
    summary = plan.delivery
    if summary is None or summary.postal_code != delivery.postal_code:
        mismatch("Missing order quotation or destination mismatch.")
    stored = {order.rule_id: order for order in summary.orders} if summary is not None else {}
    if set(stored) != set(amounts):
        mismatch("Quoted fulfilment groups differ from the selection.")
    total = 0
    for rule_id, subtotal in amounts.items():
        rule = delivery.rules[rule_id]
        if rule.exact_basket is not None:
            expected_ids = {entry.product_id for entry in rule.exact_basket}
            exact = set(sku_units[rule_id]) == expected_ids
            for entry in rule.exact_basket:
                exact = (
                    exact
                    and sku_units[rule_id].get(entry.product_id) == entry.quantity
                    and sku_prices[rule_id].get(entry.product_id) == {entry.unit_price_cents}
                )
            retailer_groups = [
                key for key in amounts if delivery.rules[key].retailer_id == rule.retailer_id
            ]
            if not exact or len(retailer_groups) != 1:
                mismatch("The purchased retailer basket differs from the exact delivery quote.")
                return None, issues
        if rule.country_scope != "DE" and delivery.postal_code not in rule.postal_codes:
            mismatch("Delivery has not been validated for the destination.")
        limits = rule.limits
        if limits is not None and (
            (limits.max_order_weight_g is not None and weights[rule_id] > limits.max_order_weight_g)
            or (
                limits.max_order_volume_cm3 is not None
                and volumes[rule_id] > limits.max_order_volume_cm3
            )
        ):
            mismatch("The selected order is outside the validated weight or volume limit.")
            return None, issues
        basis = reference_values[rule_id] if rule.subtotal_basis == "reference" else subtotal
        if rule.subtotal_bands:
            matches = [
                b
                for b in rule.subtotal_bands
                if basis >= b.min_subtotal_cents
                and (b.max_subtotal_cents is None or basis < b.max_subtotal_cents)
            ]
            if len(matches) != 1:
                mismatch("Order value has no unambiguous supported delivery tariff.")
                return None, issues
            fee = matches[0].fee_cents
        else:
            assert rule.fee_cents is not None
            fee = rule.fee_cents
            if rule.mode == "per_item":
                fee *= purchase_units[rule_id]
        if rule.free_at_subtotal_cents is not None and basis >= rule.free_at_subtotal_cents:
            fee = 0
        extra = surcharges.get(rule_id, 0) + rule.postal_code_surcharges.get(
            delivery.postal_code, 0
        )
        fee += extra
        total += subtotal + fee
        order = stored.get(rule_id)
        if order is None or (
            set(order.item_ids),
            order.retailer_id,
            order.subtotal_cents,
            order.fee_cents,
            order.tariff_subtotal_cents,
            order.surcharge_cents,
        ) != (
            item_ids[rule_id],
            rule.retailer_id,
            subtotal,
            fee,
            basis if rule.subtotal_basis == "reference" else None,
            extra,
        ):
            mismatch("Stored delivery details differ from trusted prices and tariff.")
    return total, issues
