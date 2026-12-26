"""Translate an accepted agent proposal into an unverified plan using trusted facts."""

from __future__ import annotations

from collections.abc import Collection, Sequence

from roomcraft_schema import CatalogueFile, CatalogueItem, OwnedRef, Plan, Preference
from roomcraft_schema.catalogue import CatalogueValidation

from .agent_tools import ProposeSelectionArgs, TurnState, TurnStateError
from .catalogue import catalogue_snapshot_id
from .intake.catalogue_terms import CATEGORY_TO_CATALOGUE


def check_product_exclusions(
    state: TurnState, product_ids: Collection[str], catalogue: CatalogueFile
) -> None:
    """Apply current explicit exclusions to a complete or retained selection."""
    if set(product_ids) & state.excluded_product_ids:
        raise ValueError("Agent selection contains a currently excluded product")
    if any(
        set(product.style_tags) & state.disliked_attribute_tags
        for product in catalogue.products
        if product.id in product_ids
    ):
        raise ValueError("Agent selection contains a currently disliked sourced attribute")


def required_products_for(
    state: TurnState, ranked_product_ids: Sequence[str], catalogue: CatalogueFile
) -> set[str]:
    """Require every current must-have, with credit only for confirmed retained owned items."""
    if state.unsupported_must_have_categories:
        raise ValueError("Unsupported must-haves remain unmet")
    categories = {product.id: product.category for product in catalogue.products}
    required = set()
    for must in sorted(state.must_have_categories):
        serves = set(CATEGORY_TO_CATALOGUE.get(must, (must,)))
        if serves & state.owned_categories:
            continue
        matches = [key for key in ranked_product_ids if categories.get(key) in serves]
        if not matches:
            raise ValueError("Agent selection omits a required furniture category")
        required.add(matches[0])
    return required


def must_have_minimum(
    state: TurnState, original: Plan, catalogue: CatalogueFile, validation: CatalogueValidation
) -> tuple[int, list[str]]:
    """Conservative lower bound after intake, excluding delivery.

    start_plan rebuilds the exact SKUs pinned or explicitly retained by the
    user from the validated catalogue. Count their prices once. They and
    confirmed owned categories can already satisfy a requirement. Leave
    unsupported categories to the existing selection checks.
    """
    eligible = {a.product_id: a.snapshot for a in validation.assessments if a.eligible}
    categories = {product.id: product.category for product in catalogue.products}
    kept = [item for item in original.items if isinstance(item, CatalogueItem)]
    covered = set(state.owned_categories) | {categories.get(item.product_id) for item in kept}
    cents = sum(item.snapshot.price_cents for item in kept)
    priced = []
    for must in sorted(state.must_have_categories):
        serves = set(CATEGORY_TO_CATALOGUE.get(must, (must,)))
        if serves & covered:
            continue
        prices = [
            eligible[product.id].price_cents
            for product in catalogue.products
            if product.category in serves
            and product.id in eligible
            and product.id not in state.excluded_product_ids
            and not set(product.style_tags) & state.disliked_attribute_tags
        ]
        if prices:
            cents += min(prices)
            # If future categories overlap, never charge for the same need twice.
            covered.update(serves)
            priced.append(must)
    return cents, priced


