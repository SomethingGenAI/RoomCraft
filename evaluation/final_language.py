"""Grade saved wish/edit interpretations after the existing final-evaluation freeze gate.

No generation, execution, label repair or held-out reads outside the explicit gate.
Development tests use only authored temporary seals.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from copy import deepcopy
from pathlib import Path
from typing import Literal

from pydantic import Field

from roomcraft_schema.common import StrictModel

from . import language
from .dataset import Digest, sha256
from .final import _write_bytes, _write_json
from .freeze import EvaluationCase, FreezeManifest, _json_object, _read, load_verified_frozen


class LanguageExpectations(StrictModel):
    version: Literal["language-expectations-1"] = "language-expectations-1"
    expected: language.WishAnswer | language.EditAnswer
    label_notes: str = Field(min_length=1, max_length=2000)
    label_review: Literal["pending", "reviewed"]


class _HeldOutCase(language.LanguageCase):
    # Only the gated adapter constructs this type. The dev reader still rejects it.
    id: str = deepcopy(EvaluationCase.model_fields["id"])
    source_group: str = deepcopy(EvaluationCase.model_fields["source_group"])
    partition: Literal["held_out"]


class FinalPrediction(language.Prediction):
    case_id: str = deepcopy(EvaluationCase.model_fields["id"])


class FinalPredictions(language.Predictions):
    version: Literal["language-final-predictions-1"] = "language-final-predictions-1"
    freeze_sha256: Digest
    predictions: list[FinalPrediction] = Field(max_length=2000)


LIMITATIONS = [
    "Saved interpretation grading only; no model calls or production B execution.",
    "Labels, human review and provider metadata are assertions, not authenticated evidence.",
    "Wish field accuracy is separate from K3 edit execution, physical fit, UAT and K6.",
    "Missing, malformed and unsafe responses keep every registered field in the denominator.",
    "Unusable frozen labels score zero and make evaluation incomplete; they are never repaired.",
    "Exact vocabulary/field matching reuse the provisional dev scorer; methodology needs review.",
    "The final-request reference records authorization asserted by the caller; it cannot grant it.",
]


def _code_identity() -> dict[str, str]:
    root = Path(__file__).resolve().parents[1]
    paths = [
        root / "evaluation" / name
        for name in ("final_language.py", "language.py", "freeze.py", "final.py", "dataset.py")
    ]
    paths.extend((root / "schema/roomcraft_schema").rglob("*.py"))
    paths.extend(root / name for name in ("pyproject.toml", "uv.lock"))
    return {p.relative_to(root).as_posix(): sha256(p.read_bytes()) for p in sorted(paths)}


def _invalid_row(case_id: str, kind: str) -> dict:
    fields = dict.fromkeys(
        (language.WishAnswer if kind == "wish" else language.EditAnswer).model_fields, False
    )
    return {
        "case_id": case_id,
        "kind": kind,
        "status": "invalid_frozen_case",
        "input_sha256": None,
        "expected_sha256": None,
        "response_sha256": None,
        "error_codes": ["invalid_frozen_input_or_labels"],
        "field_matches": fields,
        "fields_correct": 0,
        "fields_total": len(fields),
        "case_field_accuracy": 0.0,
        "whole_answer_match": False,
        "nonempty_expected_fields": 0,
        "nonempty_expected_fields_correct": 0,
        "caller_reported_elapsed_s": None,
        "caller_reported_cost_eur": None,
    }


def run_final_language(
    root: Path,
    manifest_path: Path,
    *,
    expected_sha256: str,
    final_evaluation_request: str,
    output: Path,
    predictions_path: Path | None = None,
) -> dict[str, object]:
    """Capture the seal once, retain all language slots, and grade unmodified saved replies."""
    if not final_evaluation_request.strip():
        raise PermissionError("an explicit team final-evaluation request is required")
    if output.exists() or output.is_symlink():
        raise ValueError("evidence output must be new")
    before = _code_identity()
    snapshot = load_verified_frozen(
        root,
        manifest_path,
        expected_sha256=expected_sha256,
        final_evaluation_request=final_evaluation_request,
    )
    manifest = FreezeManifest.model_validate_json(snapshot.manifest_bytes)
    captured = dict(snapshot.held_out_bytes)
    inventory = [
        case
        for case in manifest.index.cases
        if case.partition == "held_out" and case.kind in {"wish", "edit"}
    ]
    source_hashes = {
        name: sha256(captured[name])
        for case in inventory
        for name in (case.input_path, case.expected_path, case.provenance_path)
    }
    suite_sha256 = sha256(language._canonical(source_hashes))
    cases, rows, reviews = [], {}, {}
    for case in inventory:
        try:
            expected = LanguageExpectations.model_validate(
                _json_object(captured[case.expected_path])
            )
            parsed = _HeldOutCase(
                id=case.id,
                source_group=case.source_group,
                partition="held_out",
                kind=case.kind,
                input=language.CaseInput.model_validate(_json_object(captured[case.input_path])),
                expected=expected.expected,
                label_notes=expected.label_notes,
            )
            cases.append(parsed)
            reviews[case.id] = expected.label_review
        except (ValueError, RecursionError):
            rows[case.id] = _invalid_row(case.id, case.kind)
            reviews[case.id] = "unavailable"

    raw_predictions, predictions, batch_error = None, None, None
    if predictions_path is not None:
        try:
            raw_predictions, value = _read(predictions_path.parent, predictions_path.name)
            predictions = FinalPredictions.model_validate(value)
            if (
                predictions.freeze_sha256 != expected_sha256
                or predictions.suite_sha256 != suite_sha256
                or not {entry.case_id for entry in predictions.predictions}
                <= {case.id for case in inventory}
            ):
                raise ValueError("prediction batch identity differs from sealed inventory")
        except (OSError, ValueError, RecursionError) as exc:
            predictions, batch_error = None, type(exc).__name__
    supplied = {record.case_id: record for record in predictions.predictions} if predictions else {}
    original_case_hash = sha256(language._canonical([c.model_dump(mode="json") for c in cases]))
    rows.update({row["case_id"]: row for row in language._score_cases(cases, supplied)})
    results = [rows[case.id] for case in inventory]
    for row in results:
        row["label_review"] = reviews[row["case_id"]]
        if row["status"] == "invalid_frozen_case" and row["case_id"] in supplied:
            record = supplied[row["case_id"]]
            row["response_sha256"] = sha256(record.raw_response.encode())
    summaries = language._summarize_rows(results)
    for kind, summary in summaries.items():
        invalid = sum(r["kind"] == kind and r["status"] == "invalid_frozen_case" for r in results)
        summary["status_counts"]["invalid_frozen_case"] = invalid
        summary["nonempty_label_coverage_complete"] = not invalid
        if invalid:
            summary["nonempty_expected_field_accuracy"] = None
    after = _code_identity()
    unchanged = original_case_hash == sha256(
        language._canonical([c.model_dump(mode="json") for c in cases])
    )
    valid = before == after and unchanged and batch_error is None
    if not valid:
        for summary in summaries.values():
            for name in (
                "micro_field_accuracy_all_cases",
                "macro_case_field_accuracy_all_cases",
                "whole_answer_match_rate_all_cases",
                "nonempty_expected_field_accuracy",
            ):
                summary[name] = None
    result = {
        "version": "language-final-scores-1",
        "partition": "held_out",
        "scope": "sealed_saved_language_interpretations_only",
        "inventory_scope": manifest.index.scope,
        "freeze_sha256": expected_sha256,
        "suite_sha256": suite_sha256,
        "source_files_sha256": source_hashes,
        "registered_language_cases": len(inventory),
        "unevaluated_room_cases": sum(
            c.partition == "held_out" and c.kind == "room" for c in manifest.index.cases
        ),
        "label_review_counts": dict(Counter(reviews.values())),
        "evidence_valid": valid,
        "evaluation_complete": valid
        and bool(inventory)
        and all(r["status"] in {"scored", "malformed", "unsafe_interpretation"} for r in results),
        "prediction_batch_error_type": batch_error,
        "predictions_file_sha256": sha256(raw_predictions) if raw_predictions is not None else None,
        "caller_supplied_provenance": predictions.provenance.model_dump(mode="json")
        if predictions and predictions.provenance
        else None,
        "kpi_completion_certified": False,
        "execution_success_assessed": False,
        "summary": summaries,
        "cases": results,
        "limitations": LIMITATIONS,
    }
    output.mkdir(parents=True, exist_ok=False)
    _write_bytes(output / "frozen-manifest.json", snapshot.manifest_bytes)
    for name in source_hashes:
        _write_bytes(output / "sealed-artifacts" / name, captured[name])
    if raw_predictions is not None:
        _write_bytes(output / "predictions.json", raw_predictions)
    _write_json(
        output / "run.json",
        {
            "final_evaluation_request": final_evaluation_request,
            "freeze_sha256": expected_sha256,
            "source_hashes": source_hashes,
            "code_identity_before": before,
            "code_identity_after": after,
            "captured_case_objects_unchanged": unchanged,
        },
    )
    _write_json(output / "summary.json", result)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--final-evaluation-request", required=True)
    parser.add_argument("--predictions", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = run_final_language(
            args.root,
            args.manifest,
            expected_sha256=args.expected_sha256,
            final_evaluation_request=args.final_evaluation_request,
            predictions_path=args.predictions,
            output=args.output,
        )
        print(json.dumps(result, indent=2, allow_nan=False))
        return int(not result["evaluation_complete"])
    except (OSError, ValueError, RecursionError) as exc:
        print(f"Final language scoring refused or failed ({type(exc).__name__}).", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
