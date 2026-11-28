"""Synthetic complete assemblies with real catalogue/solver/checker execution."""

from datetime import timedelta

import pytest
from catalogue_fixtures import NOW, OBSERVED, approve_record, source_length
from pydantic import ValidationError

from roomcraft_api.catalogue import catalogue_snapshot_id, review_hash, validate_catalogue
from roomcraft_api.embeddings import content_hash
from roomcraft_schema import Plan, ProductSnapshot, VerificationContext
from roomcraft_schema.catalogue import (
    AssemblyEvidence,
    AssemblyPart,
    CatalogueFile,
    FulfilmentEvidence,
    PackageEvidence,
    ProductAssessment,
    SourceMass,
)
from roomcraft_schema.commerce import DeliveryLimits, PurchaseIdentity
from roomcraft_solver.checker import verify_plan
from roomcraft_solver.costing import DeliveryConstraintError, quote_delivery
from roomcraft_solver.placement import solve_layout
from roomcraft_solver.recovery import solve_with_recovery


def make_assembly(catalogue: CatalogueFile) -> None:
    """Synthetic base plus two identical components; never retailer or human evidence."""
    base = catalogue.products[0]
    dimensions = base.dimensions.model_copy(deep=True)
    dimensions.width, dimensions.depth, dimensions.height = [
        source_length(v) for v in ("40", "30", "10")
    ]
    part = AssemblyPart(
        product_id="mattress",
        variant_id="component-variant",
        retailer_id=base.retailer_id,
        title="Synthetic assembly component",
        product_url="https://example.test/component",
        quantity=2,
        identity_evidence=base.identity_evidence.model_copy(deep=True),
        dimensions=dimensions,
        price=base.price.model_copy(deep=True),
        availability=base.availability.model_copy(deep=True),
        use_evidence=[base.identity_evidence.model_copy(deep=True)],
        delivery_rule_id=base.delivery_rule_id,
    )
    part.price.amount = "20.00"
    envelope = base.dimensions.model_copy(deep=True)
    envelope.height = source_length("100")
    base.required_component_ids = [part.product_id]
    base.assembly = AssemblyEvidence(
        configuration="Synthetic test configuration",
        dimensions=envelope,
        parts=[part],
        compatibility_evidence=[base.identity_evidence.model_copy(deep=True)],
    )
    base.image_sha256 = content_hash(b"synthetic-base")
    approve_record(base)


def result(catalogue: CatalogueFile) -> ProductAssessment:
    return validate_catalogue(catalogue, postal_code="80331", as_of=NOW).assessments[0]


def test_compilation_retains_exact_purchase_breakdown_and_complete_envelope(
    catalogue: CatalogueFile,
) -> None:
    make_assembly(catalogue)
    base = catalogue.products[0]
    before = catalogue.model_dump()
    assessed = result(catalogue)
    assert assessed.eligible, assessed.issues
    snapshot = assessed.snapshot
    assert snapshot.price_cents == 4999 + 2 * 2000
    assert (snapshot.w_cm, snapshot.d_cm, snapshot.height_cm) == (51, 40, 100)
    assert [(p.product_id, p.quantity, p.unit_price_cents) for p in snapshot.purchase_lines] == [
        (base.id, 1, 4999),
        ("mattress", 2, 2000),
    ]
    assert base.price.amount == "49.99" and base.dimensions.height.value == "75.2"
    assert catalogue.model_dump() == before


@pytest.mark.parametrize(
    "change",
    [
        "price",
        "quantity",
        "envelope",
        "compatibility",
        "part_dimensions",
        "shipping",
    ],
)
def test_every_component_fact_invalidates_parent_review(
    catalogue: CatalogueFile, change: str
) -> None:
    make_assembly(catalogue)
    assembly = catalogue.products[0].assembly
    part = assembly.parts[0]
    if change == "price":
        part.price.amount = "21"
    elif change == "quantity":
        part.quantity = 1
    elif change == "envelope":
        assembly.dimensions.height.value = "105"
    elif change == "compatibility":
        assembly.compatibility_evidence[0].excerpt += " changed"
    elif change == "part_dimensions":
        part.dimensions.height.value = "11"
    else:
        part.fulfilment = FulfilmentEvidence()
    assessed = result(catalogue)
    assert not assessed.eligible and assessed.snapshot is None
    assert "REVIEW_OUTDATED" in {i.code for i in assessed.issues}


