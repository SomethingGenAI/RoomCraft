"""Authored synthetic inputs/packet attacks; no model, retailer or human results."""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

import pytest
from pydantic import ValidationError

from evaluation import explanations as ev
from evaluation.tests.test_alternatives_evaluation import _catalogue, _target
from roomcraft_schema import Obstacle, SlopedZone
from roomcraft_solver.checker import verify_plan
from roomcraft_solver.explanations import render_verification_explanation


@pytest.fixture
def case() -> ev.ExplanationCase:
    target, _ = _target(_catalogue())
    return ev.ExplanationCase(
        id="synthetic",
        room=target.room,
        plan=target.source,
        context=target.context,
        report=verify_plan(target.room, target.source, target.context),
    )


def _packet(case: ev.ExplanationCase) -> dict:
    return json.loads(
        json.dumps(
            asdict(render_verification_explanation(case.room, case.plan, case.context, case.report))
        )
    )


def _inputs(case: ev.ExplanationCase, packet: object) -> tuple:
    study = ev.ExplanationStudy(partition="dev", purpose="authored_smoke", cases=[case])
    digest = ev.sha256(study.model_dump_json().encode())
    batch = ev.ExplanationPackets(
        study_sha256=digest, packets=[ev.SavedExplanation(case_id=case.id, packet=packet)]
    )
    return study, batch, digest


def _score(case: ev.ExplanationCase, packet: object) -> dict:
    study, batch, digest = _inputs(case, packet)
    return ev.score_explanations(study, batch, study_sha256=digest)


def test_actual_verified_total_agrees(case: ev.ExplanationCase) -> None:
    result = _score(case, _packet(case))
    assert result["exact_packet_matches"] == 1
    assert result["expected_numeric_facts"] == 1
    assert result["numeric_fact_agreement"] == 1
    assert not result["kpi_completion_certified"]


@pytest.mark.parametrize(
    "field,value",
    [
        ("unit", "cm"),
        ("value", True),
        ("value", 10998.0),
        ("value", -10998),
        ("source", "violation"),
        ("code", "OVER_BUDGET"),
        ("items", ["some_other_item"]),
        ("target", "wrong_target"),
        ("text", "Verified total: €109,98."),
        ("text", "Verified total: €109.98. Spare width: ten centimetres."),
        ("text", "Verified total: €109.98. １０ cm available."),
        ("text", "Verified total: €109.98. This fits every room."),
    ],
)
def test_fact_identity_unit_type_and_text_tampering_fails(
    case: ev.ExplanationCase, field: str, value: object
) -> None:
    packet = _packet(case)
    packet["facts"][0][field] = value
    result = _score(case, packet)
    assert result["states"] == {"mismatch": 1}
    assert result["matched_numeric_facts"] == 0


@pytest.mark.parametrize(
    "change", ["header", "extra_header", "duplicate", "missing", "extra_number", "version"]
)
def test_packet_coverage_and_header_mutations_fail(case: ev.ExplanationCase, change: str) -> None:
    packet = _packet(case)
    if change == "header":
        packet["context_hash"] = "sha256:" + "0" * 64
    elif change == "extra_header":
        packet["verified_total_override"] = 0
    elif change == "duplicate":
        packet["facts"] *= 2
    elif change == "missing":
        packet["facts"] = []
    elif change == "extra_number":
        packet["message"] += " 20 cm."
    else:
        packet["renderer_version"] = "other_version"
    result = _score(case, packet)
    assert result["states"] == {"mismatch": 1}
    assert result["numeric_fact_agreement"] == 0


@pytest.mark.parametrize("state", ["missing", "stale", "forged", "incomplete", "over_budget"])
def test_renderer_states_and_non_numeric_denominators(case: ev.ExplanationCase, state: str) -> None:
    if state == "missing":
        case.report = None
    elif state == "stale":
        case.room.revision += 1
    elif state == "forged":
        case.report.total_cents += 1
    elif state == "incomplete":
        case.context.required_item_ids.append("missing_item")
        case.report = verify_plan(case.room, case.plan, case.context)
    else:
        case.plan.verification = None
        case.context.budget_cents = case.plan.budget_cents = case.report.total_cents - 1
        case.report = verify_plan(case.room, case.plan, case.context)
    packet = _packet(case)
    result = _score(case, packet)
    assert result["exact_packet_matches"] == 1
    assert result["registered_cases"] == 1
    assert result["numeric_fact_agreement"] == (1 if state == "over_budget" else None)
    if state == "over_budget":
        assert packet["facts"][0]["text"] == "Over budget by €0.01."


def test_missing_packet_is_preserved(case: ev.ExplanationCase) -> None:
    study, batch, digest = _inputs(case, _packet(case))
    batch.packets = []
    result = ev.score_explanations(study, batch, study_sha256=digest)
    assert result["registered_cases"] == 1
    assert result["states"] == {"missing": 1}
    assert result["expected_numeric_facts"] == 1
    assert result["numeric_fact_agreement"] == 0


@pytest.mark.parametrize("feature", ["ceiling", "obstacle", "slope"])
def test_geometric_amounts_are_bound_to_exact_diagnostics(
    case: ev.ExplanationCase, feature: str
) -> None:
    case.plan.verification = None
    selected = next(item for item in case.plan.items if item.id == "target")
    placement = next(p for p in case.plan.placements if p.item == selected.id)
    if feature == "ceiling":
        case.room.ceiling_height_cm = 1
    elif feature == "slope":
        case.room.sloped_zones.append(
            SlopedZone(id="slope", wall=0, low_height_cm=1, full_height_at_cm=1000)
        )
    else:
        case.room.obstacles.append(
            Obstacle(
                id="block",
                kind="pillar",
                x_cm=placement.x_cm + 1,
                y_cm=placement.y_cm + 1,
                w_cm=1,
                d_cm=1,
                height_cm=100,
            )
        )
    case.report = verify_plan(case.room, case.plan, case.context)
    packet = _packet(case)
    assert packet["state"] == "rejected"
    assert _score(case, packet)["numeric_fact_agreement"] == 1
    fact = next(f for f in packet["facts"] if f["value"] is not None)
    assert fact["template_id"].endswith("separation" if feature == "obstacle" else "height")
    fact["items"] = ["unrelated_item"]
    assert _score(case, packet)["states"] == {"mismatch": 1}


