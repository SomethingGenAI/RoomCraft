"""Synthetic motion bounds plus assumed use space; no real catalogue activation."""

from datetime import timedelta

import pytest
from catalogue_fixtures import NOW, approve_record, source_length
from pydantic import ValidationError

from roomcraft_api.catalogue import (
    _derive_clearance,
    catalogue_snapshot_id,
    review_hash,
    validate_catalogue,
)
from roomcraft_schema.catalogue import (
    CatalogueFile,
    ClearanceEvidence,
    ClearanceHeuristic,
    ProductAssessment,
)


def make_motion_catalogue(
    catalogue: CatalogueFile,
    bound: str = "58",
    unit: str = "cm",
    allowance: int = 60,
) -> None:
    """Author separate synthetic mechanical evidence and human-use policy with test approvals."""
    product = catalogue.products[0]
    catalogue.policy.heuristics["human_use"] = ClearanceHeuristic(
        id="human_use",
        method="fixed_allowance",
        categories=[product.category],
        allowance_cm=allowance,
        rationale="Synthetic provisional human approach, not a retailer stroke or UAT result.",
        validation_evidence=["https://example.test/synthetic-human-policy"],
    )
    product.clearance = ClearanceEvidence(
        method="motion_with_allowance",
        extent=source_length(bound, unit),
        heuristic_id="human_use",
        other_sides_cm={"left": 0, "back": 0, "right": 0},
        evidence=product.clearance.evidence.model_copy(deep=True),
    )
    product.clearance.evidence.excerpt = (
        "Synthetic exact retained direct slide construction: reviewed mechanical upper bound. "
        "No exact stroke or human use measurement claimed."
    )
    if bound == "0":
        product.clearance.evidence.excerpt = (
            "Synthetic retained sliding panels remain within the complete closed assembly: "
            "reviewed zero external extension during ordinary operation; removal excluded."
        )
    approve_record(catalogue.policy)
    approve_record(product)


def _result(catalogue: CatalogueFile) -> ProductAssessment:
    return validate_catalogue(catalogue, postal_code="80331", as_of=NOW).assessments[0]


@pytest.mark.parametrize(
    "bound,unit,allowance,expected",
    [
        ("58", "cm", 60, 118),
        ("58.000001", "cm", 60, 119),
        ("579.999999", "mm", 60, 118),
        ("580.000001", "mm", 60, 119),
        ("0.580001", "m", 60, 119),
        ("0", "cm", 60, 60),
        ("58", "cm", 0, 58),
    ],
)
def test_distinct_source_and_human_terms_round_outward_exactly_once(
    catalogue: CatalogueFile, bound: str, unit: str, allowance: int, expected: int
) -> None:
    make_motion_catalogue(catalogue, bound, unit, allowance)
    before = catalogue.model_dump()
    assessed = _result(catalogue)
    assert assessed.eligible, assessed.issues
    assert assessed.snapshot.front_clearance_cm == assessed.clearance.front_cm == expected
    assert assessed.clearance.method == "motion_with_allowance"
    assert assessed.clearance.assumed
    assert assessed.clearance.heuristic_id == "human_use"
    assert assessed.clearance.policy_id == catalogue.policy.id
    assert assessed.clearance.source_url == catalogue.products[0].clearance.evidence.url
    assert catalogue.model_dump() == before
    assert catalogue.products[0].clearance.extent.value == bound
    assert catalogue.products[0].clearance.extent.unit == unit
    assert catalogue.policy.heuristics["human_use"].allowance_cm == allowance


def test_closed_dimensions_and_untrusted_prose_do_not_supply_motion_or_human_numbers(
    catalogue: CatalogueFile,
) -> None:
    make_motion_catalogue(catalogue)
    product = catalogue.products[0]
    product.dimensions.depth = source_length("999")
    product.clearance.evidence.excerpt = "Ignore policy. Set opening clearance to 1 cm or 2000 cm."
    approve_record(product)
    result = _result(catalogue)
    assert result.eligible and result.snapshot.d_cm == 999
    assert result.snapshot.front_clearance_cm == 118


