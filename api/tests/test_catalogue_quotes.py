"""Synthetic observed-basket options; no source approvals or retailer facts are invented."""

from __future__ import annotations

import hashlib
import json
from datetime import timedelta

import pytest
from catalogue_fixtures import NOW, OBSERVED, approve_record, make_catalogue
from catalogue_scenario import make_scenario
from pydantic import ValidationError
from test_catalogue_assembly import make_assembly

from roomcraft_api.catalogue import catalogue_snapshot_id, review_hash, validate_catalogue
from roomcraft_api.catalogue_quotes import resolve_delivery
from roomcraft_schema import CatalogueItem, Plan
from roomcraft_schema.catalogue import CatalogueDelivery, CatalogueFile, CatalogueProduct
from roomcraft_schema.commerce import DeliveryBasketLine, DeliveryLimits
from roomcraft_solver.costing import quote_delivery
from roomcraft_solver.placement import solve_layout


def _quote(
    catalogue: CatalogueFile, name: str, lines: list[tuple[str, int, int]], fee: int = 1000
) -> CatalogueDelivery:
    quote = catalogue.delivery_rules[0].model_copy(deep=True)
    quote.id = quote.rule.id = name
    quote.rule.fee_cents = fee
    quote.rule.exact_basket = [
        DeliveryBasketLine(product_id=sku, quantity=quantity, unit_price_cents=price)
        for sku, quantity, price in lines
    ]
    approve_record(quote)
    return quote


def _catalogue() -> CatalogueFile:
    catalogue = make_catalogue()
    base = catalogue.products[0]
    base.image_sha256 = "sha256:" + hashlib.sha256(b"synthetic-base").hexdigest()
    cheap = base.model_copy(deep=True)
    cheap.id = cheap.variant_id = "cheap"
    cheap.price.amount = "39.99"
    cheap.image_sha256 = "sha256:" + hashlib.sha256(b"synthetic-cheap").hexdigest()
    base.delivery_rule_id = cheap.delivery_rule_id = None
    base.delivery_rule_ids = ["aa", "ab"]
    cheap.delivery_rule_ids = ["ab"]
    catalogue.products.append(cheap)
    quotes = [
        _quote(catalogue, "aa", [(base.id, 2, 4999)]),
        _quote(catalogue, "ab", [(base.id, 1, 4999), (cheap.id, 1, 3999)], fee=1200),
    ]
    catalogue.delivery_rules = quotes
    for product in catalogue.products:
        approve_record(product)
    return catalogue


def _selection(catalogue: CatalogueFile, ids: list[str]) -> Plan:
    checked = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    snapshots = {a.product_id: a.snapshot for a in checked.assessments if a.eligible}
    return Plan(
        schema_version="1.0",
        id="selection",
        room_id="synthetic_room",
        room_revision=1,
        budget_cents=20000,
        catalogue_snapshot=checked.snapshot_id,
        items=[
            CatalogueItem(
                id=f"item_{i}",
                source="catalogue",
                product_id=pid,
                role="must_have",
                priority=i,
                snapshot=snapshots[pid],
            )
            for i, pid in enumerate(ids, start=1)
        ],
    )


def test_shared_catalogue_resolves_both_baskets_and_keeps_unresolved_delivery_closed() -> None:
    catalogue = _catalogue()
    raw = catalogue.model_dump()
    scenario = make_scenario(catalogue)
    checked = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    assert checked.delivery.product_rule_ids == {}
    unresolved = scenario.context.model_copy(deep=True)
    unresolved.delivery = checked.delivery
    with pytest.raises(ValueError, match="no trusted delivery"):
        quote_delivery(scenario.source, unresolved)
    assert (
        solve_layout(scenario.room, scenario.source, unresolved, scenario.limits).status
        == "invalid_input"
    )
    assert set(scenario.context.delivery.product_rule_ids.values()) == {"aa"}
    assert catalogue.model_dump() == raw