@pytest.mark.parametrize(
    "change,code",
    [
        ("missing_part", "INCOMPLETE_PRODUCT"),
        ("extra_part", "INCOMPLETE_PRODUCT"),
        ("self_id", "INVALID_VALUE"),
        ("self_variant", "INVALID_VALUE"),
        ("retailer", "UNSUPPORTED"),
        ("service", "UNSUPPORTED"),
        ("frame_only_height", "INVALID_VALUE"),
        ("packaging", "UNSUPPORTED"),
        ("component_too_large", "INVALID_VALUE"),
        ("zero_height", "INVALID_VALUE"),
        ("expired", "STALE"),
        ("currency", "UNSUPPORTED"),
        ("destination", "DESTINATION"),
        ("stock", "UNAVAILABLE"),
        ("future_source", "FUTURE_EVIDENCE"),
        ("review_predates_source", "REVIEW_OUTDATED"),
    ],
)
def test_incomplete_or_unsupported_assembly_is_ineligible(
    catalogue: CatalogueFile,
    change: str,
    code: str,
) -> None:
    make_assembly(catalogue)
    base = catalogue.products[0]
    part = base.assembly.parts[0]
    if change == "missing_part":
        base.required_component_ids.append("slats")
    elif change == "extra_part":
        base.required_component_ids = []
    elif change == "self_id":
        part.product_id = base.id
        base.required_component_ids = [base.id]
    elif change == "self_variant":
        part.variant_id = base.variant_id
    elif change == "retailer":
        part.retailer_id = "other_shop"
    elif change == "service":
        part.delivery_rule_id = "other_service"
    elif change == "frame_only_height":
        base.assembly.dimensions.height.value = "70"
    elif change == "packaging":
        base.assembly.dimensions.kind = "packaging"
    elif change == "component_too_large":
        part.dimensions.width.value = "1000"
    elif change == "zero_height":
        part.dimensions.height.value = "0"
    elif change == "expired":
        part.price.valid_until = NOW
    elif change == "currency":
        part.price.currency = "USD"
    elif change == "destination":
        part.availability.postal_codes = []
    elif change == "stock":
        part.availability.state = "unknown"
    elif change == "future_source":
        part.use_evidence[0].observed_at = NOW + timedelta(seconds=1)
    else:
        base.assembly.compatibility_evidence[0].observed_at = NOW
    approve_record(base)
    assessed = result(catalogue)
    assert not assessed.eligible and assessed.snapshot is None
    assert code in {i.code for i in assessed.issues}


def test_all_component_dates_are_checked_and_oldest_price_date_is_shown(
    catalogue: CatalogueFile,
) -> None:
    make_assembly(catalogue)
    base = catalogue.products[0]
    part = base.assembly.parts[0]
    part.price.evidence.observed_at = OBSERVED - timedelta(hours=12)
    approve_record(base)
    assert result(catalogue).snapshot.price_checked_at == part.price.evidence.observed_at.date()
    part.price.evidence.observed_at = NOW - timedelta(hours=24, microseconds=1)
    approve_record(base)
    assert "STALE" in {i.code for i in result(catalogue).issues}


def test_snapshot_rejects_partial_prices_and_purchase_dates(catalogue: CatalogueFile) -> None:
    make_assembly(catalogue)
    raw = result(catalogue).snapshot.model_dump()
    raw["price_cents"] -= 1
    with pytest.raises(ValidationError, match="every purchased unit"):
        ProductSnapshot.model_validate(raw)
    raw["price_cents"] += 1
    raw["purchase_lines"][1]["price_checked_at"] -= timedelta(days=1)
    with pytest.raises(ValidationError, match="oldest"):
        ProductSnapshot.model_validate(raw)


def _scenario(catalogue: CatalogueFile):
    from test_alternatives import _setup

    return _setup(catalogue, keep_other=False)


@pytest.mark.parametrize("per_unit,expected_fee", [(False, 1000), (True, 3000)])
def test_solver_and_checker_use_complete_price_and_per_sku_shipping(
    catalogue: CatalogueFile,
    per_unit: bool,
    expected_fee: int,
) -> None:
    make_assembly(catalogue)
    tariff = catalogue.delivery_rules[0]
    tariff.rule.mode = "per_item" if per_unit else "per_order"
    approve_record(tariff)
    scenario = _scenario(catalogue)
    assert scenario.source.total_cents() == 8999 + expected_fee
    assert verify_plan(scenario.room, scenario.source, scenario.context).passed
    assert len(scenario.source.items) == 1
    assert len(scenario.source.items[0].snapshot.purchase_lines) == 2


