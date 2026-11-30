"""Deterministic order quotation from trusted rules, including repeated products."""

from __future__ import annotations

from collections import defaultdict

from roomcraft_schema import CatalogueItem, Plan, VerificationContext
from roomcraft_schema.commerce import DeliveryOrder, DeliveryPackage, DeliveryRule, DeliverySummary


class DeliveryConstraintError(ValueError):
    """Known packed goods exceed a sourced fulfilment limit; selection may be revised."""


def quote_delivery(selection: Plan, context: VerificationContext) -> DeliverySummary | None:
    """Requote after every selection change; never use a candidate's claimed fees."""
    context = VerificationContext.model_validate(context.model_dump())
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
    if delivery.fulfilment_mode == "self_transport":
        selected = [item for item in selection.items if isinstance(item, CatalogueItem)]
        if any(item.product_id not in context.products for item in selected):
            raise ValueError("selected product has no trusted price")
        return DeliverySummary(
            postal_code=delivery.postal_code,
            orders=[],
            fulfilment_mode="self_transport",
            pickup_store_id=delivery.pickup_store_id,
            product_subtotal_cents=sum(
                context.products[item.product_id].price_cents for item in selected
            ),
        )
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
        if rule.country_scope != "DE" and delivery.postal_code not in rule.postal_codes:
            raise ValueError("delivery is not validated for this destination")
        subtotal = sum(context.products[i.product_id].price_cents for i in items)
        tariff_subtotal = subtotal
        surcharge = rule.postal_code_surcharges.get(delivery.postal_code, 0)
        packages: list[DeliveryPackage] = []
        if rule.subtotal_basis == "reference":
            tariff_subtotal = 0
        purchase_units = 0
        basket: dict[tuple[str, int], int] = defaultdict(int)
        for item in items:
            snapshot = context.products[item.product_id]
            purchases = (
                [
                    (line.product_id, line.unit_price_cents, line.quantity, line.delivery_terms)
                    for line in snapshot.purchase_lines
                ]
                if snapshot.purchase_lines
                else [
                    (
                        item.product_id,
                        snapshot.price_cents,
                        1,
                        delivery.product_terms.get(item.product_id),
                    )
                ]
            )
            for product_id, unit_price, quantity, terms in purchases:
                basket[(product_id, unit_price)] += quantity
                purchase_units += quantity
                if rule.subtotal_basis == "reference":
                    if terms is None or terms.reference_price_cents is None:
                        raise ValueError("delivery reference price is unknown")
                    if terms.reference_price_cents < unit_price:
                        raise ValueError("delivery reference price is below the purchase price")
                    if rule.regular_price_only and terms.reference_price_cents != unit_price:
                        raise ValueError("delivery tariff excludes discounted purchases")
                    tariff_subtotal += quantity * terms.reference_price_cents
                if rule.product_surcharges:
                    if terms is None or terms.surcharge_cents is None:
                        raise ValueError("product delivery surcharge is unknown")
                    surcharge += quantity * terms.surcharge_cents
                if rule.limits is not None:
                    if terms is None or not terms.packages:
                        raise ValueError("complete packaging data is required for delivery limits")
                    packages.extend(
                        package.model_copy(update={"quantity": quantity * package.quantity})
                        for package in terms.packages
                    )
        if rule.exact_basket is not None:
            expected = {
                (line.product_id, line.unit_price_cents): line.quantity
                for line in rule.exact_basket
            }
            split_retailer = any(
                other != rule_id and delivery.rules[other].retailer_id == rule.retailer_id
                for other in groups
            )
            if basket != expected or split_retailer:
                raise ValueError("Selection differs from the exact quoted retailer basket.")
        _check_package_limits(rule, packages)
        if rule.subtotal_bands:
            band = next(
                (
                    b
                    for b in rule.subtotal_bands
                    if b.min_subtotal_cents <= tariff_subtotal
                    and (b.max_subtotal_cents is None or tariff_subtotal < b.max_subtotal_cents)
                ),
                None,
            )
            if band is None:
                raise ValueError("order value has no validated delivery price band")
            fee = band.fee_cents
        else:
            assert rule.fee_cents is not None
            fee = rule.fee_cents * (purchase_units if rule.mode == "per_item" else 1)
        if (
            rule.free_at_subtotal_cents is not None
            and tariff_subtotal >= rule.free_at_subtotal_cents
        ):
            fee = 0
        # Destination extras apply once per order, in addition to per-unit product extras.
        # A free base fee does not silently waive either sourced surcharge.
        fee += surcharge
        orders.append(
            DeliveryOrder(
                rule_id=rule_id,
                retailer_id=rule.retailer_id,
                item_ids=sorted(i.id for i in items),
                subtotal_cents=subtotal,
                fee_cents=fee,
                tariff_subtotal_cents=tariff_subtotal
                if rule.subtotal_basis == "reference"
                else None,
                surcharge_cents=surcharge,
            )
        )
    return DeliverySummary(postal_code=delivery.postal_code, orders=orders)


def _check_package_limits(rule: DeliveryRule, packages: list[DeliveryPackage]) -> None:
    limits = rule.limits
    if limits is None:
        return
    total_weight = total_volume = 0
    for package in packages:
        dimensions = sorted((package.w_cm, package.d_cm, package.h_cm))
        volume = package.w_cm * package.d_cm * package.h_cm
        comparisons = (
            (package.weight_g, limits.max_package_weight_g),
            (volume, limits.max_package_volume_cm3),
            (dimensions[-1], limits.max_package_length_cm),
        )
        if any(maximum is not None and value > maximum for value, maximum in comparisons):
            raise DeliveryConstraintError("A package exceeds the validated delivery limits.")
        if limits.max_package_dimensions_cm is not None and any(
            value > maximum
            for value, maximum in zip(
                dimensions, sorted(limits.max_package_dimensions_cm), strict=True
            )
        ):
            raise DeliveryConstraintError("A package exceeds the validated dimension limits.")
        total_weight += package.weight_g * package.quantity
        total_volume += volume * package.quantity
    if limits.max_order_weight_g is not None and total_weight > limits.max_order_weight_g:
        raise DeliveryConstraintError("The order exceeds the validated delivery weight limit.")
    if limits.max_order_volume_cm3 is not None and total_volume > limits.max_order_volume_cm3:
        raise DeliveryConstraintError("The order exceeds the validated delivery volume limit.")
