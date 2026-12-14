"""Authored arithmetic fixtures only; no real rooms, participants or measurements."""

import json
import sys
from decimal import localcontext
from pathlib import Path

import pytest

from evaluation import physical
from evaluation.dataset import sha256

DIGEST = "sha256:" + "a" * 64


def _registration(**claim_overrides: object) -> physical.PhysicalRegistration:
    return physical.PhysicalRegistration.model_validate(
        {
            "purpose": "development_pilot",
            "protocol_sha256": DIGEST,
            "measurer_ids": ["m1"],
            "rooms": [
                {
                    "id": "r1",
                    "source_group": "authored_test_only",
                    "origin": "synthetic",
                    "room_sha256": DIGEST,
                    "plan_sha256": DIGEST,
                    "checker_report_sha256": DIGEST,
                    "consent_evidence_sha256": DIGEST,
                    "claims": [
                        {
                            "id": "c1",
                            "feature": "footprint_width",
                            "target_id": "desk",
                            "planned_cm": "50",
                            "tolerance_cm": "1",
                            **claim_overrides,
                        }
                    ],
                }
            ],
        }
    )


def _observation(**overrides: object) -> dict:
    return {
        "room_id": "r1",
        "claim_id": "c1",
        "state": "measured",
        "measurer_id": "m1",
        "method": "tape_marking",
        "measured_cm": "50",
        "uncertainty_cm": "0",
        "evidence_sha256": DIGEST,
        **overrides,
    }


def _observations(*rows: dict) -> physical.PhysicalObservations:
    return physical.PhysicalObservations.model_validate(
        {
            "registration_sha256": DIGEST,
            "observations": list(rows),
        }
    )


def _score(registration: physical.PhysicalRegistration, *rows: dict) -> dict:
    return physical.score_physical(registration, _observations(*rows), registration_sha256=DIGEST)


@pytest.mark.parametrize(
    ("measured", "uncertainty", "state", "difference"),
    [
        ("51", "0", "within_tolerance", "1"),
        ("49", "0", "within_tolerance", "-1"),
        ("51.001", "0", "discrepancy", "1.001"),
        ("48.999", "0", "discrepancy", "-1.001"),
        ("50.8", "0.2", "within_tolerance", "0.8"),
        ("50.8", "0.201", "inconclusive", "0.8"),
        ("51.2", "0.2", "inconclusive", "1.2"),
        ("48.8", "0.2", "inconclusive", "-1.2"),
        ("51.2", "0.199", "discrepancy", "1.2"),
        ("50", "2", "inconclusive", "0"),
    ],
)
def test_signed_difference_and_uncertainty_boundaries(
    measured: str,
    uncertainty: str,
    state: str,
    difference: str,
) -> None:
    result = _score(_registration(), _observation(measured_cm=measured, uncertainty_cm=uncertainty))
    row = result["rooms"][0]["claims"][0]
    assert row["state"] == state
    assert row["difference_cm"] == difference
    assert result["counts"][state] == 1
    assert result["kpi_completion_certified"] is False


def test_fractional_centimetres_are_exact_and_no_tolerance_is_inferred() -> None:
    result = _score(
        _registration(planned_cm="0.1", tolerance_cm="0.2"), _observation(measured_cm="0.3")
    )
    assert result["counts"]["within_tolerance"] == 1
    assert result["rooms"][0]["claims"][0]["difference_cm"] == "0.2"
    raw = _registration().model_dump(mode="json")
    del raw["rooms"][0]["claims"][0]["tolerance_cm"]
    with pytest.raises(ValueError):
        physical.PhysicalRegistration.model_validate(raw)


def test_exact_arithmetic_does_not_depend_on_callers_decimal_precision() -> None:
    with localcontext() as caller:
        caller.prec = 3
        result = _score(
            _registration(planned_cm="0.001", tolerance_cm="9999999.998"),
            _observation(measured_cm="9999999.999"),
        )
        assert caller.prec == 3
    row = result["rooms"][0]["claims"][0]
    assert row["difference_cm"] == "9999999.998"
    assert row["difference_interval_cm"] == ["9999999.998", "9999999.998"]
    assert row["state"] == "within_tolerance"