def test_source_changes_during_audit_suppress_aggregate_credit(
    case: ev.ExplanationCase, monkeypatch: pytest.MonkeyPatch
) -> None:
    identities = iter([{"code": "old"}, {"code": "new"}])
    monkeypatch.setattr(ev, "_reference_identity", lambda: next(identities))
    result = _score(case, _packet(case))
    assert not result["reference_code_unchanged"]
    assert result["exact_packet_matches"] == result["matched_numeric_facts"] == 0
    assert result["numeric_fact_agreement"] is None


def test_empty_study_has_no_rate() -> None:
    study = ev.ExplanationStudy(partition="dev", purpose="authored_smoke", cases=[])
    digest = ev.sha256(study.model_dump_json().encode())
    batch = ev.ExplanationPackets(study_sha256=digest, packets=[])
    result = ev.score_explanations(study, batch, study_sha256=digest)
    assert result["numeric_fact_agreement"] is None
    assert result["registered_cases"] == 0
    assert result["exact_packet_agreement"] is None
    assert not result["all_registered_packets_match"]


@pytest.mark.parametrize("reference", ["missing_report", "stale", "incomplete", "qualitative"])
@pytest.mark.parametrize("attack", ["extra_fact", "message", "word_number", "missing"])
def test_failed_zero_numeric_case_prevents_perfect_mixed_batch(
    case: ev.ExplanationCase, reference: str, attack: str
) -> None:
    second = case.model_copy(deep=True, update={"id": "second"})
    second.plan.verification = None
    if reference == "missing_report":
        second.report = None
    elif reference == "stale":
        second.room.revision += 1
    elif reference == "incomplete":
        second.context.required_item_ids.append("missing_item")
        second.report = verify_plan(second.room, second.plan, second.context)
    else:
        second.plan.placements = [p for p in second.plan.placements if p.item != "target"]
        second.report = verify_plan(second.room, second.plan, second.context)
    study, batch, _ = _inputs(case, _packet(case))
    study.cases.append(second)
    digest = ev.sha256(study.model_dump_json().encode())
    batch.study_sha256 = digest
    second_packet = _packet(second)
    assert not any(f["value"] is not None for f in second_packet["facts"])
    if attack == "extra_fact":
        second_packet["facts"].append(_packet(case)["facts"][0])
    elif attack == "message":
        second_packet["message"] += " Available width: 999 cm."
    elif attack == "word_number":
        second_packet["message"] += " Available width: ten centimetres."
    if attack != "missing":
        batch.packets.append(ev.SavedExplanation(case_id=second.id, packet=second_packet))
    result = ev.score_explanations(study, batch, study_sha256=digest)
    assert result["expected_numeric_facts"] == result["matched_numeric_facts"] == 1
    assert result["numeric_fact_agreement"] is None
    assert result["failed_packets_without_numeric_reference"] == 1
    assert result["exact_packet_agreement"] == 0.5
    assert not result["all_registered_packets_match"]


def test_reference_exception_is_not_a_correct_empty_packet(
    case: ev.ExplanationCase, monkeypatch: pytest.MonkeyPatch
) -> None:
    packet = _packet(case)

    def broken(*args: object, **kwargs: object) -> None:
        raise RuntimeError("private checker detail")

    monkeypatch.setattr(ev, "verify_plan", broken)
    result = _score(case, packet)
    assert result["reference_audit_errors"] == 1
    assert result["numeric_fact_agreement"] is None
    assert "private checker detail" not in json.dumps(result)


def test_batch_identity_duplicate_and_unknown_cases_rejected(case: ev.ExplanationCase) -> None:
    study, batch, digest = _inputs(case, _packet(case))
    with pytest.raises(ValueError, match="different study"):
        ev.score_explanations(study, batch, study_sha256=ev.sha256(b"different"))
    batch.packets.append(batch.packets[0].model_copy(deep=True))
    with pytest.raises(ValidationError, match="duplicate"):
        ev.score_explanations(study, batch, study_sha256=digest)
    batch.packets = [batch.packets[0]]
    batch.packets[0].case_id = "unknown_case"
    with pytest.raises(ValueError, match="unregistered"):
        ev.score_explanations(study, batch, study_sha256=digest)


def test_cli_binds_exact_files_and_does_not_echo_invalid_inputs(
    case: ev.ExplanationCase,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    study, batch, _ = _inputs(case, _packet(case))
    study_path, packets_path = tmp_path / "study.json", tmp_path / "packets.json"
    study_path.write_text(study.model_dump_json())
    packets_path.write_text(batch.model_dump_json())
    monkeypatch.setattr(
        ev.sys, "argv", ["explanations", "--study", str(study_path), "--packets", str(packets_path)]
    )
    assert ev.main() == 0
    result = json.loads(capsys.readouterr().out)
    assert result["exact_packet_matches"] == 1
    assert result["packets_sha256"] == ev.sha256(packets_path.read_bytes())
    study_path.write_text('{"personal_data":"must-not-echo"}')
    assert ev.main() == 1
    captured = capsys.readouterr()
    assert "must-not-echo" not in captured.err + captured.out