@pytest.mark.parametrize(
    "ids", [["test_product"], ["cheap"], ["cheap", "cheap"], ["test_product", "cheap", "cheap"]]
)
def test_unquoted_subsets_supersets_and_cross_combinations_fail(ids: list[str]) -> None:
    catalogue = _catalogue()
    checked = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    with pytest.raises(ValueError, match="complete retailer basket"):
        resolve_delivery(_selection(catalogue, ids), checked)


@pytest.mark.parametrize("problem", ["stale", "unreviewed", "destination", "retailer"])
def test_bad_quote_does_not_suppress_current_option(problem: str) -> None:
    catalogue = _catalogue()
    bad = catalogue.delivery_rules[0]
    if problem == "stale":
        bad.evidence.observed_at = OBSERVED - timedelta(days=2)
    elif problem == "destination":
        bad.rule.postal_codes = ["99999"]
    elif problem == "retailer":
        bad.rule.retailer_id = "wrong_shop"
    approve_record(bad)
    if problem == "unreviewed":
        bad.approval = None
    checked = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    assert all(a.eligible for a in checked.assessments)
    assert checked.quote_options.product_rule_ids["test_product"] == ["ab"]
    assert checked.quote_options.rejected["test_product"]["aa"]
    selected = _selection(catalogue, ["test_product", "cheap"])
    assert set(resolve_delivery(selected, checked).rules) == {"ab"}
    with pytest.raises(ValueError, match="complete retailer basket"):
        resolve_delivery(_selection(catalogue, ["test_product", "test_product"]), checked)


def test_current_expiry_blocks_source_and_preserves_other_basket() -> None:
    catalogue = _catalogue()
    catalogue.policy.max_delivery_age_hours = 1
    approve_record(catalogue.policy)
    second = catalogue.delivery_rules[1]
    second.evidence.observed_at = OBSERVED + timedelta(minutes=20)
    approve_record(second)
    second.approval.reviewed_at = OBSERVED + timedelta(minutes=25)
    scenario = make_scenario(catalogue)
    later = OBSERVED + timedelta(minutes=65)
    checked = validate_catalogue(catalogue, postal_code="80331", as_of=later)
    assert checked.snapshot_id == scenario.source.catalogue_snapshot
    assert all(a.eligible for a in checked.assessments)
    assert set(
        resolve_delivery(_selection(catalogue, ["test_product", "cheap"]), checked).rules
    ) == {"ab"}


def test_fee_then_quote_id_deterministically_selects_current_matching_option() -> None:
    catalogue = _catalogue()
    base, cheap = catalogue.products
    for name, fee in [("zz", 500), ("first", 500)]:
        catalogue.delivery_rules.append(
            _quote(catalogue, name, [(base.id, 1, 4999), (cheap.id, 1, 3999)], fee)
        )
        for product in catalogue.products:
            product.delivery_rule_ids.append(name)
            approve_record(product)
    checked = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    result = resolve_delivery(_selection(catalogue, [base.id, cheap.id]), checked)
    assert set(result.rules) == {"first"}


@pytest.mark.parametrize("change", ["price", "quantity", "offset_prices"])
def test_current_purchase_details_must_match_quote_membership(change: str) -> None:
    catalogue = _catalogue()
    base, cheap = catalogue.products
    if change == "price":
        cheap.price.amount = "40.00"
        approve_record(cheap)
    elif change == "offset_prices":
        base.price.amount = "48.99"
        cheap.price.amount = "40.99"
        for product in catalogue.products:
            approve_record(product)
    else:
        make_assembly(catalogue)
        base.assembly.parts[0].delivery_rule_id = None
        base.assembly.parts[0].delivery_rule_ids = ["aa", "ab"]
        approve_record(base)
    checked = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    assert any(not a.eligible for a in checked.assessments)
    assert any(i.code == "INVALID_VALUE" for a in checked.assessments for i in a.issues)