@pytest.mark.parametrize(
    "feature",
    [
        "footprint_width",
        "footprint_depth",
        "reserved_use_space",
        "walkway_width",
        "ceiling_height",
        "furniture_height",
        "door_swing_space",
        "furniture_operation_travel",
    ],
)
def test_negative_physical_values_cannot_match_even_with_wide_tolerance(feature: str) -> None:
    with pytest.raises(ValueError):
        _registration(feature=feature, planned_cm="-50")
    with pytest.raises(ValueError):
        _score(
            _registration(feature=feature, planned_cm="10", tolerance_cm="50"),
            _observation(method="actual_furniture", measured_cm="-10"),
        )


@pytest.mark.parametrize("feature", ["footprint_width", "footprint_depth", "furniture_height"])
def test_zero_furniture_extent_rejected(feature: str) -> None:
    with pytest.raises(ValueError):
        _registration(feature=feature, planned_cm="0")
    with pytest.raises(ValueError):
        _score(
            _registration(feature=feature, tolerance_cm="100"),
            _observation(method="actual_furniture", measured_cm="0"),
        )


@pytest.mark.parametrize("feature", ["footprint_x", "footprint_y"])
def test_negative_coordinates_preserve_signed_deviation(feature: str) -> None:
    result = _score(
        _registration(feature=feature, planned_cm="-10"), _observation(measured_cm="-10.5")
    )
    row = result["rooms"][0]["claims"][0]
    assert row["difference_cm"] == "-0.5"
    assert row["state"] == "within_tolerance"


@pytest.mark.parametrize(
    "feature",
    [
        "reserved_use_space",
        "walkway_width",
        "ceiling_height",
        "door_swing_space",
        "furniture_operation_travel",
    ],
)
def test_zero_space_is_valid_measurement_not_proof_of_sufficient_space(feature: str) -> None:
    result = _score(
        _registration(feature=feature), _observation(method="actual_furniture", measured_cm="0")
    )
    assert result["counts"]["discrepancy"] == 1
    assert result["kpi_completion_certified"] is False


def test_missing_and_explicitly_unchecked_stay_in_registered_denominator() -> None:
    raw = _registration().model_dump(mode="json")
    claim = raw["rooms"][0]["claims"][0]
    raw["rooms"][0]["claims"] += [{**claim, "id": "c2"}, {**claim, "id": "c3"}]
    unchecked = {
        "room_id": "r1",
        "claim_id": "c2",
        "measurer_id": "m1",
        "state": "not_checked",
        "not_checked_reason": "unavailable_item",
    }
    result = _score(physical.PhysicalRegistration.model_validate(raw), _observation(), unchecked)
    assert result["registered_claims"] == 3 and result["measured_claims"] == 1
    assert result["counts"]["missing"] == result["counts"]["not_checked"] == 1
    assert result["within_tolerance_share_all_registered"] == 1 / 3
    assert result["rooms"][0]["all_registered_claims_measured"] is False


def test_empty_registration_has_undefined_rate_and_no_kpi_success() -> None:
    reg = physical.PhysicalRegistration(purpose="development_pilot", protocol_sha256=DIGEST)
    result = _score(reg)
    assert result["registered_rooms"] == result["registered_claims"] == 0
    assert result["within_tolerance_share_all_registered"] is None
    assert result["kpi_completion_certified"] is False


@pytest.mark.parametrize("value", [True, 50, 50.0, None, "NaN", "Infinity", "1e3", "0.0001", "1,5"])
def test_invalid_or_ambiguous_measurement_types_rejected(value: object) -> None:
    with pytest.raises(ValueError):
        _observations(_observation(measured_cm=value))


@pytest.mark.parametrize("field", ["uncertainty_cm", "tolerance_cm"])
def test_negative_uncertainty_and_tolerance_rejected(field: str) -> None:
    with pytest.raises(ValueError):
        if field == "uncertainty_cm":
            _observations(_observation(uncertainty_cm="-0.1"))
        else:
            _registration(tolerance_cm="-0.1")


@pytest.mark.parametrize("field", ["method", "uncertainty_cm", "evidence_sha256", "measured_cm"])
def test_measured_row_cannot_omit_required_evidence(field: str) -> None:
    row = _observation()
    del row[field]
    with pytest.raises(ValueError):
        _observations(row)


def test_not_checked_cannot_smuggle_measurements() -> None:
    with pytest.raises(ValueError):
        _observations(_observation(state="not_checked", not_checked_reason="not_attempted"))