def selection_from_agent(
    state: TurnState,
    original: Plan,
    catalogue: CatalogueFile,
    validation: CatalogueValidation,
    *,
    budget_retry_slots: frozenset[str] = frozenset(),
) -> Plan:
    """Keep budget, owned pieces, pins and prior must-haves; insert current eligible snapshots.

    All inputs except the validated proposal/preferences belong to backend code. The caller
    revalidates the catalogue at the current time/destination immediately before this call,
    constructs the matching verification context and runs the existing solve/check/recovery.
    This function clears prior placements/delivery/verification; it does not accept a layout.
    """
    original = Plan.model_validate(original.model_dump())
    validation = CatalogueValidation.model_validate(validation.model_dump())
    trusted_pins = {
        item.product_id
        for item in original.items
        if isinstance(item, CatalogueItem) and item.pinned
    }
    if conflicts := sorted((trusted_pins | state.pinned_product_ids) & state.excluded_product_ids):
        raise TurnStateError("pin_pass_conflict", ids=tuple(conflicts))
    if state.selection is None or state.preferences is None:
        raise ValueError("Agent round has no complete selection and preferences")
    if state.unsupported_must_have_categories:
        raise ValueError("Unsupported must-haves remain unmet")
    proposal = ProposeSelectionArgs.model_validate(state.selection.model_dump())
    if (
        not original.catalogue_snapshot
        == validation.snapshot_id
        == catalogue_snapshot_id(catalogue)
    ):
        raise ValueError("Selection and current catalogue snapshots differ")
    ids = [item.product_id for item in proposal.items]
    check_product_exclusions(state, ids, catalogue)
    if len(ids) != len(set(ids)) or len({item.priority for item in proposal.items}) != len(ids):
        raise ValueError("Agent selection needs unique products and priorities")
    if not set(ids) <= state.seen_product_ids | state.pinned_product_ids:
        raise ValueError("Agent selection contains products it was not offered")
    previous = {item.product_id: item for item in original.items if isinstance(item, CatalogueItem)}
    protected = {key for key, item in previous.items() if item.pinned or item.role == "must_have"}
    missing = (protected | state.pinned_product_ids | state.retained_product_ids) - set(ids)
    if missing:
        # A required desk is a stable plan item. Only its never-accepted, agent-picked
        # SKU can change after a budget rejection. User choices are always exact.
        categories = {p.id: p.category for p in catalogue.products}
        approved = {a.product_id: a for a in validation.assessments if a.eligible}
        for key in sorted(missing):
            slot = previous.get(key)
            if (
                not slot
                or slot.id not in budget_retry_slots
                or slot.pinned
                or key in state.pinned_product_ids | state.retained_product_ids
                or key not in approved
                or not categories.get(key)
                or categories[key] == "bed"  # the frame footprint cannot confirm mattress size
            ):
                raise ValueError("Agent selection removes a pinned or must-have product")
            choices = [
                product_id
                for product_id in ids
                if product_id not in previous
                and categories.get(product_id) == categories[key]
                and product_id in approved
                and approved[product_id].access_sides == approved[key].access_sides
                and approved[product_id].snapshot.price_cents < slot.snapshot.price_cents
            ]
            if len(choices) != 1:
                raise ValueError("Agent selection removes a pinned or must-have product")
            # Keep the item ID for placement preferences and the independent checker.
            # The new snapshot, order quote and placements must be checked afresh.
            previous[choices[0]] = slot
    if not state.pinned_product_ids <= {key for key, item in previous.items() if item.pinned}:
        raise ValueError("Pinned products need matching trusted original plan items")
    owned_ids = {item.owned_item_id for item in original.items if isinstance(item, OwnedRef)}
    if not state.owned_item_ids <= owned_ids or (state.owned_categories and not owned_ids):
        raise ValueError("Original plan omits measured retained owned items")
    eligible = {a.product_id: a.snapshot for a in validation.assessments if a.eligible}
    if not set(ids) <= eligible.keys():
        raise ValueError("Agent selection has missing or currently ineligible products")
    ranked = sorted(proposal.items, key=lambda item: item.priority)
    required = {key for key, item in previous.items() if item.role == "must_have"}
    required.update(required_products_for(state, [item.product_id for item in ranked], catalogue))
    items = [item.model_copy(deep=True) for item in original.items if isinstance(item, OwnedRef)]
    for rank, proposed in enumerate(ranked):
        old = previous.get(proposed.product_id)
        items.append(
            CatalogueItem(
                id=old.id if old else proposed.product_id,
                source="catalogue",
                product_id=proposed.product_id,
                snapshot=eligible[proposed.product_id],
                # Same convention as the schema and the agent tool: 1 = most important,
                # the revision rule drops the highest number first.
                priority=rank + 1,
                role="must_have" if proposed.product_id in required else "optional",
                pinned=old.pinned if old else False,
            )
        )
    aliases = {item.product_id: item.id for item in items if isinstance(item, CatalogueItem)}
    aliases.update({item.owned_item_id: item.id for item in items if isinstance(item, OwnedRef)})
    preferences = [
        Preference(
            type=p.type,
            item=aliases.get(p.item, p.item),
            target=aliases.get(p.target, p.target) if p.target is not None else None,
            wall_side=p.wall_side,
            weight=p.weight,
        )
        for p in state.preferences
    ]
    data = original.model_dump(exclude={"placements", "delivery", "verification"})
    data.update(
        items=[item.model_dump() for item in items],
        preferences=[p.model_dump() for p in preferences],
    )
    return Plan.model_validate(data)