def test_full_assembly_height_is_checked_beneath_ceiling(catalogue: CatalogueFile) -> None:
    make_assembly(catalogue)
    scenario = _scenario(catalogue)
    scenario.room.ceiling_height_cm = 99  # Base is only 76 cm, usable assembly is 100.
    report = verify_plan(scenario.room, scenario.source, scenario.context)
    assert any(v.code == "CEILING_TOO_LOW" and v.amount_cm == 1 for v in report.violations)
    assert (
        solve_layout(scenario.room, scenario.source, scenario.context, scenario.limits.solve).status
        == "infeasible"
    )
    scenario.room.ceiling_height_cm = 100
    assert verify_plan(scenario.room, scenario.source, scenario.context).passed


@pytest.mark.parametrize("optional", [False, True])
def test_recovery_never_removes_a_required_component_in_isolation(
    catalogue: CatalogueFile,
    optional: bool,
) -> None:
    make_assembly(catalogue)
    scenario = _scenario(catalogue)
    scenario.context.budget_cents = scenario.source.budget_cents = 9998
    scenario.source.verification = None
    if optional:
        scenario.source.items[0].role = "optional"
        scenario.context.required_item_ids = []
    outcome = solve_with_recovery(
        scenario.room, scenario.source, scenario.context, scenario.limits.solve
    )
    if optional:
        assert outcome.status == "verified"
        assert outcome.attempts[-1].result.plan.items == []
    else:
        assert outcome.attempts[-1].result.plan is None
        assert outcome.feedback.protected_item_ids == ["target"]
        assert outcome.feedback.removable_item_ids == []
    assert scenario.source.items[0].snapshot.price_cents == 8999
    assert scenario.source.items[0].snapshot.purchase_lines[1].quantity == 2


def _packages(catalogue: CatalogueFile) -> None:
    base = catalogue.products[0]
    for record, weight, quantity in ((base, "1000", 1), (base.assembly.parts[0], "750", 2)):
        dimensions = record.dimensions.model_copy(deep=True)
        dimensions.kind = "packaging"
        dimensions.width = dimensions.depth = dimensions.height = source_length("10")
        record.fulfilment = FulfilmentEvidence(
            packages_complete=True,
            packages=[
                PackageEvidence(
                    dimensions=dimensions,
                    weight=SourceMass(value=weight, unit="g"),
                    quantity=quantity,
                    evidence=record.identity_evidence.model_copy(deep=True),
                )
            ],
        )
    approve_record(base)


def test_shipping_counts_component_and_package_multiplicities(catalogue: CatalogueFile) -> None:
    make_assembly(catalogue)
    _packages(catalogue)
    tariff = catalogue.delivery_rules[0]
    tariff.rule.limits = DeliveryLimits(max_order_weight_g=4000, max_order_volume_cm3=5000)
    approve_record(tariff)
    scenario = _scenario(catalogue)
    assert verify_plan(scenario.room, scenario.source, scenario.context).passed
    scenario.context.delivery.rules["tariff"].limits.max_order_weight_g = 3999
    with pytest.raises(DeliveryConstraintError):
        quote_delivery(scenario.source, scenario.context)
    report = verify_plan(scenario.room, scenario.source, scenario.context)
    assert not report.passed and "DELIVERY_MISMATCH" in {i.code for i in report.input_issues}


def test_missing_component_shipping_facts_cannot_inherit_base_facts(
    catalogue: CatalogueFile,
) -> None:
    make_assembly(catalogue)
    _packages(catalogue)
    base = catalogue.products[0]
    base.assembly.parts[0].fulfilment = None
    tariff = catalogue.delivery_rules[0]
    tariff.rule.limits = DeliveryLimits(max_order_weight_g=4000)
    approve_record(tariff)
    approve_record(base)
    assessed = result(catalogue)
    assert not assessed.eligible
    assert any(
        i.field == "assembly.mattress.fulfilment" and i.code == "MISSING" for i in assessed.issues
    )


