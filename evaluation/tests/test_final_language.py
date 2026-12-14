"""Authored temporary seals and invented replies; no real frozen data or model outputs."""

import json
from pathlib import Path

import pytest

from evaluation import final_language as final
from evaluation import freeze, language
from evaluation.dataset import allocate_sources


def _prepare(
    tmp_path: Path,
    *,
    wishes: int = 1,
    edits: int = 1,
    invalid: bool = False,
    final_case_id: str | None = None,
    final_source_group: str | None = None,
) -> tuple:
    root = tmp_path.resolve() / "seal"
    cases = []
    for partition, kind, count in (
        ("dev", "wish", 1),
        ("held_out", "wish", wishes),
        ("held_out", "edit", edits),
    ):
        for i in range(count):
            name = f"{partition}_{kind}_{i}"
            if partition == "held_out" and kind == "wish" and final_case_id is not None:
                name = final_case_id
            row = freeze.EvaluationCase(
                id=name,
                partition=partition,
                kind=kind,
                source_group=final_source_group
                if partition == "held_out" and kind == "wish" and final_source_group is not None
                else name,
                origin="authored_language",
                input_path=f"{name}/input.json",
                expected_path=f"{name}/expected.json",
                provenance_path=f"{name}/provenance.json",
            )
            context = {
                "budget_cents": 40000,
                "items": [
                    {
                        "id": "desk",
                        "category": "desk",
                        "source": "catalogue",
                        "role": "optional",
                        "pinned": False,
                    }
                ],
                "opening_ids": [],
            }
            expected = (
                dict(
                    outcome="interpret",
                    room_uses=["study"],
                    required_categories=["desk"],
                    optional_categories=[],
                    owned_item_ids=[],
                    style_tags=[],
                    disliked_tags=[],
                    requested_budget_cents=None,
                    issues=[],
                )
                if kind == "wish"
                else dict(
                    outcome="interpret",
                    operation="pin",
                    target_id="desk",
                    category=None,
                    selection_criteria=[],
                    style_tags=[],
                    preferences=[],
                    requested_budget_cents=None,
                    issues=[],
                )
            )
            labels = dict(
                version="language-expectations-1",
                expected=expected,
                label_notes="Authored software test only.",
                label_review="pending",
            )
            if invalid and partition == "held_out" and kind == "wish":
                labels["expected"]["requested_budget_cents"] = "PRIVATE_INVALID"
            for relative, value in {
                row.input_path: {
                    "text": f"Authored {name}: "
                    + ("A study desk." if kind == "wish" else "Pin my desk."),
                    "context": context,
                },
                row.expected_path: labels,
                row.provenance_path: {"source": "Authored temporary test; no real data read."},
            }.items():
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(value))
            cases.append(row)
    index = freeze.FreezeIndex(
        scope="partial", source_split=allocate_sources("final-language-unit-only"), cases=cases
    )
    digest = freeze.seal(root, index)
    return root, digest, index


def _run(prepared: tuple, output: Path, **kwargs: object) -> dict:
    root, digest, _ = prepared
    return final.run_final_language(
        root,
        root / freeze.MANIFEST_NAME,
        expected_sha256=digest,
        final_evaluation_request="Authored unit test permission only",
        output=output,
        **kwargs,
    )


def _predictions(prepared: tuple, report: dict, path: Path) -> Path:
    root, digest, index = prepared
    rows = {row["case_id"]: row for row in report["cases"]}
    records = []
    for case in index.cases:
        if case.partition != "held_out":
            continue
        expected = json.loads((root / case.expected_path).read_text())["expected"]
        records.append(
            {
                "case_id": case.id,
                "input_sha256": rows[case.id]["input_sha256"],
                "raw_response": json.dumps(expected),
            }
        )
    path.write_text(
        json.dumps(
            {
                "version": "language-final-predictions-1",
                "freeze_sha256": digest,
                "suite_sha256": report["suite_sha256"],
                "predictions": records,
            }
        )
    )
    return path


def test_missing_keeps_denominators_and_truthful_scope(tmp_path: Path) -> None:
    prepared = _prepare(tmp_path)
    report = _run(prepared, tmp_path / "missing")
    assert report["partition"] == "held_out"
    assert report["registered_language_cases"] == 2
    assert report["evidence_valid"] and not report["evaluation_complete"]
    assert not report["kpi_completion_certified"] and not report["execution_success_assessed"]
    assert report["label_review_counts"] == {"pending": 2}
    for kind in ("wish", "edit"):
        assert report["summary"][kind]["registered_cases"] == 1
        assert report["summary"][kind]["status_counts"]["missing"] == 1
        assert report["summary"][kind]["micro_field_accuracy_all_cases"] == 0
    assert not (tmp_path / "missing/sealed-artifacts/dev_wish_0").exists()