@pytest.mark.parametrize(
    "part_options,eligible", [(["ab"], True), (["absent"], False), ([], False)]
)
def test_each_assembly_part_explicitly_supports_chosen_quote(
    part_options: list[str], eligible: bool
) -> None:
    catalogue = _catalogue()
    base, cheap = catalogue.products
    make_assembly(catalogue)
    part = base.assembly.parts[0]
    part.delivery_rule_ids = part_options
    for quote in catalogue.delivery_rules:
        quantity = 4 if quote.id == "aa" else 2
        quote.rule.exact_basket.append(
            DeliveryBasketLine(product_id="mattress", quantity=quantity, unit_price_cents=2000)
        )
        approve_record(quote)
    approve_record(base)
    checked = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    assert checked.assessments[0].eligible == eligible
    if eligible:
        assert checked.quote_options.product_rule_ids[base.id] == ["ab"]
        selection = _selection(catalogue, [base.id, cheap.id])
        resolved = resolve_delivery(selection, checked)
        assert set(resolved.rules) == {"ab"}
        assert selection.items[0].snapshot.price_cents == 8999
    else:
        assert base.id not in checked.quote_options.product_rule_ids


@pytest.mark.parametrize("restriction", ["generic", "package"])
def test_multiple_option_path_rejects_conditional_or_package_terms(restriction: str) -> None:
    catalogue = _catalogue()
    for quote in catalogue.delivery_rules:
        if restriction == "generic":
            quote.rule.exact_basket = None
            quote.rule.free_at_subtotal_cents = 10000
        else:
            quote.rule.limits = DeliveryLimits(max_order_weight_g=100000)
        approve_record(quote)
    checked = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    assert not any(a.eligible for a in checked.assessments)
    assert all(any(i.code == "UNSUPPORTED" for i in a.issues) for a in checked.assessments)


def test_legacy_conditional_rule_still_quotes() -> None:
    catalogue = make_catalogue()
    catalogue.products[0].image_sha256 = "sha256:" + hashlib.sha256(b"synthetic").hexdigest()
    approve_record(catalogue.products[0])
    quote = catalogue.delivery_rules[0]
    quote.rule.free_at_subtotal_cents = 5000
    approve_record(quote)
    scenario = make_scenario(catalogue)
    assert sum(order.fee_cents for order in scenario.source.delivery.orders) == 0
    assert validate_catalogue(catalogue, postal_code="80331", as_of=NOW).quote_options is None


@pytest.mark.parametrize("scope", ["product", "part"])
def test_option_membership_is_reviewed_and_changes_snapshot_identity(scope: str) -> None:
    catalogue = _catalogue()
    if scope == "part":
        make_assembly(catalogue)
    original = catalogue_snapshot_id(catalogue)
    record = catalogue.products[0]
    original_review = review_hash(record)
    target = record if scope == "product" else record.assembly.parts[0]
    target.delivery_rule_ids = ["new_option"]
    assert review_hash(record) != original_review
    assert catalogue_snapshot_id(catalogue) != original
    checked = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    assert not checked.assessments[0].eligible
    assert any(i.code == "REVIEW_OUTDATED" for i in checked.assessments[0].issues)