def test_reference_prices_surcharges_and_free_threshold_include_all_units(
    catalogue: CatalogueFile,
) -> None:
    make_assembly(catalogue)
    base = catalogue.products[0]
    for record, reference, surcharge in ((base, "60", "2"), (base.assembly.parts[0], "25", "1")):
        record.fulfilment = FulfilmentEvidence(
            reference_price=record.price.model_copy(deep=True),
            surcharge=record.price.model_copy(deep=True),
        )
        record.fulfilment.reference_price.amount = reference
        record.fulfilment.surcharge.amount = surcharge
    tariff = catalogue.delivery_rules[0]
    tariff.rule.subtotal_basis = "reference"
    tariff.rule.product_surcharges = True
    tariff.rule.free_at_subtotal_cents = 11000
    approve_record(base)
    approve_record(tariff)
    scenario = _scenario(catalogue)
    order = scenario.source.delivery.orders[0]
    assert (
        order.subtotal_cents,
        order.tariff_subtotal_cents,
        order.surcharge_cents,
        order.fee_cents,
    ) == (8999, 11000, 400, 400)
    assert verify_plan(scenario.room, scenario.source, scenario.context).total_cents == 9399


def test_forged_partial_component_selection_is_not_a_cheaper_plan(catalogue: CatalogueFile) -> None:
    make_assembly(catalogue)
    scenario = _scenario(catalogue)
    payload = scenario.source.model_dump(exclude={"verification"})
    payload["items"][0]["snapshot"]["purchase_lines"][1]["quantity"] = 1
    payload["items"][0]["snapshot"]["price_cents"] = 6999
    forged = Plan.model_validate(payload)
    report = verify_plan(scenario.room, forged, scenario.context)
    assert not report.passed and "PRODUCT_CHANGED" in {i.code for i in report.input_issues}


def test_base_identity_cannot_be_detached_from_its_purchase_list(catalogue: CatalogueFile) -> None:
    make_assembly(catalogue)
    scenario = _scenario(catalogue)
    payload = scenario.context.model_dump()
    payload["products"]["test_product"]["purchase_lines"][0]["product_id"] = "wrong"
    with pytest.raises(ValidationError, match="base product"):
        VerificationContext.model_validate(payload)


@pytest.mark.parametrize("part_price,cheaper", [("20", False), ("5", True)])
def test_cheaper_alternatives_compare_complete_assembly_cost(
    catalogue: CatalogueFile,
    part_price: str,
    cheaper: bool,
) -> None:
    original = catalogue.products[0].model_copy(deep=True)
    original.image_sha256 = content_hash(b"original")
    make_assembly(catalogue)
    candidate = catalogue.products[0]
    candidate.id = candidate.variant_id = "cheaper_frame"
    candidate.price.amount = "29.99"
    candidate.assembly.parts[0].price.amount = part_price
    for product in (original, candidate):
        approve_record(product)
    catalogue.products = [original, candidate]
    scenario = _scenario(catalogue)
    outcome = scenario.search()
    assert outcome.status == "complete"
    assert bool(outcome.alternatives) == cheaper
    if cheaper:
        offered = outcome.alternatives[0]
        snapshot = offered.result.plan.items[0].snapshot
        assert snapshot.price_cents == 3999 and len(snapshot.purchase_lines) == 2
        assert offered.delivered_savings_cents == 1000
    else:
        assert outcome.attempts[0].outcome == "not_cheaper"


@pytest.mark.parametrize("field,value", [("quantity", True), ("quantity", 0), ("quantity", 101)])
def test_assembly_counts_are_strict_and_bounded(
    catalogue: CatalogueFile,
    field: str,
    value: object,
) -> None:
    make_assembly(catalogue)
    raw = catalogue.model_dump()
    raw["products"][0]["assembly"]["parts"][0][field] = value
    with pytest.raises(ValidationError):
        CatalogueFile.model_validate(raw)


def test_repeated_part_requires_a_quantity_instead_of_aliases(catalogue: CatalogueFile) -> None:
    make_assembly(catalogue)
    raw = catalogue.model_dump()
    part = raw["products"][0]["assembly"]["parts"][0].copy()
    part["product_id"] = "same_variant_alias"
    raw["products"][0]["assembly"]["parts"].append(part)
    with pytest.raises(ValidationError, match="unique"):
        CatalogueFile.model_validate(raw)