@pytest.mark.parametrize("field", ["room_id", "claim_id", "measurer_id"])
def test_unregistered_observations_rejected(field: str) -> None:
    with pytest.raises(ValueError, match="unregistered"):
        _score(_registration(), _observation(**{field: "unknown"}))


def test_registration_hash_mismatch_rejected() -> None:
    with pytest.raises(ValueError, match="registration bytes"):
        physical.score_physical(
            _registration(), _observations(), registration_sha256="sha256:" + "b" * 64
        )


def test_duplicate_observations_cannot_hide_failed_first_measurement() -> None:
    with pytest.raises(ValueError, match="duplicate observation"):
        _observations(_observation(measured_cm="40"), _observation())


@pytest.mark.parametrize("duplicate", ["measurer", "room", "source", "room_bytes", "claim"])
def test_duplicate_registration_cannot_inflate_room_or_claim_count(duplicate: str) -> None:
    raw = _registration().model_dump(mode="json")
    room = raw["rooms"][0]
    if duplicate == "measurer":
        raw["measurer_ids"] *= 2
    elif duplicate == "claim":
        room["claims"] *= 2
    else:
        second = {
            **room,
            "id": "r2",
            "source_group": "source2",
            "room_sha256": "sha256:" + "b" * 64,
        }
        key = {"room": "id", "source": "source_group", "room_bytes": "room_sha256"}[duplicate]
        second[key] = room[key]
        raw["rooms"].append(second)
    with pytest.raises(ValueError):
        physical.PhysicalRegistration.model_validate(raw)


@pytest.mark.parametrize(
    "feature",
    ["furniture_height", "ceiling_height", "door_swing_space", "furniture_operation_travel"],
)
def test_tape_marks_do_not_prove_height_or_moving_geometry(feature: str) -> None:
    with pytest.raises(ValueError, match="tape marks"):
        _score(_registration(feature=feature), _observation())


def test_room_measurement_is_not_an_actual_furniture_measurement() -> None:
    with pytest.raises(ValueError, match="actual furniture"):
        _score(
            _registration(feature="furniture_operation_travel"),
            _observation(method="room_measurement"),
        )
    result = _score(
        _registration(feature="ceiling_height"), _observation(method="room_measurement")
    )
    assert result["counts"]["within_tolerance"] == 1


def test_actual_furniture_observation_is_reported_but_not_certified() -> None:
    result = _score(
        _registration(feature="furniture_height"), _observation(method="actual_furniture")
    )
    assert result["methods"] == {"actual_furniture": 1}
    assert result["registered_tape_measured_rooms"] == 0
    assert result["kpi_completion_certified"] is False


def test_cli_binds_actual_file_bytes_and_does_not_print_private_validation_values(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture,
) -> None:
    registration = tmp_path / "registration.json"
    observations = tmp_path / "observations.json"
    raw = _registration().model_dump_json().encode()
    registration.write_bytes(raw)
    value = _observations(_observation()).model_dump(mode="json")
    value["registration_sha256"] = sha256(raw)
    observations.write_text(json.dumps(value))
    monkeypatch.setattr(
        sys,
        "argv",
        ["physical", "--registration", str(registration), "--observations", str(observations)],
    )
    assert physical.main() == 0
    result = json.loads(capsys.readouterr().out)
    assert result["registration_sha256"] == sha256(raw)
    assert result["observations_sha256"] == sha256(observations.read_bytes())
    assert result["counts"]["within_tolerance"] == 1
    # Even a whitespace-only registration edit changes the exact study binding.
    registration.write_bytes(raw + b" ")
    assert physical.main() == 1
    captured = capsys.readouterr()
    assert not captured.out and "ValueError" in captured.err
    value["observations"][0]["measured_cm"] = "private-invalid-input"
    observations.write_text(json.dumps(value))
    assert physical.main() == 1
    assert "private-invalid-input" not in capsys.readouterr().err


def test_cli_rejects_duplicate_json_keys(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture,
) -> None:
    path = tmp_path / "registration.json"
    path.write_text('{"rooms":[],"rooms":[]}')
    monkeypatch.setattr(
        sys,
        "argv",
        ["physical", "--registration", str(path), "--observations", str(tmp_path / "absent.json")],
    )
    assert physical.main() == 1
    assert "ValueError" in capsys.readouterr().err