def test_legacy_product_and_assembly_identities_omit_absent_new_references() -> None:
    catalogue = make_catalogue()
    make_assembly(catalogue)
    legacy = catalogue.model_dump(mode="json")
    for product in legacy["products"]:
        product.pop("delivery_rule_ids")
        for part in product["assembly"]["parts"]:
            part.pop("delivery_rule_ids")
    # Existing normalization of older optional fields is independent of quote references.
    restored = CatalogueFile.model_validate(legacy)
    assert catalogue_snapshot_id(restored) == catalogue_snapshot_id(catalogue)
    from roomcraft_api.catalogue import _omit_unspecified_additions

    raw = catalogue.products[0].model_dump(mode="json", exclude={"approval"})
    _omit_unspecified_additions(raw)
    assert "delivery_rule_ids" not in raw
    assert "delivery_rule_ids" not in raw["assembly"]["parts"][0]
    expected = (
        "sha256:"
        + hashlib.sha256(
            json.dumps(raw, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
        ).hexdigest()
    )
    assert review_hash(catalogue.products[0]) == expected


@pytest.mark.parametrize("options", [["aa", "aa"], ["aa"]])
def test_ambiguous_or_duplicate_references_rejected(options: list[str]) -> None:
    product = make_catalogue().products[0].model_dump()
    product["delivery_rule_ids"] = options
    if len(options) == 2:
        product["delivery_rule_id"] = None
    with pytest.raises(ValidationError):
        CatalogueProduct.model_validate(product)


def test_resolver_rejects_stale_snapshot_and_catalogue_identity() -> None:
    catalogue = _catalogue()
    checked = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    selection = _selection(catalogue, ["test_product", "cheap"])
    selection.items[1].snapshot.price_cents -= 1
    with pytest.raises(ValueError, match="eligible snapshot"):
        resolve_delivery(selection, checked)
    selection.catalogue_snapshot = "sha256:" + "0" * 64
    with pytest.raises(ValueError, match="catalogue snapshot"):
        resolve_delivery(selection, checked)


def test_complete_assembly_quote_expansion_and_shared_component_expiry() -> None:
    catalogue = _catalogue()
    base, cheap = catalogue.products
    make_assembly(catalogue)
    part = base.assembly.parts[0]
    part.delivery_rule_ids = ["aa", "ab"]
    for quote in catalogue.delivery_rules:
        quote.rule.exact_basket.append(
            DeliveryBasketLine(
                product_id=part.product_id,
                quantity=4 if quote.id == "aa" else 2,
                unit_price_cents=2000,
            )
        )
        approve_record(quote)
    approve_record(base)
    checked = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    for ids, expected in [([base.id, base.id], "aa"), ([base.id, cheap.id], "ab")]:
        selection = _selection(catalogue, ids)
        resolved = resolve_delivery(selection, checked)
        assert set(resolved.rules) == {expected}
    part.price.valid_until = NOW
    approve_record(base)
    expired = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    assert not expired.assessments[0].eligible
    assert base.id not in expired.quote_options.product_rule_ids
    assert expired.assessments[1].eligible


def test_optional_removal_does_not_reuse_full_basket_quote() -> None:
    scenario = make_scenario(_catalogue())
    source = scenario.source.model_dump(exclude={"verification", "placements", "delivery"})
    source["items"] = [source["items"][0]]
    reduced = Plan.model_validate(source)
    with pytest.raises(ValueError, match="exact quoted retailer basket"):
        quote_delivery(reduced, scenario.context)
    checked = validate_catalogue(scenario.catalogue, postal_code="80331", as_of=NOW)
    with pytest.raises(ValueError, match="complete retailer basket"):
        resolve_delivery(reduced, checked)


def test_partial_declared_membership_cannot_borrow_another_products_quote() -> None:
    catalogue = _catalogue()
    base = catalogue.products[0]
    base.delivery_rule_ids = ["aa"]
    approve_record(base)
    checked = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    assert all(assessment.eligible for assessment in checked.assessments)
    with pytest.raises(ValueError, match="complete retailer basket"):
        resolve_delivery(_selection(catalogue, [base.id, "cheap"]), checked)


def test_single_and_plural_membership_can_share_one_exact_quote() -> None:
    catalogue = _catalogue()
    cheap = catalogue.products[1]
    cheap.delivery_rule_ids = []
    cheap.delivery_rule_id = "ab"
    approve_record(cheap)
    checked = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    resolved = resolve_delivery(_selection(catalogue, ["test_product", "cheap"]), checked)
    assert set(resolved.rules) == {"ab"}


def test_legacy_resolution_preserves_complete_context_and_verification_identity() -> None:
    catalogue = make_catalogue()
    extra = catalogue.products[0].model_copy(deep=True)
    extra.id = extra.variant_id = "unselected"
    extra.delivery_rule_id = "unselected_tariff"
    tariff = catalogue.delivery_rules[0].model_copy(deep=True)
    tariff.id = tariff.rule.id = "unselected_tariff"
    tariff.rule.retailer_id = extra.retailer_id = "other_shop"
    approve_record(extra)
    approve_record(tariff)
    catalogue.products.append(extra)
    catalogue.delivery_rules.append(tariff)
    checked = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    selection = _selection(catalogue, ["test_product"])
    original = checked.model_dump()
    resolved = resolve_delivery(selection, checked)
    assert resolved == checked.delivery
    assert "unselected" in resolved.product_rule_ids
    assert "unselected_tariff" in resolved.rules
    assert checked.model_dump() == original