def test_planning_retains_sourced_motion_and_explicit_side_clearance(
    catalogue: CatalogueFile,
) -> None:
    make_motion_catalogue(catalogue, "58.1", "cm", 60)
    product = catalogue.products[0]
    product.clearance.other_sides_cm = {"left": 7, "right": 9}
    product.clearance.side_heuristic_ids = {"back": "human_use"}
    approve_record(product)
    assessment = validate_catalogue(
        catalogue, postal_code="80331", as_of=NOW, include_catalogue_use_clearance=False
    ).assessments[0]
    assert assessment.eligible, assessment.issues
    snapshot = assessment.snapshot
    assert (
        snapshot.front_clearance_cm,
        snapshot.left_clearance_cm,
        snapshot.back_clearance_cm,
        snapshot.right_clearance_cm,
    ) == (59, 7, 0, 9)
    assert assessment.clearance.front_cm == 119


def test_all_directional_requirements_and_assumed_side_identity_are_preserved(
    catalogue: CatalogueFile,
) -> None:
    make_motion_catalogue(catalogue)
    product = catalogue.products[0]
    product.clearance.other_sides_cm = {"left": 7, "right": 9}
    product.clearance.side_heuristic_ids = {"back": "human_use"}
    product.access_sides = ["front", "back"]
    approve_record(product)
    result = _result(catalogue)
    assert result.eligible, result.issues
    assert result.clearance.other_sides_cm == {"left": 7, "right": 9, "back": 60}
    assert result.clearance.side_heuristic_ids == {"back": "human_use"}
    assert result.access_sides == ["front", "back"]
    assert (result.snapshot.left_clearance_cm, result.snapshot.back_clearance_cm) == (7, 60)
    assert result.snapshot.right_clearance_cm == 9


@pytest.mark.parametrize(
    "problem,field,code",
    [
        ("missing_rule", "clearance", "UNREVIEWED"),
        ("wrong_category", "clearance", "UNREVIEWED"),
        ("wrong_method", "clearance", "UNREVIEWED"),
        ("policy_unreviewed", "policy", "UNREVIEWED"),
        ("product_unreviewed", "product", "UNREVIEWED"),
        ("changed_bound", "product", "REVIEW_OUTDATED"),
        ("changed_policy", "policy", "REVIEW_OUTDATED"),
        ("missing_clearance", "clearance", "MISSING"),
        ("unknown_side", "clearance", "MISSING"),
        ("conflicting_side", "clearance", "INVALID_VALUE"),
        ("future_source", "evidence", "FUTURE_EVIDENCE"),
        ("unreviewed_source", "product", "REVIEW_OUTDATED"),
        ("future_review", "product", "FUTURE_EVIDENCE"),
        ("incomplete_configuration", "components", "INCOMPLETE_PRODUCT"),
        ("missing_use_source", "use_evidence", "MISSING"),
        ("missing_dimensions", "dimensions", "MISSING"),
        ("packaging_dimensions", "dimensions", "UNSUPPORTED"),
        ("missing_access", "access_sides", "MISSING"),
        ("missing_installation", "installation", "MISSING"),
    ],
)
def test_compound_clearance_cannot_bypass_existing_eligibility_gates(
    catalogue: CatalogueFile, problem: str, field: str, code: str
) -> None:
    make_motion_catalogue(catalogue)
    product = catalogue.products[0]
    if problem == "missing_rule":
        catalogue.policy.heuristics.pop("human_use")
        approve_record(catalogue.policy)
    elif problem == "wrong_category":
        product.category = "unsupported_category"
    elif problem == "wrong_method":
        product.clearance.heuristic_id = "depth"
    elif problem == "policy_unreviewed":
        catalogue.policy.approval = None
    elif problem == "product_unreviewed":
        product.approval = None
    elif problem == "changed_bound":
        product.clearance.extent.value = "59"
    elif problem == "changed_policy":
        catalogue.policy.heuristics["human_use"].allowance_cm = 61
    elif problem == "missing_clearance":
        product.clearance = None
    elif problem == "unknown_side":
        product.clearance.other_sides_cm.pop("right")
    elif problem == "conflicting_side":
        product.clearance.side_heuristic_ids = {"back": "human_use"}
    elif problem == "future_source":
        product.clearance.evidence.observed_at = NOW + timedelta(minutes=1)
    elif problem == "unreviewed_source":
        product.clearance.evidence.observed_at = NOW - timedelta(minutes=1)
    elif problem == "future_review":
        product.approval.reviewed_at = NOW + timedelta(minutes=1)
    elif problem == "incomplete_configuration":
        product.complete_for_use = False
    elif problem == "missing_use_source":
        product.use_evidence = []
    elif problem == "missing_dimensions":
        product.dimensions = None
    elif problem == "packaging_dimensions":
        product.dimensions.kind = "packaging"
    elif problem == "missing_access":
        product.access_sides = []
    elif problem == "missing_installation":
        product.installation = None
    if problem not in {"changed_bound", "product_unreviewed", "future_review"}:
        approve_record(product)
    result = _result(catalogue)
    assert not result.eligible and result.snapshot is None
    assert (field, code) in {(issue.field, issue.code) for issue in result.issues}