@pytest.mark.parametrize("method,expected", [("equal_leaves", 40), ("depth_ratio", 150)])
def test_clearance_heuristics_use_complete_assembly_dimensions(
    catalogue: CatalogueFile,
    method: str,
    expected: int,
) -> None:
    make_assembly(catalogue)
    base = catalogue.products[0]
    base.assembly.dimensions.width = source_length("80")
    base.assembly.dimensions.depth = source_length("100")
    base.clearance.method = method
    base.clearance.extent = None
    base.clearance.heuristic_id = "equal" if method == "equal_leaves" else "depth"
    base.clearance.leaf_count = 2 if method == "equal_leaves" else None
    base.clearance.equal_leaves_confirmed = method == "equal_leaves"
    approve_record(base)
    assessed = result(catalogue)
    assert assessed.eligible and assessed.clearance.front_cm == expected


@pytest.mark.parametrize(
    "change,valid",
    [
        ("unchanged", True),
        ("price_only", True),
        ("sku", False),
        ("quantity", False),
        ("missing_original", False),
        ("stripped", False),
    ],
)
def test_pinned_assemblies_preserve_component_choices_across_refreshed_facts(
    catalogue: CatalogueFile,
    change: str,
    valid: bool,
) -> None:
    make_assembly(catalogue)
    scenario = _scenario(catalogue)
    selection, context = scenario.source, scenario.context
    selection.verification = None
    selection.items[0].pinned = True
    context.pinned_placements = [selection.placements[0].model_copy(deep=True)]
    context.pinned_product_ids = {"target": "test_product"}
    original = context.products["test_product"]
    context.pinned_assemblies = {
        "target": [
            PurchaseIdentity(product_id=p.product_id, quantity=p.quantity)
            for p in original.purchase_lines
        ]
    }
    refreshed = original.model_copy(deep=True)
    if change == "price_only":
        refreshed.purchase_lines[1].unit_price_cents += 100
    elif change == "sku":
        refreshed.purchase_lines[1].product_id = "different_mattress"
    elif change == "quantity":
        refreshed.purchase_lines[1].quantity += 1
    elif change == "missing_original":
        context.pinned_assemblies = {}
    elif change == "stripped":
        refreshed.purchase_lines = []
    refreshed.price_cents = sum(p.unit_price_cents * p.quantity for p in refreshed.purchase_lines)
    if not refreshed.purchase_lines:
        refreshed.price_cents = 4999
    context.products["test_product"] = refreshed
    selection.items[0].snapshot = refreshed.model_copy(deep=True)
    context.catalogue_snapshot = selection.catalogue_snapshot = "synthetic-refreshed"
    selection.delivery = quote_delivery(selection, context)
    report = verify_plan(scenario.room, selection, context)
    assert report.passed == valid, report
    if not valid:
        assert "PIN_CHANGED" in {i.code for i in report.input_issues}
    solved = solve_layout(scenario.room, selection, context, scenario.limits.solve)
    assert solved.status == ("verified" if valid else "invalid_input")


def test_original_assembly_identity_requires_an_actual_pin(catalogue: CatalogueFile) -> None:
    make_assembly(catalogue)
    scenario = _scenario(catalogue)
    payload = scenario.context.model_dump()
    payload["pinned_assemblies"] = {
        "target": [
            {"product_id": p.product_id, "quantity": p.quantity}
            for p in scenario.source.items[0].snapshot.purchase_lines
        ]
    }
    with pytest.raises(ValidationError, match="original placement pin"):
        VerificationContext.model_validate(payload)


@pytest.mark.parametrize("representation", ["null", "omitted"])
@pytest.mark.parametrize("missing_parts", [(0,), (1,), (0, 1)])
@pytest.mark.parametrize("base_missing", [False, True])
@pytest.mark.parametrize("reapproved", [False, True])
def test_partial_component_tariffs_are_stored_but_never_trusted(
    catalogue: CatalogueFile,
    representation: str,
    missing_parts: tuple[int, ...],
    base_missing: bool,
    reapproved: bool,
) -> None:
    make_assembly(catalogue)
    base = catalogue.products[0]
    other = base.assembly.parts[0].model_copy(
        deep=True, update={"product_id": "slats", "variant_id": "slats-variant"}
    )
    base.assembly.parts.append(other)
    base.required_component_ids.append("slats")
    approve_record(base)
    raw = catalogue.model_dump(mode="json")
    product = raw["products"][0]
    if base_missing:
        product["delivery_rule_id"] = None
    for index in missing_parts:
        component = product["assembly"]["parts"][index]
        if representation == "null":
            component["delivery_rule_id"] = None
        else:
            component.pop("delivery_rule_id")
    partial = CatalogueFile.model_validate(raw)
    base = partial.products[0]
    assert all(base.assembly.parts[i].delivery_rule_id is None for i in missing_parts)
    assert review_hash(base) != base.approval.content_hash
    if reapproved:
        # Explicitly authored test approvals cannot override a missing required fact.
        approve_record(base)
    checked = validate_catalogue(partial, postal_code="80331", as_of=NOW)
    assessed = checked.assessments[0]
    assert not assessed.eligible and assessed.snapshot is None
    required = {
        (f"assembly.{base.assembly.parts[i].product_id}.delivery_rule_id", "MISSING")
        for i in missing_parts
    }
    assert required <= {(issue.field, issue.code) for issue in assessed.issues}
    if base_missing:
        assert ("delivery_rule_id", "MISSING") in {(i.field, i.code) for i in assessed.issues}
    assert not checked.delivery.rules
    assert not checked.delivery.product_rule_ids
    assert not checked.delivery.product_terms
    assert CatalogueFile.model_validate_json(partial.model_dump_json()) == partial