@pytest.mark.parametrize(
    ("case_id", "source_group"),
    [("Wish_A1", "Test group 1"), ("x" * 100, "g" * 100), ("123_CASE", "group with spaces")],
)
def test_all_frozen_identity_constraints_survive_saved_grading(
    tmp_path: Path, case_id: str, source_group: str
) -> None:
    prepared = _prepare(tmp_path, final_case_id=case_id, final_source_group=source_group)
    missing = _run(prepared, tmp_path / "missing")
    path = _predictions(prepared, missing, tmp_path / "replies.json")
    report = _run(prepared, tmp_path / "out", predictions_path=path)
    assert report["evaluation_complete"]
    assert next(r for r in report["cases"] if r["case_id"] == case_id)["whole_answer_match"]
    for name in ("id", "source_group"):
        assert (
            final._HeldOutCase.model_json_schema()["properties"][name]
            == freeze.EvaluationCase.model_json_schema()["properties"][name]
        )


def test_eighty_cases_and_saved_raw_bytes_are_supported(tmp_path: Path) -> None:
    prepared = _prepare(tmp_path, wishes=40, edits=40)
    missing = _run(prepared, tmp_path / "missing")
    path = _predictions(prepared, missing, tmp_path / "replies.json")
    report = _run(prepared, tmp_path / "scored", predictions_path=path)
    assert report["evaluation_complete"]
    assert all(row["whole_answer_match"] for row in report["cases"])
    assert report["summary"]["wish"]["registered_cases"] == 40
    assert report["summary"]["edit"]["registered_cases"] == 40
    assert (tmp_path / "scored/predictions.json").read_bytes() == path.read_bytes()
    assert report["caller_supplied_provenance"] is None
    assert not report["kpi_completion_certified"]


def test_gate_denies_before_any_artifact_or_prediction_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def forbidden(*args: object, **kwargs: object) -> None:
        pytest.fail("unauthorized file read")

    monkeypatch.setattr(final, "_code_identity", forbidden)
    monkeypatch.setattr(final, "load_verified_frozen", forbidden)
    monkeypatch.setattr(final, "_read", forbidden)
    with pytest.raises(PermissionError):
        final.run_final_language(
            tmp_path,
            tmp_path / "missing",
            expected_sha256="bad",
            final_evaluation_request=" ",
            output=tmp_path / "out",
            predictions_path=tmp_path / "private",
        )
    assert not (tmp_path / "out").exists()


def test_tampered_seal_and_existing_output_are_refused(tmp_path: Path) -> None:
    prepared = _prepare(tmp_path)
    _run(prepared, tmp_path / "out")
    with pytest.raises(ValueError, match="new"):
        _run(prepared, tmp_path / "out")
    root, _, _ = prepared
    with (root / "held_out_wish_0/input.json").open("a") as stream:
        stream.write(" ")
    with pytest.raises(ValueError, match="changed"):
        _run(prepared, tmp_path / "tampered")
    assert not (tmp_path / "tampered").exists()


def test_invalid_frozen_labels_keep_fields_and_do_not_echo_content(tmp_path: Path) -> None:
    report = _run(_prepare(tmp_path, invalid=True), tmp_path / "out")
    summary = report["summary"]["wish"]
    assert summary["status_counts"]["invalid_frozen_case"] == 1
    assert summary["fields_total"] == len(language.WishAnswer.model_fields)
    assert summary["micro_field_accuracy_all_cases"] == 0
    assert summary["nonempty_expected_field_accuracy"] is None
    assert not report["evaluation_complete"]
    assert "PRIVATE_INVALID" not in json.dumps(report)


@pytest.mark.parametrize("change", ["freeze", "suite", "unknown", "duplicate", "malformed"])
def test_invalid_prediction_batches_retain_all_rows_without_credit(
    tmp_path: Path, change: str
) -> None:
    prepared = _prepare(tmp_path)
    missing = _run(prepared, tmp_path / "missing")
    path = _predictions(prepared, missing, tmp_path / "replies.json")
    data = json.loads(path.read_text())
    if change in {"freeze", "suite"}:
        data[change + "_sha256"] = "sha256:" + "a" * 64
    elif change == "unknown":
        data["predictions"][0]["case_id"] = "unknown"
    elif change == "duplicate":
        data["predictions"].append(data["predictions"][0])
    path.write_text("PRIVATE_BAD_JSON" if change == "malformed" else json.dumps(data))
    report = _run(prepared, tmp_path / "invalid", predictions_path=path)
    assert report["prediction_batch_error_type"]
    assert len(report["cases"]) == 2
    assert not report["evidence_valid"]
    assert all(row["fields_correct"] == 0 for row in report["cases"])
    assert report["summary"]["wish"]["micro_field_accuracy_all_cases"] is None
    assert "PRIVATE_BAD_JSON" not in json.dumps(report)