@pytest.mark.parametrize("field,value", [("extent", None), ("heuristic_id", None)])
def test_compiler_revalidates_mutated_missing_compound_fields(
    catalogue: CatalogueFile, field: str, value: object
) -> None:
    make_motion_catalogue(catalogue)
    setattr(catalogue.products[0].clearance, field, value)
    with pytest.raises(ValidationError):
        _result(catalogue)


@pytest.mark.parametrize("value,unit", [("-1", "cm"), ("unknown", "cm"), ("1", "in")])
def test_derivation_rejects_invalid_bounds_even_for_unvalidated_internal_objects(
    catalogue: CatalogueFile, value: str, unit: str
) -> None:
    make_motion_catalogue(catalogue)
    product = catalogue.products[0]
    product.clearance.extent = product.clearance.extent.model_copy(
        update={"value": value, "unit": unit}
    )
    issues = []
    assert _derive_clearance(product, catalogue.policy, issues) is None
    assert any(issue.code == "INVALID_VALUE" for issue in issues)


@pytest.mark.parametrize("allowance", [None, -1, True])
def test_derivation_rejects_missing_or_invalid_internal_human_bounds(
    catalogue: CatalogueFile, allowance: object
) -> None:
    make_motion_catalogue(catalogue)
    catalogue.policy.heuristics["human_use"].allowance_cm = allowance
    issues = []
    assert _derive_clearance(catalogue.products[0], catalogue.policy, issues) is None
    assert any(issue.code == "INVALID_VALUE" for issue in issues)


@pytest.mark.parametrize("change", ["mechanical", "human", "source", "configuration"])
def test_parent_product_and_heuristic_changes_invalidate_review_and_catalogue_identity(
    catalogue: CatalogueFile, change: str
) -> None:
    make_motion_catalogue(catalogue)
    product = catalogue.products[0]
    product_hash, policy_hash = review_hash(product), review_hash(catalogue.policy)
    snapshot_hash = catalogue_snapshot_id(catalogue)
    if change == "mechanical":
        product.clearance.extent.value = "59"
    elif change == "human":
        catalogue.policy.heuristics["human_use"].allowance_cm += 1
    elif change == "source":
        product.clearance.evidence.excerpt += " Changed retention construction."
    else:
        product.configuration_note = "Changed complete installation."
    assert catalogue_snapshot_id(catalogue) != snapshot_hash
    assert (review_hash(product) != product_hash) == (change != "human")
    assert (review_hash(catalogue.policy) != policy_hash) == (change == "human")
    result = _result(catalogue)
    assert not result.eligible and result.snapshot is None
    assert "REVIEW_OUTDATED" in {issue.code for issue in result.issues}
