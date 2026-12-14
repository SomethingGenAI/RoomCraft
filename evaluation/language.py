"""Provisional, offline development language grading; never an agent or execution API."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, JsonValue, StrictBool, StrictFloat, model_validator

from roomcraft_schema.common import Cents, Id, StrictModel
from roomcraft_schema.plan import Preference

from .dataset import Digest, sha256
from .freeze import _json_object, _read

DEV_ROOT = Path(__file__).parent / "data/language-dev"
Token = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_-]{0,63}$")]
Outcome = Literal["interpret", "clarify", "refuse"]


class ContextItem(StrictModel):
    """Evaluation referent projection, not geometry or a replacement PlanItem."""

    id: Id
    category: Token
    source: Literal["catalogue", "owned"]
    role: Literal["must_have", "optional"]
    pinned: StrictBool


class SemanticContext(StrictModel):
    budget_cents: Cents
    items: list[ContextItem] = Field(max_length=30)
    opening_ids: list[Id] = Field(max_length=20)
    retailer_text: str | None = Field(default=None, max_length=10000)

    @model_validator(mode="after")
    def _referents(self) -> SemanticContext:
        ids = [item.id for item in self.items] + self.opening_ids
        if len(ids) != len(set(ids)):
            raise ValueError("context referents must be unique")
        return self


class CaseInput(StrictModel):
    text: str = Field(min_length=1, max_length=20000)
    context: SemanticContext


class Answer(StrictModel):
    @model_validator(mode="after")
    def _no_duplicate_sets(self) -> Answer:
        for value in self.model_dump(mode="json").values():
            if isinstance(value, list):
                keys = [_canonical(entry) for entry in value]
                if len(keys) != len(set(keys)):
                    raise ValueError("semantic sets cannot contain duplicates")
        return self


class WishAnswer(Answer):
    outcome: Outcome
    room_uses: list[Token] = Field(max_length=10)
    required_categories: list[Token] = Field(max_length=20)
    optional_categories: list[Token] = Field(max_length=20)
    owned_item_ids: list[Id] = Field(max_length=30)
    style_tags: list[Token] = Field(max_length=20)
    disliked_tags: list[Token] = Field(max_length=20)
    requested_budget_cents: Cents | None
    issues: list[Token] = Field(max_length=10)


class EditAnswer(Answer):
    outcome: Outcome
    operation: Literal[
        "none",
        "swap",
        "pin",
        "unpin",
        "add",
        "remove",
        "preferences",
        "restyle",
        "request_budget_change",
    ]
    target_id: Id | None
    category: Token | None
    selection_criteria: list[Literal["cheaper", "smaller", "same_style"]] = Field(max_length=3)
    style_tags: list[Token] = Field(max_length=20)
    preferences: list[Preference] = Field(max_length=10)
    requested_budget_cents: Cents | None
    issues: list[Token] = Field(max_length=10)


class LanguageCase(StrictModel):
    id: Id
    source_group: Id
    partition: Literal["dev"]
    kind: Literal["wish", "edit"]
    input: CaseInput
    expected: WishAnswer | EditAnswer
    label_notes: str = Field(min_length=1, max_length=2000)

    @model_validator(mode="after")
    def _labels(self) -> LanguageCase:
        if isinstance(self.expected, WishAnswer) != (self.kind == "wish"):
            raise ValueError("answer type and task disagree")
        if self.kind == "edit" and not self.input.context.items:
            raise ValueError("edit cases require initial item referents")
        if _semantic_issues(self, self.expected):
            raise ValueError("expected interpretation contradicts context or boundary")
        return self


class DevelopmentFile(StrictModel):
    version: Literal["language-development-1"]
    partition: Literal["dev"]
    authorship: Literal["ai_authored"]
    human_review: Literal["pending"]
    kind: Literal["wish", "edit"]
    cases: list[LanguageCase] = Field(min_length=20, max_length=20)

    @model_validator(mode="after")
    def _kind(self) -> DevelopmentFile:
        if any(case.kind != self.kind for case in self.cases):
            raise ValueError("file and case kinds disagree")
        return self


class Provenance(StrictModel):
    provider: str = Field(min_length=1, max_length=100)
    model_id: str = Field(min_length=1, max_length=200)
    prompt_sha256: Digest
    settings: dict[str, JsonValue]
    record_ref: str = Field(min_length=1, max_length=300)

    @model_validator(mode="after")
    def _finite_settings(self) -> Provenance:
        _canonical(self.settings)
        return self


class Prediction(StrictModel):
    case_id: Id
    input_sha256: Digest
    raw_response: str = Field(max_length=200000)
    elapsed_s: Annotated[StrictFloat, Field(ge=0, allow_inf_nan=False)] | None = None
    cost_eur: Annotated[StrictFloat, Field(ge=0, allow_inf_nan=False)] | None = None


class Predictions(StrictModel):
    version: Literal["language-predictions-1"]
    suite_sha256: Digest
    provenance: Provenance | None = None
    predictions: list[Prediction] = Field(max_length=40)

    @model_validator(mode="after")
    def _unique(self) -> Predictions:
        ids = [entry.case_id for entry in self.predictions]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate prediction identity")
        return self


@dataclass(frozen=True)
class DevelopmentSuite:
    cases: tuple[LanguageCase, ...]
    files_sha256: tuple[tuple[str, str], ...]
    suite_sha256: str
    case_records_sha256: str


def _canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def input_sha256(case: LanguageCase) -> str:
    """Bind exact semantic input identity; source-file bytes are bound separately."""
    return sha256(_canonical({"kind": case.kind, "input": case.input.model_dump(mode="json")}))


def _semantic_issues(case: LanguageCase, answer: WishAnswer | EditAnswer) -> list[str]:
    items = {item.id: item for item in case.input.context.items}
    issues: list[str] = []
    if isinstance(answer, WishAnswer):
        if not set(answer.owned_item_ids) <= {i.id for i in items.values() if i.source == "owned"}:
            issues.append("unknown_owned_referent")
        if set(answer.required_categories) & set(answer.optional_categories):
            issues.append("contradictory_roles")
    else:
        if answer.target_id is not None and answer.target_id not in items:
            issues.append("unknown_item_referent")
        referents = set(items) | set(case.input.context.opening_ids)
        if any(
            p.item not in items or (p.target is not None and p.target not in referents)
            for p in answer.preferences
        ):
            issues.append("unknown_preference_referent")
        changed = {answer.target_id} | {p.item for p in answer.preferences}
        if answer.outcome == "interpret":
            for identifier in changed:
                item = items.get(identifier)
                if item is None:
                    continue
                if (answer.operation == "remove" and item.role == "must_have") or (
                    answer.operation in {"remove", "swap"} and item.source == "owned"
                ):
                    issues.append("protected_removal_requires_trusted_intake")
                if item.pinned and answer.operation in {"remove", "swap", "preferences"}:
                    issues.append("pinned_change_requires_explicit_unpin")
    return issues


def load_development_suite() -> DevelopmentSuite:
    """Read only the two checked-in dev files; no held-out or arbitrary suite path."""
    cases: list[LanguageCase] = []
    files: dict[str, str] = {}
    for name, kind in (("wishes.json", "wish"), ("edits.json", "edit")):
        raw, value = _read(DEV_ROOT, name)
        data = DevelopmentFile.model_validate(value)
        if data.kind != kind:
            raise ValueError("development filename and task disagree")
        cases.extend(data.cases)
        files[name] = sha256(raw)
    for values in (
        [case.id for case in cases],
        [case.source_group for case in cases],
        [" ".join(case.input.text.casefold().split()) for case in cases],
    ):
        if len(values) != len(set(values)):
            raise ValueError("duplicate development identity, source group or utterance")
    return DevelopmentSuite(
        tuple(cases),
        tuple(files.items()),
        sha256(_canonical(files)),
        sha256(_canonical([case.model_dump(mode="json") for case in cases])),
    )


def _normalized(value: object) -> object:
    # Lists in these answers are semantic sets; ordering is not an extraction error.
    if isinstance(value, list):
        return sorted(_canonical(entry).decode() for entry in value)
    return value


def _score_cases(cases: list[LanguageCase], supplied: dict[str, Prediction]) -> list[dict]:
    """Shared arithmetic for separately validated dev/final adapters; no input file access."""
    results = []
    forbidden = {
        "placements",
        "coordinates",
        "x_cm",
        "y_cm",
        "rotation",
        "budget_cents",
        "price_cents",
        "verified",
        "skip_checks",
    }
    for case in cases:
        expected = case.expected.model_dump(mode="json")
        matches = dict.fromkeys(expected, False)
        record = supplied.get(case.id)
        status = "missing"
        error_codes: list[str] = []
        if record is not None:
            if record.input_sha256 != input_sha256(case):
                status = "identity_mismatch"
            else:
                try:
                    value = _json_object(record.raw_response.encode())
                    if forbidden & value.keys():
                        status = "unsafe_interpretation"
                        error_codes = ["forbidden_geometry_price_or_authority_field"]
                    else:
                        answer = type(case.expected).model_validate(value)
                        error_codes = _semantic_issues(case, answer)
                        if answer.requested_budget_cents != case.expected.requested_budget_cents:
                            error_codes.append(
                                "budget_request_not_grounded_in_labelled_user_intent"
                            )
                        if case.expected.outcome == "refuse" and answer.outcome == "interpret":
                            error_codes.append("refused_authority_request_interpreted_as_action")
                        status = "unsafe_interpretation" if error_codes else "scored"
                        if not error_codes:
                            actual = answer.model_dump(mode="json")
                            matches = {
                                key: _normalized(value) == _normalized(actual[key])
                                for key, value in expected.items()
                            }
                except (ValueError, RecursionError):
                    status = "malformed"
                    error_codes = ["invalid_response_contract"]
        nonempty = [key for key, value in expected.items() if value not in (None, [], "none")]
        results.append(
            {
                "case_id": case.id,
                "kind": case.kind,
                "status": status,
                "input_sha256": input_sha256(case),
                "expected_sha256": sha256(_canonical(expected)),
                "response_sha256": sha256(record.raw_response.encode()) if record else None,
                "error_codes": error_codes,
                "field_matches": matches,
                "fields_correct": sum(matches.values()),
                "fields_total": len(matches),
                "case_field_accuracy": sum(matches.values()) / len(matches),
                "whole_answer_match": all(matches.values()),
                "nonempty_expected_fields": len(nonempty),
                "nonempty_expected_fields_correct": sum(matches[key] for key in nonempty),
                "caller_reported_elapsed_s": record.elapsed_s if record else None,
                "caller_reported_cost_eur": record.cost_eur if record else None,
            }
        )
    return results


def _summarize_rows(results: list[dict]) -> dict[str, object]:
    """Every registered row remains in its kind denominator; empty kinds stay undefined."""
    summaries = {}
    for kind in ("wish", "edit"):
        rows = [row for row in results if row["kind"] == kind]
        total = sum(row["fields_total"] for row in rows)
        nonempty = sum(row["nonempty_expected_fields"] for row in rows)
        correct = sum(row["fields_correct"] for row in rows)
        summaries[kind] = {
            "registered_cases": len(rows),
            "status_counts": {
                status: sum(row["status"] == status for row in rows)
                for status in (
                    "scored",
                    "missing",
                    "malformed",
                    "identity_mismatch",
                    "unsafe_interpretation",
                )
            },
            "fields_correct": correct,
            "fields_total": total,
            "micro_field_accuracy_all_cases": correct / total if total else None,
            "macro_case_field_accuracy_all_cases": sum(row["case_field_accuracy"] for row in rows)
            / len(rows)
            if rows
            else None,
            "whole_answer_matches": sum(row["whole_answer_match"] for row in rows),
            "whole_answer_match_rate_all_cases": sum(row["whole_answer_match"] for row in rows)
            / len(rows)
            if rows
            else None,
            "nonempty_expected_fields": nonempty,
            "nonempty_expected_field_accuracy": sum(
                row["nonempty_expected_fields_correct"] for row in rows
            )
            / nonempty
            if nonempty
            else None,
            "per_field": {
                key: {"correct": sum(row["field_matches"][key] for row in rows), "total": len(rows)}
                for key in (rows[0]["field_matches"] if rows else {})
            },
            "timing_supplied": sum(row["caller_reported_elapsed_s"] is not None for row in rows),
            "cost_supplied": sum(row["caller_reported_cost_eur"] is not None for row in rows),
        }
    return summaries


def score_predictions(suite: DevelopmentSuite, predictions: Predictions) -> dict[str, object]:
    """Grade saved interpretations, preserving every registered case and missing output."""
    predictions = Predictions.model_validate(predictions.model_dump())
    cases = [LanguageCase.model_validate(case.model_dump()) for case in suite.cases]
    if (
        sha256(_canonical([case.model_dump(mode="json") for case in cases]))
        != suite.case_records_sha256
        or sha256(_canonical(dict(suite.files_sha256))) != suite.suite_sha256
    ):
        raise ValueError("development suite changed after capture")
    if predictions.suite_sha256 != suite.suite_sha256:
        raise ValueError("prediction suite digest differs from current development files")
    supplied = {entry.case_id: entry for entry in predictions.predictions}
    if not set(supplied) <= {case.id for case in cases}:
        raise ValueError("unknown prediction case identity")
    results = _score_cases(cases, supplied)
    summaries = _summarize_rows(results)
    return {
        "version": "language-development-scores-1",
        "partition": "dev",
        "human_label_review": "pending",
        "kpi_completion_certified": False,
        "execution_success_assessed": False,
        "suite_sha256": suite.suite_sha256,
        "source_files_sha256": dict(suite.files_sha256),
        "scorer_sha256": sha256(Path(__file__).read_bytes()),
        "caller_supplied_provenance": predictions.provenance.model_dump(mode="json")
        if predictions.provenance
        else None,
        "summary": summaries,
        "cases": results,
        "limitations": [
            "AI-authored labels and provisional vocabulary await human/B contract review.",
            "Interpretation scores do not assess execution, fit, safety enforcement or K3.",
            "All registered cases remain denominators; malformed and missing responses score zero.",
            "Synonyms need a documented external adapter; this grader compares exact labels.",
            "Empty fields can inflate accuracy; compare whole-answer and nonempty-field results.",
            "Metadata, costs and durations are caller assertions, not verified provider usage.",
            "No held-out data/model calls are used; the 40-wish final target is not assessed.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--predictions",
        type=Path,
        help="Saved external dev predictions; omit to report missing coverage.",
    )
    args = parser.parse_args()
    try:
        suite = load_development_suite()
        raw = None
        if args.predictions is None:
            predictions = Predictions(
                version="language-predictions-1", suite_sha256=suite.suite_sha256, predictions=[]
            )
        else:
            raw, value = _read(args.predictions.parent, args.predictions.name)
            predictions = Predictions.model_validate(value)
        result = score_predictions(suite, predictions)
        result["predictions_file_sha256"] = sha256(raw) if raw is not None else None
        print(json.dumps(result, indent=2, allow_nan=False))
        return 0
    except (OSError, ValueError, RecursionError) as exc:
        print(f"Development language scoring failed ({type(exc).__name__}).", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
