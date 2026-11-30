"""Resolve approved exact-basket quote options for one trusted complete selection.

This is backend catalogue plumbing, not an agent tool. Call current catalogue validation
first and run quotation plus independent verification afterwards. Historical validation
objects do not establish current product/quote availability.
"""

from collections import defaultdict

from roomcraft_schema import CatalogueItem, Plan
from roomcraft_schema.catalogue import CatalogueValidation
from roomcraft_schema.commerce import DeliveryContext


def resolve_delivery(selection: Plan, validation: CatalogueValidation) -> DeliveryContext:
    """Choose complete matching retailer quotes; unknown combinations raise ValueError."""
    selection = Plan.model_validate(selection.model_dump())
    validation = CatalogueValidation.model_validate(validation.model_dump())
    if selection.catalogue_snapshot != validation.snapshot_id:
        raise ValueError("Selection does not match the validated catalogue snapshot.")
    eligible = {a.product_id: a.snapshot for a in validation.assessments if a.eligible}
    if validation.delivery.fulfilment_mode == "self_transport":
        for item in selection.items:
            if isinstance(item, CatalogueItem) and eligible.get(item.product_id) != item.snapshot:
                raise ValueError("Selected product has no identical currently eligible snapshot.")
        return validation.delivery.model_copy(deep=True)
    options = validation.quote_options
    rules = dict(validation.delivery.rules)
    if options is not None:
        for key, rule in options.rules.items():
            if key in rules and rules[key] != rule:
                raise ValueError("Conflicting validated delivery rule identities.")
            rules[key] = rule
    memberships: dict[str, set[str]] = {}
    retailers: dict[str, list[CatalogueItem]] = defaultdict(list)
    for item in selection.items:
        if not isinstance(item, CatalogueItem):
            continue
        if eligible.get(item.product_id) != item.snapshot:
            raise ValueError("Selected product has no identical currently eligible snapshot.")
        fixed = validation.delivery.product_rule_ids.get(item.product_id)
        ids = options.product_rule_ids.get(item.product_id, []) if options is not None else []
        if fixed is not None and ids:
            raise ValueError("Selected product has ambiguous delivery membership.")
        allowed = set(ids or ([fixed] if fixed is not None else []))
        if not allowed:
            raise ValueError("Selected product has no validated delivery option.")
        sellers = {rules[rule_id].retailer_id for rule_id in allowed}
        if len(sellers) != 1:
            raise ValueError("Product quote options disagree on the retailer.")
        memberships[item.product_id] = allowed
        retailers[sellers.pop()].append(item)
    # Preserve the complete legacy authority, including unused validated mappings/terms.
    # Existing reports bind that context; resolving a selection must not silently trim it.
    resolved = validation.delivery.model_copy(deep=True)
    for items in retailers.values():
        uses_options = options is not None and any(
            item.product_id in options.product_rule_ids for item in items
        )
        if uses_options:
            allowed = set.intersection(*(memberships[item.product_id] for item in items))
            basket: dict[tuple[str, int], int] = defaultdict(int)
            for item in items:
                snapshot = eligible[item.product_id]
                if snapshot.purchase_lines:
                    for line in snapshot.purchase_lines:
                        basket[(line.product_id, line.unit_price_cents)] += line.quantity
                else:
                    basket[(item.product_id, snapshot.price_cents)] += 1
            matching = [
                rules[rule_id]
                for rule_id in allowed
                if rules[rule_id].exact_basket is not None
                and rules[rule_id].limits is None
                and (
                    rules[rule_id].country_scope == "DE"
                    or resolved.postal_code in rules[rule_id].postal_codes
                )
                and basket
                == {
                    (line.product_id, line.unit_price_cents): line.quantity
                    for line in rules[rule_id].exact_basket
                }
            ]
            if not matching:
                raise ValueError("No approved quote matches the complete retailer basket.")
            chosen = min(matching, key=lambda rule: (rule.fee_cents, rule.id)).id
        for item in items:
            rule_id = chosen if uses_options else next(iter(memberships[item.product_id]))
            resolved.rules[rule_id] = rules[rule_id]
            resolved.product_rule_ids[item.product_id] = rule_id
            terms = validation.delivery.product_terms.get(item.product_id)
            if terms is not None:
                resolved.product_terms[item.product_id] = terms
    return DeliveryContext.model_validate(resolved.model_dump())
