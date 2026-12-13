"""Authored clearance-policy fixtures; no retailer or ergonomic validation claim."""

import hashlib
import json

import pytest
from catalogue_fixtures import NOW, approve_record, source_length

from roomcraft_api.catalogue import catalogue_snapshot_id, review_hash, validate_catalogue
from roomcraft_schema.catalogue import CatalogueFile, ClearanceHeuristic


def _result(catalogue: CatalogueFile):
    return validate_catalogue(catalogue, postal_code="80331", as_of=NOW).assessments[0]


def _back_policy(catalogue: CatalogueFile) -> None:
    product = catalogue.products[0]
    product.clearance.method = "no_motion"
    product.clearance.extent = None
    product.clearance.other_sides_cm.pop("back")
    product.clearance.side_heuristic_ids = {"back": "depth"}
    catalogue.policy.heuristics["depth"].minimum_cm = 70
    approve_record(catalogue.policy)
    approve_record(product)


def test_planning_drops_an_assumed_directional_use_allowance(catalogue: CatalogueFile) -> None:
    _back_policy(catalogue)
    assessment = validate_catalogue(
        catalogue, postal_code="80331", as_of=NOW, include_catalogue_use_clearance=False
    ).assessments[0]
    assert assessment.eligible, assessment.issues
    assert assessment.clearance.other_sides_cm["back"] >= 70
    assert assessment.snapshot.back_clearance_cm == 0


def test_planning_retains_a_direct_clearance_measurement(catalogue: CatalogueFile) -> None:
    assessment = validate_catalogue(
        catalogue, postal_code="80331", as_of=NOW, include_catalogue_use_clearance=False
    ).assessments[0]
    assert assessment.eligible, assessment.issues
    assert assessment.snapshot.front_clearance_cm == 6


@pytest.mark.parametrize("depth,expected", [("40", 70), ("50", 75), ("50.1", 76)])
def test_directional_assumption_uses_exact_ratio_minimum_and_upward_rounding(
    catalogue: CatalogueFile, depth: str, expected: int
) -> None:
    _back_policy(catalogue)
    product = catalogue.products[0]
    product.dimensions.depth = source_length(depth)
    approve_record(product)
    result = _result(catalogue)
    assert result.eligible, result.issues
    assert result.snapshot.front_clearance_cm == 0
    assert result.snapshot.back_clearance_cm == expected
    assert result.snapshot.left_clearance_cm == result.snapshot.right_clearance_cm == 0
    assert result.clearance.assumed
    assert result.clearance.side_heuristic_ids == {"back": "depth"}
    assert result.clearance.other_sides_cm == {"left": 0, "right": 0, "back": expected}


@pytest.mark.parametrize(
    "problem",
    [
        "no_rule",
        "wrong_category",
        "wrong_method",
        "ambiguous",
        "no_policy_approval",
        "changed_policy",
        "changed_product",
        "unknown_side",
    ],
)
def test_directional_assumptions_cannot_bypass_review_or_unknowns(
    catalogue: CatalogueFile, problem: str
) -> None:
    _back_policy(catalogue)
    product = catalogue.products[0]
    if problem == "no_rule":
        product.clearance.side_heuristic_ids["back"] = "missing"
    elif problem == "wrong_category":
        product.category = "chair"
    elif problem == "wrong_method":
        product.clearance.side_heuristic_ids["back"] = "equal"
    elif problem == "ambiguous":
        product.clearance.other_sides_cm["back"] = 0
    elif problem == "no_policy_approval":
        catalogue.policy.approval = None
    elif problem == "changed_policy":
        catalogue.policy.heuristics["depth"].minimum_cm += 1
    elif problem == "changed_product":
        product.clearance.side_heuristic_ids = {"left": "depth"}
    else:
        product.clearance.other_sides_cm.pop("right")
    if problem not in {"changed_product", "changed_policy"}:
        approve_record(product)
    result = _result(catalogue)
    assert not result.eligible and result.snapshot is None
    assert result.issues


def test_minimum_also_applies_to_existing_front_depth_formula(catalogue: CatalogueFile) -> None:
    product = catalogue.products[0]
    product.clearance.method = "depth_ratio"
    product.clearance.heuristic_id = "depth"
    product.clearance.extent = None
    catalogue.policy.heuristics["depth"].minimum_cm = 80
    approve_record(catalogue.policy)
    approve_record(product)
    result = _result(catalogue)
    assert result.eligible and result.clearance.front_cm == 80


@pytest.mark.parametrize("minimum", [-1, True, 3.5, "60"])
def test_policy_minimum_requires_nonnegative_integer(
    catalogue: CatalogueFile, minimum: object
) -> None:
    raw = catalogue.policy.heuristics["depth"].model_dump()
    raw["minimum_cm"] = minimum
    with pytest.raises(ValueError):
        ClearanceHeuristic.model_validate(raw)


def test_equal_leaf_derivation_cannot_silently_add_a_use_minimum(catalogue: CatalogueFile) -> None:
    raw = catalogue.policy.heuristics["equal"].model_dump()
    raw["minimum_cm"] = 50
    with pytest.raises(ValueError):
        ClearanceHeuristic.model_validate(raw)


def _hash(raw: dict) -> str:
    return (
        "sha256:"
        + hashlib.sha256(
            json.dumps(raw, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
    )


def test_absent_new_policy_fields_preserve_historical_review_hash(catalogue: CatalogueFile) -> None:
    raw = catalogue.policy.model_dump(mode="json", exclude={"approval"})
    del raw["allowed_bed_access_profiles"]
    for rule in raw["heuristics"].values():
        del rule["minimum_cm"]
        del rule["allowance_cm"]
    assert review_hash(catalogue.policy) == _hash(raw)
    original = catalogue_snapshot_id(catalogue)
    catalogue.policy.heuristics["depth"].minimum_cm = 1
    assert review_hash(catalogue.policy) != _hash(raw)
    assert catalogue_snapshot_id(catalogue) != original


def test_new_directional_use_facts_change_product_and_snapshot_identity(
    catalogue: CatalogueFile,
) -> None:
    before_product = review_hash(catalogue.products[0])
    before_catalogue = catalogue_snapshot_id(catalogue)
    _back_policy(catalogue)
    assert review_hash(catalogue.products[0]) != before_product
    assert catalogue_snapshot_id(catalogue) != before_catalogue