def test_known_part_cannot_supply_missing_base_tariff(catalogue: CatalogueFile) -> None:
    make_assembly(catalogue)
    base = catalogue.products[0]
    base.delivery_rule_id = None
    approve_record(base)
    checked = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    assert checked.assessments[0].snapshot is None
    assert ("delivery_rule_id", "MISSING") in {
        (i.field, i.code) for i in checked.assessments[0].issues
    }
    assert not checked.delivery.product_rule_ids and not checked.delivery.rules


def test_distinct_known_component_tariff_cannot_share_base_group(catalogue: CatalogueFile) -> None:
    make_assembly(catalogue)
    tariff = catalogue.delivery_rules[0].model_copy(deep=True)
    tariff.id = tariff.rule.id = "other_service"
    approve_record(tariff)
    catalogue.delivery_rules.append(tariff)
    base = catalogue.products[0]
    base.assembly.parts[0].delivery_rule_id = tariff.id
    approve_record(base)
    checked = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    assert checked.assessments[0].snapshot is None
    assert ("assembly.mattress.delivery", "UNSUPPORTED") in {
        (i.field, i.code) for i in checked.assessments[0].issues
    }
    assert not checked.delivery.product_rule_ids and not checked.delivery.rules


def test_completed_tariff_requires_current_approval_then_compiles(catalogue: CatalogueFile) -> None:
    make_assembly(catalogue)
    base = catalogue.products[0]
    base.assembly.parts[0].delivery_rule_id = None
    approve_record(base)
    assert not result(catalogue).eligible
    base.assembly.parts[0].delivery_rule_id = base.delivery_rule_id
    assert "REVIEW_OUTDATED" in {i.code for i in result(catalogue).issues}
    approve_record(base)
    checked = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    assessed = checked.assessments[0]
    assert assessed.eligible and assessed.snapshot.price_cents == 8999
    assert [(p.product_id, p.quantity) for p in assessed.snapshot.purchase_lines] == [
        (base.id, 1),
        ("mattress", 2),
    ]
    assert checked.delivery.product_rule_ids == {base.id: base.delivery_rule_id}
    assert set(checked.delivery.rules) == {base.delivery_rule_id}


def test_existing_complete_recipe_keeps_prechange_review_and_snapshot_hashes(
    catalogue: CatalogueFile,
) -> None:
    make_assembly(catalogue)
    # Recorded from this authored fixture BEFORE making the part reference nullable.
    # Existing explicit non-null serialized content/approval identities must not change.
    assert review_hash(catalogue.products[0]) == (
        "sha256:bbc79f0c6d0dde3fd7f20d493f99e58c13a81600263e31491ca2d972f181ba25"
    )
    assert catalogue_snapshot_id(catalogue) == (
        "sha256:8678395da8099add23a1ebdaf54fadd722d92fdeea884de25b27de0c7cf07c20"
    )
    assert result(catalogue).eligible


@pytest.mark.parametrize("bad", ["", "invented service", 0, False])
def test_optional_component_reference_does_not_accept_bad_non_null_ids(
    catalogue: CatalogueFile, bad: object
) -> None:
    make_assembly(catalogue)
    raw = catalogue.products[0].assembly.parts[0].model_dump()
    raw["delivery_rule_id"] = bad
    with pytest.raises(ValidationError):
        AssemblyPart.model_validate(raw)
