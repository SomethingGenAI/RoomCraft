"""Synthetic compound clearance evidence; no retailer or physical review claims."""

import pytest
from pydantic import ValidationError

from roomcraft_schema.catalogue import ClearanceEvidence


def _raw() -> dict:
    return {
        "method": "motion_with_allowance",
        "extent": {"value": "58", "unit": "cm"},
        "heuristic_id": "human_use",
        "other_sides_cm": {"left": 0, "back": 0, "right": 0},
        "evidence": {
            "url": "https://example.test/synthetic-retained-mechanism",
            "observed_at": "2026-11-28T10:00:00Z",
            "locator": "Synthetic exact configuration and mechanical upper-bound review",
            "excerpt": "Authored direct retained slide bound, distinct from human-use space.",
        },
    }


@pytest.mark.parametrize("field", ["extent", "heuristic_id", "evidence"])
@pytest.mark.parametrize("missing", [True, False])
def test_compound_method_requires_explicit_bound_rule_and_source(field: str, missing: bool) -> None:
    raw = _raw()
    if missing:
        del raw[field]
    else:
        raw[field] = None
    with pytest.raises(ValidationError):
        ClearanceEvidence.model_validate(raw)


@pytest.mark.parametrize("field,value", [("leaf_count", 1), ("equal_leaves_confirmed", True)])
def test_compound_method_cannot_mix_leaf_derivations(field: str, value: object) -> None:
    raw = _raw()
    raw[field] = value
    with pytest.raises(ValidationError):
        ClearanceEvidence.model_validate(raw)


@pytest.mark.parametrize("value", ["-1", "NaN", "Infinity", "unknown", 0, True, 0.1])
def test_mechanical_bound_requires_nonnegative_finite_decimal_source_text(value: object) -> None:
    raw = _raw()
    raw["extent"] = {"value": value, "unit": "cm"}
    with pytest.raises(ValidationError):
        ClearanceEvidence.model_validate(raw)


def test_unsupported_source_unit_is_rejected() -> None:
    raw = _raw()
    raw["extent"]["unit"] = "in"
    with pytest.raises(ValidationError):
        ClearanceEvidence.model_validate(raw)


def test_explicit_reviewed_zero_retains_sliding_evidence_and_optional_defaults() -> None:
    raw = _raw()
    raw["extent"]["value"] = "0"
    raw["evidence"]["excerpt"] = (
        "Synthetic retained panels slide inside the complete closed assembly; "
        "review establishes no external extension. Removal is excluded."
    )
    clearance = ClearanceEvidence.model_validate(raw)
    assert clearance.extent.value == "0"
    assert clearance.heuristic_id == "human_use"
    assert clearance.evidence.excerpt == raw["evidence"]["excerpt"]
    assert clearance.leaf_count is None and not clearance.equal_leaves_confirmed
    assert ClearanceEvidence.model_validate(clearance.model_dump()).model_dump() == (
        clearance.model_dump()
    )
