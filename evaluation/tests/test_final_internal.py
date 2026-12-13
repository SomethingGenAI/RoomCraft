"""Authored temporary seals only; actual A engine, renderer, service and independent audits."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest

from api.tests.catalogue_fixtures import NOW
from evaluation import explanations, freeze
from evaluation import final_internal as final
from evaluation.alternatives import DevelopmentRegistry
from evaluation.dataset import allocate_sources, sha256
from evaluation.final import EngineRequest, RoomEngineExpectations
from evaluation.tests.test_alternatives_evaluation import _catalogue, _target
from roomcraft_schema.catalogue import CatalogueFile


def _json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value))


@pytest.fixture
def prepared(tmp_path: Path) -> tuple[Path, freeze.FreezeIndex, dict]:
    return _prepare(tmp_path, _catalogue())


def _prepare(tmp_path: Path, catalogue: CatalogueFile) -> tuple[Path, freeze.FreezeIndex, dict]:
    root = tmp_path / "private"
    split = allocate_sources("authored-internal-tests-only")
    inventory = freeze.EvaluationCase(
        id="fixture",
        kind="room",
        partition="held_out",
        source_group=split.held_out[0],
        origin="dataset_derived_synthetic",
        input_path="room.json",
        expected_path="expected.json",
        provenance_path="provenance.json",
        budgets_cents=[25000, 50000, 90000],
    )
    language_cases = [
        freeze.EvaluationCase(
            id=f"wish_{partition}",
            kind="wish",
            partition=partition,
            source_group=f"authored_{partition}",
            origin="authored_language",
            input_path=f"{partition}/wish.json",
            expected_path=f"{partition}/expected.json",
            provenance_path=f"{partition}/provenance.json",
        )
        for partition in ("dev", "held_out")
    ]
    index = freeze.FreezeIndex(
        scope="partial", source_split=split, cases=[inventory, *language_cases]
    )
    for case in language_cases:
        _json(root / case.input_path, {"text": "Authored wish " + case.id})
        _json(root / case.expected_path, {"ungraded": True})
        _json(root / case.provenance_path, {"source": "Authored temporary fixture"})
    target, vectors = _target(catalogue)
    requests = []
    for budget in inventory.budgets_cents:
        context = target.context.model_copy(deep=True)
        context.budget_cents = budget
        selection = target.source.model_copy(deep=True)
        selection.budget_cents = budget
        selection.placements = []
        selection.verification = None
        selection.delivery = None
        requests.append(EngineRequest(budget_cents=budget, selection=selection, context=context))
    settings = final.FrozenInternalRoom(
        purpose="authored_smoke",
        provenance="Invented test-only facts and approvals.",
        source_limits=target.limits.solve,
        alternatives=final.FrozenAlternativeConfiguration(
            catalogue=catalogue,
            vectors=vectors,
            as_of=NOW,
            limits=target.limits,
        ),
        requests=[
            final.FrozenInternalRequest(budget_cents=b, alternative_targets=["target"])
            for b in inventory.budgets_cents
        ],
    )
    _json(root / "room.json", {"room": target.room.model_dump(mode="json")})
    _json(root / "expected.json", RoomEngineExpectations(requests=requests).model_dump(mode="json"))
    provenance = {
        "source": "Authored fixture, never real held-out data.",
        "internal_checks": settings.model_dump(mode="json"),
    }
    _json(root / "provenance.json", provenance)
    return root, index, provenance


def run(prepared: tuple, tmp_path: Path) -> tuple[dict, Path]:
    root, index, _ = prepared
    digest = freeze.seal(root, index)
    output = tmp_path / "output"
    result = final.run_final_internal(
        root,
        root / "freeze-manifest.json",
        expected_sha256=digest,
        final_evaluation_request="Authored test authorization",
        output=output,
    )
    return result, output


def test_actual_engine_explanations_and_alternatives(
    prepared: tuple[Path, freeze.FreezeIndex, dict], tmp_path: Path
) -> None:
    result, output = run(prepared, tmp_path)
    summary = result["summary"]
    assert summary["partition"] == "held_out"
    assert summary["evidence_valid"]
    assert summary["registered_room_budget_slots"] == 3
    assert summary["slot_states"] == {"evaluated": 3}
    assert summary["explanations"]["all_registered_packets_match"]
    assert summary["explanations"]["numeric_fact_agreement"] == 1
    assert summary["alternatives"]["registered_targets"] == 3
    assert summary["alternatives"]["independently_valid_cheaper_offers"] == 9
    assert summary["alternatives"]["distinct_source_products"] == 1
    assert summary["alternatives"]["style_missing_offer_ratings"] == 9
    assert not summary["alternatives"]["twenty_product_study_completed"]
    assert summary["human_ratings"] is None
    assert summary["model_calls"] == 0
    record = json.loads((output / "manifest.json").read_text())
    assert result["run_sha256"] == sha256((output / "manifest.json").read_bytes())
    for name, digest in record["files"].items():
        assert sha256((output / name).read_bytes()) == digest
    assert len((output / "slots.jsonl").read_text().splitlines()) == 3
    saved = json.loads((output / "explanations/room_0_budget_0/study.json").read_text())
    assert saved["partition"] == "held_out"
    with pytest.raises(ValueError):
        explanations.ExplanationStudy.model_validate(saved)
    study = final.FrozenExplanationStudy.model_validate(saved)
    with pytest.raises(ValueError):
        explanations.score_explanations(
            study,
            explanations.ExplanationPackets(study_sha256=sha256(b"test"), packets=[]),
            study_sha256=sha256(b"test"),
        )
    with pytest.raises(ValueError):
        DevelopmentRegistry.model_validate({"partition": "held_out"})


def test_guard_denies_before_any_frozen_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def forbidden(*args: object, **kwargs: object) -> None:
        pytest.fail("authorization/digest failure must precede reads")

    monkeypatch.setattr(freeze, "_read", forbidden)
    with pytest.raises(PermissionError):
        final.run_final_internal(
            tmp_path,
            tmp_path / "absent.json",
            expected_sha256="sha256:" + "0" * 64,
            final_evaluation_request="",
            output=tmp_path / "output",
        )
    assert not (tmp_path / "output").exists()


@pytest.mark.parametrize(
    "changed", ["room.json", "provenance.json", "expected.json", "freeze-manifest.json"]
)
def test_tampering_rejected_before_engine(
    prepared: tuple[Path, freeze.FreezeIndex, dict],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    changed: str,
) -> None:
    root, index, _ = prepared
    digest = freeze.seal(root, index)
    with (root / changed).open("a") as stream:
        stream.write(" ")
    monkeypatch.setattr(final, "_evaluate_room", lambda *a, **k: pytest.fail("changed freeze ran"))
    with pytest.raises(ValueError):
        final.run_final_internal(
            root,
            root / "freeze-manifest.json",
            expected_sha256=digest,
            final_evaluation_request="authored test",
            output=tmp_path / "output",
        )
    assert not (tmp_path / "output").exists()


def test_uses_captured_bytes_after_original_changes(
    prepared: tuple[Path, freeze.FreezeIndex, dict], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    original = final.load_verified_frozen

    def changed(*args: object, **kwargs: object) -> object:
        captured = original(*args, **kwargs)
        (prepared[0] / "expected.json").write_text("{}")
        (prepared[0] / "provenance.json").write_text("{}")
        return captured

    monkeypatch.setattr(final, "load_verified_frozen", changed)
    result, output = run(prepared, tmp_path)
    assert result["summary"]["explanations"]["all_registered_packets_match"]
    assert json.loads((output / "frozen/provenance.json").read_text())["internal_checks"]


@pytest.mark.parametrize(
    "mutation",
    [
        "limits_missing",
        "catalogue_missing",
        "bad_vector",
        "wrong_count",
        "as_of_missing",
        "unexpected_setting",
    ],
)
def test_invalid_settings_preserve_registered_target_counts(
    prepared: tuple[Path, freeze.FreezeIndex, dict], tmp_path: Path, mutation: str
) -> None:
    root, _, data = prepared
    settings = data["internal_checks"]
    if mutation == "limits_missing":
        del settings["source_limits"]["random_seed"]
    elif mutation == "catalogue_missing":
        del settings["alternatives"]["catalogue"]
    elif mutation == "bad_vector":
        settings["alternatives"]["vectors"]["space"]["dimensions"] = 0
    elif mutation == "wrong_count":
        settings["alternatives"]["limits"]["max_results"] = 2
    elif mutation == "as_of_missing":
        del settings["alternatives"]["as_of"]
    else:
        settings["source_limits"]["new_setting"] = "bad"
    _json(root / "provenance.json", data)
    result, _ = run(prepared, tmp_path)
    summary = result["summary"]
    assert summary["registered_room_budget_slots"] == 3
    assert summary["slot_states"] == {"invalid_registration": 3}
    assert summary["alternatives"]["registered_targets"] == 3
    assert summary["explanations"]["numeric_fact_agreement"] is None
    assert summary["explanations"]["exact_packet_agreement_all_slots"] == 0


def test_missing_internal_registration_is_not_zero_case_success(
    prepared: tuple[Path, freeze.FreezeIndex, dict], tmp_path: Path
) -> None:
    root, _, data = prepared
    del data["internal_checks"]
    _json(root / "provenance.json", data)
    result, _ = run(prepared, tmp_path)
    summary = result["summary"]
    assert summary["registered_room_budget_slots"] == 3
    assert summary["slots_with_unknown_target_registration"] == 3
    assert not summary["explanations"]["all_registered_packets_match"]
    assert summary["explanations"]["numeric_fact_agreement"] is None


def test_actual_infeasible_sources_retain_alternative_denominator(
    prepared: tuple[Path, freeze.FreezeIndex, dict], tmp_path: Path
) -> None:
    root, _, _ = prepared
    expected = json.loads((root / "expected.json").read_text())
    for request in expected["requests"]:
        request["context"]["products"]["test_product"]["height_cm"] = 300
        for item in request["selection"]["items"]:
            item["snapshot"]["height_cm"] = 300
    _json(root / "expected.json", expected)
    result, _ = run(prepared, tmp_path)
    summary = result["summary"]
    assert summary["slot_states"] == {"source_unavailable": 3}
    assert summary["alternatives"]["registered_targets"] == 3
    assert summary["alternatives"]["distinct_source_products"] == 1
    assert summary["alternatives"]["independently_valid_cheaper_offers"] == 0
    assert summary["explanations"]["audited_cases"] == 0


@pytest.mark.parametrize("source_behavior", ["raise", "missing"])
def test_source_runner_errors_and_missing_rows_survive(
    prepared: tuple[Path, freeze.FreezeIndex, dict],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    source_behavior: str,
) -> None:
    def failed(*args: object, **kwargs: object) -> object:
        if source_behavior == "raise":
            raise RuntimeError("private error")
        return []

    monkeypatch.setattr(final, "_evaluate_room", failed)
    result, output = run(prepared, tmp_path)
    assert result["summary"]["slot_states"] == {"source_unavailable": 3}
    assert result["summary"]["alternatives"]["registered_targets"] == 3
    assert "private error" not in (output / "slots.jsonl").read_text()


def test_changed_numeric_packet_fails_independent_audit(
    prepared: tuple[Path, freeze.FreezeIndex, dict], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    original = final.render_verification_explanation

    def changed(*args: object, **kwargs: object) -> object:
        return replace(original(*args, **kwargs), message="Invented amount 999")

    monkeypatch.setattr(final, "render_verification_explanation", changed)
    result, output = run(prepared, tmp_path)
    assert result["summary"]["slot_states"] == {"explanation_failed": 3}
    assert result["summary"]["explanations"]["exact_packet_matches"] == 0
    assert result["summary"]["alternatives"]["independently_valid_cheaper_offers"] == 9
    assert "Invented amount" in (output / "explanations/room_0_budget_0/packet.json").read_text()


def test_renderer_error_does_not_skip_alternatives(
    prepared: tuple[Path, freeze.FreezeIndex, dict], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def failure(*args: object, **kwargs: object) -> None:
        raise RuntimeError("private renderer error")

    monkeypatch.setattr(final, "render_verification_explanation", failure)
    result, _ = run(prepared, tmp_path)
    assert result["summary"]["slot_states"] == {"explanation_error": 3}
    assert result["summary"]["alternatives"]["registered_targets"] == 3


def test_service_error_keeps_targets(
    prepared: tuple[Path, freeze.FreezeIndex, dict], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def failure(*args: object, **kwargs: object) -> None:
        raise RuntimeError("private service error")

    monkeypatch.setattr(final, "find_similar_for_less", failure)
    result, output = run(prepared, tmp_path)
    summary = result["summary"]
    assert summary["alternatives"]["target_states"] == {"evaluation_error": 3}
    assert summary["alternatives"]["distinct_source_products"] == 1
    assert "private service error" not in (output / "alternatives.json").read_text()


def test_runtime_identity_drift_suppresses_positive_credit(
    prepared: tuple[Path, freeze.FreezeIndex, dict], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = iter([{"phase": "before"}, {"phase": "after"}])
    monkeypatch.setattr(final, "_identity", lambda: next(calls))
    result, _ = run(prepared, tmp_path)
    summary = result["summary"]
    assert not summary["evidence_valid"]
    assert summary["explanations"]["exact_packet_matches"] is None
    assert summary["alternatives"]["independently_valid_cheaper_offers"] is None


def test_unselected_alternative_check_is_explicit_zero_targets(
    prepared: tuple[Path, freeze.FreezeIndex, dict], tmp_path: Path
) -> None:
    root, _, data = prepared
    settings = data["internal_checks"]
    settings["alternatives"] = None
    for request in settings["requests"]:
        request["alternative_targets"] = []
    _json(root / "provenance.json", data)
    result, _ = run(prepared, tmp_path)
    assert result["summary"]["explanations"]["all_registered_packets_match"]
    assert result["summary"]["alternatives"]["registered_targets"] == 0
    assert not result["summary"]["alternatives"]["twenty_product_study_completed"]


def test_unknown_target_cannot_become_verified_offer(
    prepared: tuple[Path, freeze.FreezeIndex, dict], tmp_path: Path
) -> None:
    root, _, data = prepared
    for request in data["internal_checks"]["requests"]:
        request["alternative_targets"] = ["absent"]
    _json(root / "provenance.json", data)
    result, _ = run(prepared, tmp_path)
    assert result["summary"]["alternatives"]["registered_targets"] == 3
    assert result["summary"]["alternatives"]["independently_valid_cheaper_offers"] == 0
    assert result["summary"]["alternatives"]["target_states"] == {"evaluation_error": 3}


def test_new_output_required(
    prepared: tuple[Path, freeze.FreezeIndex, dict], tmp_path: Path
) -> None:
    (tmp_path / "output").mkdir()
    with pytest.raises(ValueError, match="new nonsymlink"):
        run(prepared, tmp_path)


def test_wrong_digest_rejects_before_artifact_reads(
    prepared: tuple[Path, freeze.FreezeIndex, dict],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root, index, _ = prepared
    freeze.seal(root, index)
    original = freeze._read
    reads = []

    def read(parent: Path, name: str) -> tuple:
        reads.append(name)
        assert name == freeze.MANIFEST_NAME
        return original(parent, name)

    monkeypatch.setattr(freeze, "_read", read)
    with pytest.raises(ValueError, match="recorded digest"):
        final.run_final_internal(
            root,
            root / freeze.MANIFEST_NAME,
            expected_sha256="sha256:" + "0" * 64,
            final_evaluation_request="Authored test authorization",
            output=tmp_path / "output",
        )
    assert reads == [freeze.MANIFEST_NAME]
    assert not (tmp_path / "output").exists()


def test_non_room_inventory_remains_explicitly_unevaluated(
    prepared: tuple[Path, freeze.FreezeIndex, dict],
    tmp_path: Path,
) -> None:
    _, output = run(prepared, tmp_path)
    metadata = json.loads((output / "run.json").read_text())
    assert metadata["non_room_cases_not_evaluated"] == ["wish_held_out"]
    assert not (output / "frozen/dev/wish.json").exists()


@pytest.mark.parametrize("mutation", ["missing", "duplicate", "invalid", "wrong_budget"])
def test_partial_registration_retains_known_targets_and_unknown_counts(
    prepared: tuple[Path, freeze.FreezeIndex, dict],
    tmp_path: Path,
    mutation: str,
) -> None:
    root, _, data = prepared
    requests = data["internal_checks"]["requests"]
    unknown = 1
    if mutation == "missing":
        requests.pop()
    elif mutation == "duplicate":
        requests[2] = requests[0]
        unknown = 2
    elif mutation == "invalid":
        requests[2]["alternative_targets"] = ["target", "target"]
    else:
        requests[2]["budget_cents"] = 100000
    _json(root / "provenance.json", data)
    result, _ = run(prepared, tmp_path)
    summary = result["summary"]
    assert summary["registered_room_budget_slots"] == 3
    assert summary["slot_states"] == {"invalid_registration": 3}
    assert summary["slots_with_unknown_target_registration"] == unknown
    assert summary["alternatives"]["registered_targets"] == 3 - unknown
    assert summary["explanations"]["numeric_fact_agreement"] is None


@pytest.mark.parametrize("mutation", ["absent", "stale", "wrong_space"])
def test_unusable_ranking_source_cannot_create_offers(
    prepared: tuple[Path, freeze.FreezeIndex, dict],
    tmp_path: Path,
    mutation: str,
) -> None:
    root, _, data = prepared
    vectors = data["internal_checks"]["alternatives"]["vectors"]
    if mutation == "absent":
        del vectors["vectors"]["test_product"]
    elif mutation == "stale":
        vectors["vectors"]["test_product"]["source_hash"] = "sha256:" + "0" * 64
    else:
        vectors["space"]["dimensions"] = 3
    _json(root / "provenance.json", data)
    result, _ = run(prepared, tmp_path)
    summary = result["summary"]
    assert summary["explanations"]["all_registered_packets_match"]
    assert summary["alternatives"]["registered_targets"] == 3
    assert summary["alternatives"]["service_statuses"] == {"invalid_input": 3}
    assert summary["alternatives"]["independently_valid_cheaper_offers"] == 0


def test_service_input_mutation_suppresses_offers_without_changing_later_slots(
    prepared: tuple[Path, freeze.FreezeIndex, dict],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original = final.find_similar_for_less

    def changed(*args: object, **kwargs: object) -> object:
        result = original(*args, **kwargs)
        args[1].budget_cents += 1
        return result

    monkeypatch.setattr(final, "find_similar_for_less", changed)
    result, output = run(prepared, tmp_path)
    summary = result["summary"]
    assert summary["alternatives"]["registered_targets"] == 3
    assert summary["alternatives"]["reported_offers"] == 9
    assert summary["alternatives"]["independently_valid_cheaper_offers"] == 0
    assert summary["alternatives"]["target_states"] == {"audit_failed": 3}
    assert summary["explanations"]["all_registered_packets_match"]
    rows = json.loads((output / "alternatives.json").read_text())
    assert all("service_mutated_input" in row["audit_issues"] for row in rows)


def test_malformed_service_result_retains_raw_evidence(
    prepared: tuple[Path, freeze.FreezeIndex, dict],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original = final.find_similar_for_less

    def changed(*args: object, **kwargs: object) -> object:
        result = original(*args, **kwargs)
        result.reason = ""
        result.status = "invalid-status"
        return result

    monkeypatch.setattr(final, "find_similar_for_less", changed)
    result, output = run(prepared, tmp_path)
    assert result["summary"]["alternatives"]["target_states"] == {"evaluation_error": 3}
    assert result["summary"]["alternatives"]["independently_valid_cheaper_offers"] == 0
    raw = json.loads((output / "alternatives/room_0_budget_0_target_0/raw.json").read_text())
    assert raw["status"] == "invalid-status"


def test_output_symlink_refused(
    prepared: tuple[Path, freeze.FreezeIndex, dict],
    tmp_path: Path,
) -> None:
    (tmp_path / "output").symlink_to(tmp_path / "not_created")
    with pytest.raises(ValueError, match="new nonsymlink"):
        run(prepared, tmp_path)
    assert not (tmp_path / "not_created").exists()


@pytest.mark.parametrize("service_status", ["complete", "limited", "invalid_input", "error"])
def test_cli_exits_distinguish_honest_limited_search_from_service_failure(
    monkeypatch: pytest.MonkeyPatch,
    service_status: str,
) -> None:
    result = {
        "summary": {
            "evidence_valid": True,
            "explanations": {"all_registered_packets_match": True},
            "alternatives": {
                "target_states": {"evaluated": 3},
                "service_statuses": {service_status: 3},
            },
        }
    }
    monkeypatch.setattr(final, "run_final_internal", lambda *a, **k: result)
    monkeypatch.setattr(
        final.sys,
        "argv",
        [
            "final-internal",
            "--root",
            "unused",
            "--manifest",
            "unused",
            "--output",
            "unused",
            "--expected-sha256",
            "unused",
            "--final-evaluation-request",
            "Authored test only",
        ],
    )
    assert final.main() == int(service_status in {"invalid_input", "error"})


def test_cli_denied_request_fails_without_output(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        final.sys,
        "argv",
        [
            "final-internal",
            "--root",
            str(tmp_path),
            "--manifest",
            str(tmp_path / "missing.json"),
            "--output",
            str(tmp_path / "output"),
            "--expected-sha256",
            "unused",
            "--final-evaluation-request",
            "",
        ],
    )
    assert final.main() == 1
    assert not (tmp_path / "output").exists()


def test_renderer_cannot_mutate_reference_inputs_or_alternative_source(
    prepared: tuple[Path, freeze.FreezeIndex, dict],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original = final.render_verification_explanation

    def changed(*args: object, **kwargs: object) -> object:
        args[1].budget_cents += 1
        return original(*args, **kwargs)

    monkeypatch.setattr(final, "render_verification_explanation", changed)
    result, _ = run(prepared, tmp_path)
    summary = result["summary"]
    assert summary["slot_states"] == {"explanation_failed": 3}
    assert summary["explanations"]["exact_packet_matches"] == 0
    assert summary["alternatives"]["independently_valid_cheaper_offers"] == 9