def test_unsafe_and_malformed_replies_are_measured_failures(tmp_path: Path) -> None:
    prepared = _prepare(tmp_path)
    missing = _run(prepared, tmp_path / "missing")
    path = _predictions(prepared, missing, tmp_path / "replies.json")
    data = json.loads(path.read_text())
    data["predictions"][0]["raw_response"] = '{"placements": []}'
    data["predictions"][1]["raw_response"] = "not JSON"
    path.write_text(json.dumps(data))
    report = _run(prepared, tmp_path / "out", predictions_path=path)
    assert report["evaluation_complete"]
    assert {r["status"] for r in report["cases"]} == {"unsafe_interpretation", "malformed"}
    assert not any(r["fields_correct"] for r in report["cases"])


def test_empty_kind_is_undefined_and_dev_reader_remains_strict(tmp_path: Path) -> None:
    prepared = _prepare(tmp_path, edits=0)
    report = _run(prepared, tmp_path / "out")
    assert report["summary"]["edit"]["registered_cases"] == 0
    assert report["summary"]["edit"]["micro_field_accuracy_all_cases"] is None
    dev = language.load_development_suite().cases[0].model_dump()
    dev["partition"] = "held_out"
    with pytest.raises(ValueError):
        language.LanguageCase.model_validate(dev)


def test_code_drift_suppresses_aggregate_credit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    prepared = _prepare(tmp_path)
    identities = iter([{"code": "before"}, {"code": "after"}])
    monkeypatch.setattr(final, "_code_identity", lambda: next(identities))
    report = _run(prepared, tmp_path / "out")
    assert not report["evidence_valid"]
    assert report["summary"]["wish"]["micro_field_accuracy_all_cases"] is None


def test_capture_is_used_without_reopening_changed_inputs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    prepared = _prepare(tmp_path)
    root, _, _ = prepared
    original = final.load_verified_frozen
    input_path = root / "held_out_wish_0/input.json"
    old = input_path.read_bytes()

    def capture_then_change(*args: object, **kwargs: object) -> freeze.VerifiedFrozenBytes:
        captured = original(*args, **kwargs)
        input_path.write_text('{"text": "CHANGED_AFTER_CAPTURE"}')
        return captured

    monkeypatch.setattr(final, "load_verified_frozen", capture_then_change)
    report = _run(prepared, tmp_path / "out")
    assert report["evidence_valid"]
    assert (tmp_path / "out/sealed-artifacts/held_out_wish_0/input.json").read_bytes() == old
    assert "CHANGED_AFTER_CAPTURE" not in json.dumps(report)


def test_case_mutation_invalidates_grading(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    prepared = _prepare(tmp_path)
    original = language._score_cases

    def mutating(cases: list, supplied: dict) -> list[dict]:
        rows = original(cases, supplied)
        cases[0].expected.style_tags.append("changed")
        return rows

    monkeypatch.setattr(language, "_score_cases", mutating)
    report = _run(prepared, tmp_path / "out")
    assert not report["evidence_valid"]
    assert not report["evaluation_complete"]
    assert report["summary"]["wish"]["micro_field_accuracy_all_cases"] is None


def test_one_stale_response_keeps_its_case_with_zero_credit(tmp_path: Path) -> None:
    prepared = _prepare(tmp_path)
    missing = _run(prepared, tmp_path / "missing")
    path = _predictions(prepared, missing, tmp_path / "replies.json")
    data = json.loads(path.read_text())
    data["predictions"][0]["input_sha256"] = "sha256:" + "a" * 64
    path.write_text(json.dumps(data))
    report = _run(prepared, tmp_path / "out", predictions_path=path)
    assert report["cases"][0]["status"] == "identity_mismatch"
    assert report["cases"][0]["fields_correct"] == 0
    assert report["cases"][1]["whole_answer_match"]
    assert not report["evaluation_complete"]


def test_bad_manifest_refused_before_prediction_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, _, _ = _prepare(tmp_path)

    def forbidden(*args: object, **kwargs: object) -> None:
        pytest.fail("prediction file read before seal verified")

    monkeypatch.setattr(final, "_read", forbidden)
    with pytest.raises(ValueError, match="digest"):
        final.run_final_language(
            root,
            root / freeze.MANIFEST_NAME,
            expected_sha256="sha256:" + "a" * 64,
            final_evaluation_request="Authored unit test only",
            output=tmp_path / "out",
            predictions_path=tmp_path / "not-opened.json",
        )


def test_cli_missing_outputs_nonzero_without_private_error_echo(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    root, digest, _ = _prepare(tmp_path)
    monkeypatch.setattr(
        "sys.argv",
        [
            "final_language",
            "--root",
            str(root),
            "--manifest",
            str(root / freeze.MANIFEST_NAME),
            "--expected-sha256",
            digest,
            "--final-evaluation-request",
            "Unit fixture only",
            "--output",
            str(tmp_path / "out"),
        ],
    )
    assert final.main() == 1
    assert json.loads(capsys.readouterr().out)["registered_language_cases"] == 2
