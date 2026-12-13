"""Evidence-aware catalogue intake. No networking, model calls or implied approvals."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import UTC, datetime, timedelta
from fractions import Fraction
from pathlib import Path

from pydantic import BaseModel

from roomcraft_schema.catalogue import (
    AssemblyPart,
    BedAccessProfile,
    CatalogueDelivery,
    CatalogueFile,
    CataloguePolicy,
    CatalogueProduct,
    CatalogueQuoteOptions,
    CatalogueValidation,
    DerivedClearance,
    EligibilityIssue,
    Evidence,
    ProductAssessment,
    SourceLength,
)
from roomcraft_schema.commerce import (
    DeliveryContext,
    DeliveryPackage,
    DeliveryProductTerms,
    DeliveryRule,
    FulfilmentMode,
)
from roomcraft_schema.installation import WallAnchoring
from roomcraft_schema.plan import ProductSnapshot


def review_hash(record: BaseModel) -> str:
    """Hash reviewable content; this computes no approval and authenticates no reviewer."""
    raw = record.model_dump(mode="json", exclude={"approval"})
    if isinstance(record, CatalogueProduct):
        _omit_unspecified_additions(raw)
    if isinstance(record, CatalogueDelivery):
        _omit_unspecified_tariff_fields(raw)
    if isinstance(record, CataloguePolicy):
        _omit_unspecified_policy_fields(raw)
    return _hash(raw)


def centimetres(length: SourceLength) -> Fraction:
    """Convert explicit source units exactly, retaining the source value in the record."""
    length = SourceLength.model_validate(length.model_dump())
    return Fraction(length.value) * {"mm": Fraction(1, 10), "cm": 1, "m": 100}[length.unit]


def catalogue_snapshot_id(catalogue: CatalogueFile) -> str:
    """Bind catalogue consumers to the exact facts, policy and review assertions."""
    raw = catalogue.model_dump(mode="json")
    for product in raw["products"]:
        _omit_unspecified_additions(product)
    for tariff in raw["delivery_rules"]:
        _omit_unspecified_tariff_fields(tariff)
    _omit_unspecified_policy_fields(raw["policy"])
    return _hash(raw)


def _omit_unspecified_policy_fields(policy: dict[str, object]) -> None:
    if not policy.get("allowed_bed_access_profiles"):
        policy.pop("allowed_bed_access_profiles", None)
    for rule in policy.get("heuristics", {}).values():
        if rule.get("minimum_cm") == 0:
            rule.pop("minimum_cm", None)
        if rule.get("allowance_cm") is None:
            rule.pop("allowance_cm", None)


def _omit_unspecified_additions(product: dict[str, object]) -> None:
    if product.get("configuration_note") is None:
        product.pop("configuration_note", None)
    # Bounds were added after immutable catalogue storage. An absent bound and explicit null
    # have the same meaning; preserve old review/snapshot hashes when neither was supplied.
    if not product.get("allowed_bed_access_profiles"):
        product.pop("allowed_bed_access_profiles", None)
    if not product.get("delivery_rule_ids"):
        product.pop("delivery_rule_ids", None)
    assembly = product.get("assembly")
    if isinstance(assembly, dict):
        for part in assembly["parts"]:
            if not part.get("delivery_rule_ids"):
                part.pop("delivery_rule_ids", None)
    price = product.get("price")
    if isinstance(price, dict):
        for key in ("valid_from", "valid_until"):
            if price.get(key) is None:
                price.pop(key, None)
    # Historical snapshots remain readable, but the current eligibility rules below require
    # a sourced installation review. Reading history must not silently grandfather eligibility.
    if product.get("installation") is None:
        product.pop("installation", None)
    if not product.get("use_evidence"):
        product.pop("use_evidence", None)
    if product.get("fulfilment") is None:
        product.pop("fulfilment", None)
    if product.get("assembly") is None:
        product.pop("assembly", None)
    if product.get("wall_anchoring") is None:
        product.pop("wall_anchoring", None)
    clearance = product.get("clearance")
    if isinstance(clearance, dict) and not clearance.get("side_heuristic_ids"):
        clearance.pop("side_heuristic_ids", None)


def _omit_unspecified_tariff_fields(tariff: dict[str, object]) -> None:
    rule = tariff.get("rule")
    if not isinstance(rule, dict):
        return
    for key, default in (
        ("subtotal_bands", []),
        ("subtotal_basis", "purchase"),
        ("product_surcharges", False),
        ("limits", None),
        ("exact_basket", None),
        ("country_scope", None),
        ("postal_code_surcharges", {}),
    ):
        if rule.get(key) == default:
            rule.pop(key, None)


def validate_catalogue(
    catalogue: CatalogueFile,
    *,
    postal_code: str,
    as_of: datetime,
    bed_access_profile: BedAccessProfile = "catalogue_default",
    fulfilment_mode: FulfilmentMode = "delivery",
    pickup_store_id: str | None = None,
    include_catalogue_use_clearance: bool = True,
) -> CatalogueValidation:
    """Release only eligible snapshots at an explicit instant and delivery destination.

    The caller controls the review/import boundary; agent arguments must never supply
    this file or approvals. Existing plan snapshots are immutable when new data arrives.
    """
    if as_of.tzinfo is None or as_of.utcoffset() is None:
        raise ValueError("catalogue validation requires an aware timestamp")
    if bed_access_profile not in ("catalogue_default", "single_left", "single_right"):
        raise ValueError("unknown bed access profile")
    catalogue = CatalogueFile.model_validate(catalogue.model_dump())
    delivery = DeliveryContext(
        postal_code=postal_code,
        rules={},
        product_rule_ids={},
        fulfilment_mode=fulfilment_mode,
        pickup_store_id=pickup_store_id,
    )
    policy = catalogue.policy
    policy_issues = _review(policy, "policy", as_of)
    rules = {r.id: r for r in catalogue.delivery_rules}
    assessments = []
    options = CatalogueQuoteOptions(rules={}, product_rule_ids={})
    for product in catalogue.products:
        if fulfilment_mode == "self_transport":
            assessment, _ = _assess_product(
                product,
                policy,
                policy_issues,
                rules,
                None,
                postal_code,
                as_of,
                option_mode=False,
                bed_access_profile=bed_access_profile,
                fulfilment_mode=fulfilment_mode,
            )
            assessments.append(assessment)
            continue
        if not product.delivery_rule_ids:
            assessment, terms = _assess_product(
                product,
                policy,
                policy_issues,
                rules,
                product.delivery_rule_id,
                postal_code,
                as_of,
                option_mode=False,
                bed_access_profile=bed_access_profile,
            )
            assessments.append(assessment)
            if assessment.eligible:
                tariff = rules[product.delivery_rule_id]
                delivery.rules[tariff.id] = tariff.rule
                delivery.product_rule_ids[product.id] = tariff.id
                if terms is not None and not assessment.snapshot.purchase_lines:
                    delivery.product_terms[product.id] = terms
            continue
        accepted = None
        rejected = {}
        for rule_id in product.delivery_rule_ids:
            assessment, _ = _assess_product(
                product,
                policy,
                policy_issues,
                rules,
                rule_id,
                postal_code,
                as_of,
                option_mode=True,
                bed_access_profile=bed_access_profile,
            )
            if not assessment.eligible:
                rejected[rule_id] = assessment.issues
                continue
            accepted = assessment
            options.rules[rule_id] = rules[rule_id].rule
            options.product_rule_ids.setdefault(product.id, []).append(rule_id)
        if rejected:
            options.rejected[product.id] = rejected
        # Failed alternatives remain diagnostic data, not blockers for a usable option.
        assessments.append(accepted if accepted is not None else assessment)
    if not include_catalogue_use_clearance:
        for product, assessment in zip(catalogue.products, assessments, strict=True):
            if assessment.snapshot is not None and assessment.clearance is not None:
                assessment.snapshot = _operating_snapshot(
                    product, assessment.snapshot, assessment.clearance
                )
    return CatalogueValidation(
        snapshot_id=catalogue_snapshot_id(catalogue),
        validated_at=as_of,
        assessments=assessments,
        delivery=delivery,
        quote_options=options
        if fulfilment_mode == "delivery" and any(p.delivery_rule_ids for p in catalogue.products)
        else None,
        bed_access_profile=bed_access_profile,
    )


def _operating_snapshot(
    product: CatalogueProduct, snapshot: ProductSnapshot, clearance: DerivedClearance
) -> ProductSnapshot:
    """Keep approved measurements and mechanism geometry. Drop generic human-use allowances."""
    data = product.clearance
    assert data is not None
    front = clearance.front_cm
    if data.method in {"depth_ratio", "fixed_allowance"}:
        front = 0
    elif data.method == "motion_with_allowance":
        assert data.extent is not None
        front = _ceil(centimetres(data.extent))
    return snapshot.model_copy(
        update={
            "front_clearance_cm": front,
            "left_clearance_cm": data.other_sides_cm.get("left", 0),
            "back_clearance_cm": data.other_sides_cm.get("back", 0),
            "right_clearance_cm": data.other_sides_cm.get("right", 0),
        }
    )


def _assess_product(
    product: CatalogueProduct,
    policy: CataloguePolicy,
    policy_issues: list[EligibilityIssue],
    rules: dict[str, CatalogueDelivery],
    delivery_rule_id: str | None,
    postal_code: str,
    as_of: datetime,
    *,
    option_mode: bool,
    bed_access_profile: BedAccessProfile = "catalogue_default",
    fulfilment_mode: FulfilmentMode = "delivery",
) -> tuple[ProductAssessment, DeliveryProductTerms | None]:
    """Assess the original approved record against one explicitly declared quote."""
    issues = policy_issues + _review(product, "product", as_of)
    sources = [
        s
        for s in (
            product.identity_evidence,
            product.access_evidence,
            product.dimensions.evidence if product.dimensions else None,
            product.price.evidence if product.price else None,
            product.availability.evidence if product.availability else None,
            product.clearance.evidence if product.clearance else None,
        )
        if s is not None
    ]
    sources.extend(product.use_evidence)
    if product.assembly is not None:
        from .catalogue_assembly import assembly_sources

        sources.extend(assembly_sources(product.assembly))
    if product.wall_anchoring is not None:
        sources.append(product.wall_anchoring.evidence)
    if product.fulfilment is not None:
        fulfilment = product.fulfilment
        sources.extend(
            p.evidence for p in (fulfilment.reference_price, fulfilment.surcharge) if p is not None
        )
        for package in fulfilment.packages:
            sources.extend((package.evidence, package.dimensions.evidence))
    for source in sources:
        issues.extend(_source(source, "evidence", as_of))
        if product.approval is not None and product.approval.reviewed_at < source.observed_at:
            issues.append(
                _issue("product", "REVIEW_OUTDATED", "Review predates source observation.")
            )
    for field in (
        "identity_evidence",
        "category",
        "image_url",
        "dimensions",
        "price",
        "availability",
        "clearance",
        "access_evidence",
    ):
        if getattr(product, field) is None and (
            field != "availability" or fulfilment_mode == "delivery"
        ):
            issues.append(_issue(field, "MISSING", "Required catalogue evidence is missing."))
    if not product.style_tags or not set(product.style_tags).issubset(policy.style_tags):
        issues.append(
            _issue("style_tags", "UNSUPPORTED", "Style tags must use the agreed vocabulary.")
        )
    if not product.access_sides or len(set(product.access_sides)) != len(product.access_sides):
        issues.append(
            _issue("access_sides", "MISSING", "Explicit unique access sides are required.")
        )
    if product.complete_for_use is not True or (
        product.required_component_ids and product.assembly is None
    ):
        issues.append(
            _issue(
                "components",
                "INCOMPLETE_PRODUCT",
                "Required components must be included and costed.",
            )
        )
    if not product.use_evidence:
        issues.append(
            _issue("use_evidence", "MISSING", "Component and installation evidence is required.")
        )
    if product.installation is None:
        issues.append(_issue("installation", "MISSING", "Installation review is required."))
    elif product.installation not in ("freestanding", "wall_anchored"):
        issues.append(
            _issue(
                "installation",
                "UNSUPPORTED",
                "Elevated wall mounting and other installation types are unsupported.",
            )
        )
    anchoring = _derive_anchoring(product, issues)
    dimensions = None
    if product.dimensions is not None:
        dims = product.dimensions
        if dims.kind != "assembled":
            issues.append(
                _issue("dimensions", "UNSUPPORTED", "Packaging dimensions cannot establish fit.")
            )
        dimensions = tuple(_ceil(centimetres(v)) for v in (dims.width, dims.depth, dims.height))
        if min(dimensions) <= 0:
            issues.append(
                _issue("dimensions", "INVALID_VALUE", "Assembled dimensions must be positive.")
            )
    price_cents = _commercial_facts(
        product, policy, postal_code, as_of, issues, fulfilment_mode=fulfilment_mode
    )
    clearance = _derive_clearance(product, policy, issues)
    tariff = rules.get(delivery_rule_id)
    terms = None
    if delivery_rule_id is None and fulfilment_mode == "delivery":
        issues.append(
            _issue("delivery_rule_id", "MISSING", "Required catalogue evidence is missing.")
        )
    if fulfilment_mode == "delivery" and (tariff is None or tariff.rule is None):
        issues.append(
            _issue("delivery", "MISSING", "A supported, sourced delivery rule is required.")
        )
    elif fulfilment_mode == "delivery":
        assert tariff is not None and tariff.rule is not None
        issues.extend(_review(tariff, "delivery", as_of))
        issues.extend(_source(tariff.evidence, "delivery", as_of, policy.max_delivery_age_hours))
        if (
            tariff.approval is not None
            and tariff.approval.reviewed_at < tariff.evidence.observed_at
        ):
            issues.append(
                _issue("delivery", "REVIEW_OUTDATED", "Delivery review predates the observation.")
            )
        if tariff.rule.retailer_id != product.retailer_id:
            issues.append(
                _issue("delivery", "INVALID_VALUE", "Tariff belongs to a different retailer.")
            )
        if tariff.rule.country_scope != "DE" and postal_code not in tariff.rule.postal_codes:
            issues.append(
                _issue("delivery", "DESTINATION", "Tariff does not cover the destination.")
            )
        if option_mode and (tariff.rule.exact_basket is None or tariff.rule.limits is not None):
            issues.append(
                _issue(
                    "delivery",
                    "UNSUPPORTED",
                    "Quote options require exact flat quotes without package terms.",
                )
            )
        terms = _delivery_terms(product, tariff.rule, policy, issues, as_of)
    purchase_lines = []
    if product.assembly is not None and dimensions is not None and price_cents is not None:
        from .catalogue_assembly import compile_assembly

        dimensions, purchase_lines = compile_assembly(
            product,
            policy,
            postal_code,
            as_of,
            dimensions,
            price_cents,
            tariff.rule if tariff is not None else None,
            terms,
            issues,
            delivery_rule_id=delivery_rule_id,
            fulfilment_mode=fulfilment_mode,
        )
        if purchase_lines:
            price_cents = sum(line.quantity * line.unit_price_cents for line in purchase_lines)
    if option_mode and tariff is not None and tariff.rule is not None and price_cents is not None:
        expected = {
            (line.product_id, line.unit_price_cents): line.quantity
            for line in tariff.rule.exact_basket or []
        }
        purchases = (
            [(line.product_id, line.unit_price_cents, line.quantity) for line in purchase_lines]
            if purchase_lines
            else [(product.id, price_cents, 1)]
        )
        if any(expected.get((sku, price), 0) < quantity for sku, price, quantity in purchases):
            issues.append(
                _issue(
                    "delivery",
                    "INVALID_VALUE",
                    "Quote omits current purchased SKU quantities or unit prices.",
                )
            )
    access_sides = product.access_sides
    if not issues and product.category == "bed" and bed_access_profile != "catalogue_default":
        from .catalogue_profiles import apply_bed_access_profile

        assert clearance is not None
        clearance, access_sides, profile_issue = apply_bed_access_profile(
            product, policy, clearance, bed_access_profile
        )
        if profile_issue is not None:
            issues.append(profile_issue)
    snapshot = None
    if not issues:
        assert dimensions is not None and price_cents is not None and clearance is not None
        assert product.price is not None
        snapshot = ProductSnapshot(
            w_cm=dimensions[0],
            d_cm=dimensions[1],
            height_cm=dimensions[2],
            wall_anchoring=anchoring,
            front_clearance_cm=clearance.front_cm,
            left_clearance_cm=clearance.other_sides_cm["left"],
            back_clearance_cm=clearance.other_sides_cm["back"],
            right_clearance_cm=clearance.other_sides_cm["right"],
            price_cents=price_cents,
            delivery_fee_cents=0,
            delivery_mode="order",
            price_checked_at=min(line.price_checked_at for line in purchase_lines)
            if purchase_lines
            else product.price.evidence.observed_at.date(),
            purchase_lines=purchase_lines,
        )
    return ProductAssessment(
        product_id=product.id,
        eligible=not issues,
        issues=issues,
        clearance=clearance,
        snapshot=snapshot,
        access_sides=access_sides,
    ), terms


def _commercial_facts(
    product: CatalogueProduct | AssemblyPart,
    policy: CataloguePolicy,
    postal_code: str,
    as_of: datetime,
    issues: list[EligibilityIssue],
    *,
    fulfilment_mode: FulfilmentMode = "delivery",
) -> int | None:
    """Validate purchase facts for a furniture SKU or one required assembly part."""
    price_cents = None
    if product.price is not None:
        price = product.price
        amount = Fraction(price.amount) * 100
        if price.currency != "EUR" or amount.denominator != 1:
            issues.append(_issue("price", "UNSUPPORTED", "Price must be EUR in exact whole cents."))
        else:
            price_cents = int(amount)
        issues.extend(_source(price.evidence, "price", as_of, policy.max_price_age_hours))
        if price.valid_from is not None and as_of < price.valid_from:
            issues.append(_issue("price", "FUTURE_EVIDENCE", "Sourced price is not valid yet."))
        if price.valid_until is not None and as_of >= price.valid_until:
            issues.append(_issue("price", "STALE", "Sourced price validity has ended."))
    if fulfilment_mode == "delivery" and product.availability is not None:
        availability = product.availability
        if availability.state != "available":
            issues.append(
                _issue("availability", "UNAVAILABLE", "Availability is unknown or unavailable.")
            )
        if postal_code not in availability.postal_codes:
            issues.append(
                _issue(
                    "availability",
                    "DESTINATION",
                    "Availability is not confirmed for the destination.",
                )
            )
        issues.extend(
            _source(availability.evidence, "availability", as_of, policy.max_availability_age_hours)
        )
    return price_cents


def _derive_anchoring(
    product: CatalogueProduct, issues: list[EligibilityIssue]
) -> WallAnchoring | None:
    data = product.wall_anchoring
    if product.installation != "wall_anchored":
        if data is not None:
            issues.append(
                _issue(
                    "installation", "INVALID_VALUE", "Anchoring facts conflict with classification."
                )
            )
        return None
    if data is None:
        issues.append(
            _issue("installation", "MISSING", "Sourced attachment side and wall gaps are required.")
        )
        return None
    minimum = _ceil(centimetres(data.min_gap))
    maximum = centimetres(data.max_gap).__floor__()
    if minimum > maximum:
        issues.append(
            _issue(
                "installation", "UNSUPPORTED", "No whole-centimetre gap satisfies source bounds."
            )
        )
        return None
    return WallAnchoring(
        side=data.side,
        min_gap_cm=minimum,
        max_gap_cm=maximum,
        clearance_above_cm=(
            _ceil(centimetres(data.clearance_above)) if data.clearance_above is not None else None
        ),
    )


def _delivery_terms(
    product: CatalogueProduct | AssemblyPart,
    rule: DeliveryRule,
    policy: CataloguePolicy,
    issues: list[EligibilityIssue],
    as_of: datetime,
) -> DeliveryProductTerms | None:
    if not (rule.subtotal_basis == "reference" or rule.product_surcharges or rule.limits):
        return None
    data = product.fulfilment
    if data is None:
        issues.append(
            _issue("fulfilment", "MISSING", "Conditional delivery requires sourced product terms.")
        )
        return None
    terms = DeliveryProductTerms()
    for field, required in (
        ("reference_price", rule.subtotal_basis == "reference"),
        ("surcharge", rule.product_surcharges),
    ):
        if not required:
            continue
        price = getattr(data, field)
        name = "fulfilment." + field
        if price is None:
            issues.append(_issue(name, "MISSING", "Delivery pricing evidence is required."))
            continue
        amount = Fraction(price.amount) * 100
        issues.extend(_source(price.evidence, name, as_of, policy.max_price_age_hours))
        if price.currency != "EUR" or amount.denominator != 1:
            issues.append(_issue(name, "UNSUPPORTED", "Delivery amount must be exact EUR cents."))
            continue
        if price.valid_from is not None and as_of < price.valid_from:
            issues.append(_issue(name, "FUTURE_EVIDENCE", "Delivery amount is not yet valid."))
        if price.valid_until is not None and as_of >= price.valid_until:
            issues.append(_issue(name, "STALE", "Delivery amount validity has ended."))
        if field == "reference_price":
            terms.reference_price_cents = int(amount)
            if (
                rule.regular_price_only
                and product.price is not None
                and Fraction(price.amount) != Fraction(product.price.amount)
            ):
                issues.append(
                    _issue(name, "UNSUPPORTED", "This tariff excludes discounted purchases.")
                )
            if product.price is not None and Fraction(price.amount) < Fraction(
                product.price.amount
            ):
                issues.append(
                    _issue(name, "INVALID_VALUE", "Reference price is below the purchase price.")
                )
        else:
            terms.surcharge_cents = int(amount)
    if rule.limits is not None:
        if not data.packages_complete or not data.packages:
            issues.append(
                _issue(
                    "fulfilment.packages",
                    "MISSING",
                    "All packages per sellable unit must be confirmed.",
                )
            )
        for package in data.packages:
            dimensions = package.dimensions
            if dimensions.kind != "packaging":
                issues.append(
                    _issue(
                        "fulfilment.packages",
                        "UNSUPPORTED",
                        "Assembled dimensions cannot establish package limits.",
                    )
                )
                continue
            lengths = [
                _ceil(centimetres(v))
                for v in (dimensions.width, dimensions.depth, dimensions.height)
            ]
            weight = _ceil(
                Fraction(package.weight.value) * (1000 if package.weight.unit == "kg" else 1)
            )
            if min(*lengths, weight) <= 0:
                issues.append(
                    _issue(
                        "fulfilment.packages",
                        "INVALID_VALUE",
                        "Package dimensions and mass must be positive.",
                    )
                )
                continue
            terms.packages.append(
                DeliveryPackage(
                    w_cm=lengths[0],
                    d_cm=lengths[1],
                    h_cm=lengths[2],
                    weight_g=weight,
                    quantity=package.quantity,
                )
            )
    return terms


def _derive_clearance(
    product: CatalogueProduct, policy: CataloguePolicy, issues: list[EligibilityIssue]
) -> DerivedClearance | None:
    data = product.clearance
    if data is None:
        return None
    side_values = dict(data.other_sides_cm)
    dimensions = product.assembly.dimensions if product.assembly is not None else product.dimensions
    for side, heuristic_id in data.side_heuristic_ids.items():
        rule = policy.heuristics.get(heuristic_id)
        if side in side_values:
            issues.append(
                _issue("clearance", "INVALID_VALUE", "A side cannot be measured and assumed.")
            )
        elif (
            rule is None
            or rule.method not in ("depth_ratio", "fixed_allowance")
            or product.category not in rule.categories
        ):
            issues.append(
                _issue("clearance", "UNREVIEWED", "No matching directional use policy exists.")
            )
        elif rule.method == "fixed_allowance":
            side_values[side] = rule.allowance_cm
        elif dimensions is not None:
            side_values[side] = _ceil(
                max(
                    centimetres(dimensions.depth) * Fraction(rule.numerator, rule.denominator),
                    Fraction(rule.minimum_cm),
                )
            )
    if set(side_values) != {"left", "back", "right"}:
        issues.append(
            _issue("clearance", "MISSING", "Other operational clearance sides are unknown.")
        )
    method = data.method
    assumed = method in (
        "equal_leaves",
        "depth_ratio",
        "fixed_allowance",
        "motion_with_allowance",
    ) or bool(data.side_heuristic_ids)
    extent = None
    if method in ("measured", "door_leaf"):
        if data.extent is not None:
            extent = centimetres(data.extent)
            if method == "door_leaf" and extent <= 0:
                extent = None
    elif method == "motion_with_allowance":
        rule = policy.heuristics.get(data.heuristic_id)
        if (
            rule is None
            or rule.method != "fixed_allowance"
            or product.category not in rule.categories
        ):
            issues.append(
                _issue("clearance", "UNREVIEWED", "No matching fixed human-use policy exists.")
            )
        elif type(rule.allowance_cm) is not int or rule.allowance_cm < 0:
            issues.append(
                _issue("clearance", "INVALID_VALUE", "Human-use allowance must be nonnegative.")
            )
        elif data.extent is not None:
            try:
                mechanical = centimetres(data.extent)
            except (TypeError, ValueError):
                issues.append(
                    _issue("clearance", "INVALID_VALUE", "Unsupported mechanical upper bound.")
                )
            else:
                # The source review establishes this bound; prose supplies no numeric fallback.
                extent = mechanical + rule.allowance_cm
    elif method == "no_motion":
        extent = Fraction(0)
        if data.extent is not None or data.heuristic_id is not None or data.leaf_count is not None:
            issues.append(
                _issue(
                    "clearance",
                    "INVALID_VALUE",
                    "No-motion evidence has conflicting mechanism fields.",
                )
            )
    else:
        rule = policy.heuristics.get(data.heuristic_id)
        if rule is None or rule.method != method or product.category not in rule.categories:
            issues.append(
                _issue(
                    "clearance",
                    "UNREVIEWED",
                    "No matching category heuristic is approved in the policy.",
                )
            )
        elif method == "fixed_allowance":
            extent = Fraction(rule.allowance_cm)
        elif dimensions is not None:
            if method == "equal_leaves" and data.equal_leaves_confirmed and data.leaf_count:
                extent = centimetres(dimensions.width) / data.leaf_count
            elif method == "depth_ratio":
                extent = max(
                    centimetres(dimensions.depth) * Fraction(rule.numerator, rule.denominator),
                    Fraction(rule.minimum_cm),
                )
    if extent is None:
        issues.append(
            _issue("clearance", "MISSING", "The derivation lacks required mechanism measurements.")
        )
        return None
    return DerivedClearance(
        front_cm=_ceil(extent),
        other_sides_cm=side_values,
        side_heuristic_ids=data.side_heuristic_ids,
        method=method,
        assumed=assumed,
        heuristic_id=data.heuristic_id,
        policy_id=policy.id,
        source_url=data.evidence.url,
    )


def _ceil(value: Fraction) -> int:
    return (value.numerator + value.denominator - 1) // value.denominator


def _hash(value: object) -> str:
    data = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return "sha256:" + hashlib.sha256(data.encode()).hexdigest()


def _issue(field: str, code: str, detail: str) -> EligibilityIssue:
    return EligibilityIssue(field=field, code=code, detail=detail)


def _review(
    record: CataloguePolicy | CatalogueProduct | CatalogueDelivery, field: str, as_of: datetime
) -> list[EligibilityIssue]:
    approval = record.approval
    if approval is None:
        return [_issue(field, "UNREVIEWED", "No recorded approval for these facts.")]
    if approval.content_hash != review_hash(record):
        return [_issue(field, "REVIEW_OUTDATED", "The record changed after approval.")]
    if approval.reviewed_at > as_of:
        return [_issue(field, "FUTURE_EVIDENCE", "Review timestamp is in the future.")]
    return []


def _source(
    evidence: Evidence, field: str, as_of: datetime, max_age_hours: int | None = None
) -> list[EligibilityIssue]:
    age = as_of - evidence.observed_at
    if age < timedelta(0):
        return [_issue(field, "FUTURE_EVIDENCE", "Observation timestamp is in the future.")]
    if max_age_hours is not None and age > timedelta(hours=max_age_hours):
        return [_issue(field, "STALE", "Observation exceeds the configured freshness limit.")]
    return []


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate a catalogue without importing or approving it."
    )
    parser.add_argument("file", type=Path)
    parser.add_argument("--postal-code", required=True)
    parser.add_argument(
        "--at", help="ISO timestamp for reproducible checks; default: current UTC time"
    )
    args = parser.parse_args()
    catalogue = CatalogueFile.model_validate_json(args.file.read_bytes())
    as_of = datetime.fromisoformat(args.at) if args.at else datetime.now(UTC)
    result = validate_catalogue(catalogue, postal_code=args.postal_code, as_of=as_of)
    print(result.model_dump_json(indent=2))
    return 0 if all(a.eligible for a in result.assessments) else 1


if __name__ == "__main__":
    raise SystemExit(main())
