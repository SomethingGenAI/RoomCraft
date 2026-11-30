"""Compile an indivisible usable furniture assembly from reviewed source purchases.

Recipes are catalogue data, not agent arguments. The parent approval covers every part,
quantity, source observation, compatibility statement and final envelope. No general-purpose
assembly/compatibility solver or inferred mattress-support height is introduced here.
"""

from datetime import datetime

from roomcraft_schema.catalogue import (
    AssemblyEvidence,
    CataloguePolicy,
    CatalogueProduct,
    DimensionsEvidence,
    EligibilityIssue,
    Evidence,
)
from roomcraft_schema.commerce import (
    DeliveryProductTerms,
    DeliveryRule,
    FulfilmentMode,
    PurchaseLine,
)

from .catalogue import _ceil, _commercial_facts, _delivery_terms, _issue, centimetres


def assembly_sources(assembly: AssemblyEvidence) -> list[Evidence]:
    """Return all source observations for the parent's date/review checks."""
    sources = [assembly.dimensions.evidence, *assembly.compatibility_evidence]
    for part in assembly.parts:
        sources.extend(
            (
                part.identity_evidence,
                part.dimensions.evidence,
                part.price.evidence,
                part.availability.evidence,
                *part.use_evidence,
            )
        )
        if part.fulfilment is not None:
            terms = part.fulfilment
            sources.extend(p.evidence for p in (terms.reference_price, terms.surcharge) if p)
            for package in terms.packages:
                sources.extend((package.evidence, package.dimensions.evidence))
    return sources


def compile_assembly(
    product: CatalogueProduct,
    policy: CataloguePolicy,
    postal_code: str,
    as_of: datetime,
    base_dimensions: tuple[int, int, int],
    base_price_cents: int,
    rule: DeliveryRule | None,
    base_terms: DeliveryProductTerms | None,
    issues: list[EligibilityIssue],
    *,
    delivery_rule_id: str | None,
    fulfilment_mode: FulfilmentMode = "delivery",
) -> tuple[tuple[int, int, int], list[PurchaseLine]]:
    """Normalize all purchases and the complete envelope, retaining every rejection."""
    assembly = product.assembly
    assert assembly is not None and product.price is not None
    part_ids = [part.product_id for part in assembly.parts]
    if sorted(product.required_component_ids) != sorted(part_ids):
        issues.append(
            _issue(
                "components",
                "INCOMPLETE_PRODUCT",
                "Assembly must include each declared required component exactly once.",
            )
        )
    dimensions = _dimensions(assembly.dimensions, "assembly.dimensions", issues)
    if any(final < base for final, base in zip(dimensions, base_dimensions, strict=True)):
        issues.append(
            _issue(
                "assembly.dimensions",
                "INVALID_VALUE",
                "Complete assembly cannot be smaller than its base product.",
            )
        )
    lines = [
        PurchaseLine(
            product_id=product.id,
            title=product.title,
            product_url=product.product_url,
            quantity=1,
            unit_price_cents=base_price_cents,
            price_checked_at=product.price.evidence.observed_at.date(),
            delivery_terms=base_terms,
        )
    ]
    for part in assembly.parts:
        local: list[EligibilityIssue] = []
        if part.product_id == product.id or (part.retailer_id, part.variant_id) == (
            product.retailer_id,
            product.variant_id,
        ):
            local.append(
                _issue("identity", "INVALID_VALUE", "Base product cannot buy itself again.")
            )
        part_rules = part.delivery_rule_ids or (
            [part.delivery_rule_id] if part.delivery_rule_id is not None else []
        )
        if fulfilment_mode == "delivery" and not part_rules:
            local.append(
                _issue(
                    "delivery_rule_id",
                    "MISSING",
                    "A component requires its own known delivery service reference.",
                )
            )
        if part.retailer_id != product.retailer_id or (
            fulfilment_mode == "delivery" and part_rules and delivery_rule_id not in part_rules
        ):
            local.append(
                _issue(
                    "delivery",
                    "UNSUPPORTED",
                    "Assembly purchases must share one validated retailer/service group.",
                )
            )
        part_dimensions = _dimensions(part.dimensions, "dimensions", local)
        # Necessary bounds only. Source review must establish actual compatibility/assembly.
        if part_dimensions[2] > dimensions[2] or any(
            value > bound
            for value, bound in zip(
                sorted(part_dimensions[:2]), sorted(dimensions[:2]), strict=True
            )
        ):
            local.append(
                _issue(
                    "dimensions",
                    "INVALID_VALUE",
                    "A component exceeds the reviewed assembly envelope.",
                )
            )
        price = _commercial_facts(
            part, policy, postal_code, as_of, local, fulfilment_mode=fulfilment_mode
        )
        terms = _delivery_terms(part, rule, policy, local, as_of) if rule is not None else None
        issues.extend(
            EligibilityIssue(
                field=f"assembly.{part.product_id}.{issue.field}",
                code=issue.code,
                detail=issue.detail,
            )
            for issue in local
        )
        if price is not None and not local:
            lines.append(
                PurchaseLine(
                    product_id=part.product_id,
                    title=part.title,
                    product_url=part.product_url,
                    quantity=part.quantity,
                    unit_price_cents=price,
                    price_checked_at=part.price.evidence.observed_at.date(),
                    delivery_terms=terms,
                )
            )
    return dimensions, lines


def _dimensions(
    data: DimensionsEvidence,
    field: str,
    issues: list[EligibilityIssue],
) -> tuple[int, int, int]:
    dimensions = tuple(_ceil(centimetres(v)) for v in (data.width, data.depth, data.height))
    if data.kind != "assembled":
        issues.append(_issue(field, "UNSUPPORTED", "Packaging cannot establish assembly fit."))
    if min(dimensions) <= 0:
        issues.append(_issue(field, "INVALID_VALUE", "Assembled dimensions must be positive."))
    return dimensions
