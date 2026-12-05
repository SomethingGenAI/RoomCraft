"""Gated frozen checks of the actual A renderer and cheaper-alternative service.

Consumes captured sealed room requests. No model/network calls, B application simulation,
actual held-out access during development, or authority to approve catalogue facts.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from pydantic import AwareDatetime, Field, field_validator, model_validator

from roomcraft_api.alternatives import find_similar_for_less
from roomcraft_schema import (
    CatalogueItem,
    CheckReport,
    Plan,
    Room,
    SolveLimits,
    VerificationContext,
)
from roomcraft_schema.alternatives import AlternativeSearchLimits
from roomcraft_schema.catalogue import CatalogueFile
from roomcraft_schema.common import Cents, Id, StrictModel
from roomcraft_solver.explanations import render_verification_explanation

from . import alternatives as alternatives_audit
from . import explanations as explanations_audit
from .alternatives import TargetInput, VectorBundle, _encoded, _write
from .dataset import sha256
from .final import RoomEngineExpectations, _evaluate_room
from .freeze import FreezeManifest, RoomInput, _json_object, load_verified_frozen

ROOT = Path(__file__).resolve().parents[1]
LIMITATIONS = [
    "Frozen engineering-library evaluation, not B application acceptance or arbitrary model prose.",
    "Source layouts are computed by the actual engine from sealed selections; no agent runs.",
    "Missing source layouts, invalid registrations and errors retain their registered slots.",
    "Historical catalogue/vector assertions do not approve products or certify real measurements.",
    "No model calls, human style ratings, physical results or production K6 certification.",
    "Wish/edit inventory remains explicitly unevaluated by this room-only adapter.",
]


def _explicit_limits(value: object, model: type[StrictModel]) -> object:
    if isinstance(value, model):
        value = value.model_dump(mode="json")
    if not isinstance(value, dict) or set(value) != set(model.model_fields):
        raise ValueError("sealed limits must supply every field and no extras")
    return value


class FrozenAlternativeConfiguration(StrictModel):
    catalogue: CatalogueFile
    vectors: VectorBundle
    as_of: AwareDatetime
    limits: AlternativeSearchLimits

    @field_validator("limits", mode="before")
    @classmethod
    def _limits(cls, value: object) -> object:
        value = _explicit_limits(value, AlternativeSearchLimits)
        _explicit_limits(value["solve"], SolveLimits)
        return value

    @model_validator(mode="after")
    def _three(self) -> FrozenAlternativeConfiguration:
        if self.limits.max_results != 3:
            raise ValueError("internal study requests up to three alternatives")
        return self


class FrozenInternalRequest(StrictModel):
    budget_cents: Cents
    alternative_targets: list[Id] = Field(max_length=30)

    @model_validator(mode="after")
    def _unique(self) -> FrozenInternalRequest:
        if len(self.alternative_targets) != len(set(self.alternative_targets)):
            raise ValueError("duplicate alternative target")
        return self


class FrozenInternalRoom(StrictModel):
    """The sealed provenance.internal_checks field; expected_path is unchanged."""

    version: Literal["frozen-internal-checks-1"] = "frozen-internal-checks-1"
    purpose: Literal["authored_smoke", "provided_evidence"]
    provenance: str = Field(min_length=1, max_length=2000)
    source_limits: SolveLimits
    alternatives: FrozenAlternativeConfiguration | None
    requests: list[FrozenInternalRequest] = Field(min_length=3, max_length=3)

    @field_validator("source_limits", mode="before")
    @classmethod
    def _limits(cls, value: object) -> object:
        return _explicit_limits(value, SolveLimits)

    @model_validator(mode="after")
    def _settings(self) -> FrozenInternalRoom:
        if len({r.budget_cents for r in self.requests}) != 3:
            raise ValueError("three distinct budgets are required")
        if any(r.alternative_targets for r in self.requests) and self.alternatives is None:
            raise ValueError("registered alternatives require sealed catalogue/vector settings")
        return self


class FrozenExplanationStudy(explanations_audit.ExplanationStudy):
    version: Literal["explanation-final-1"] = "explanation-final-1"
    partition: Literal["held_out"] = "held_out"
    purpose: Literal["authored_smoke", "provided_evidence"]


def _identity() -> dict[str, object]:
    identity = alternatives_audit._identity()
    identity["source_hashes"].update(
        {
            f"evaluation/{name}": sha256((ROOT / "evaluation" / name).read_bytes())
            for name in ("final_internal.py", "final.py", "benchmark.py", "explanations.py")
        }
    )
    return identity


def _new_output(output: Path) -> None:
    if output.exists() or any(p.is_symlink() for p in (output, *output.parents)):
        raise ValueError("output must be a new nonsymlink directory")
    import subprocess

    if (
        output.absolute().is_relative_to(ROOT)
        and subprocess.run(
            ["git", "check-ignore", "-q", str(output.absolute())], cwd=ROOT, check=False
        ).returncode
    ):
        raise ValueError("repository output must be ignored")


def _explanation(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    report: CheckReport,
    purpose: str,
    identifier: str,
    output: Path,
) -> dict:
    study = FrozenExplanationStudy(
        purpose=purpose,
        cases=[
            explanations_audit.ExplanationCase(
                id=identifier, room=room, plan=plan, context=context, report=report
            )
        ],
    )
    raw_study = _encoded(study.model_dump(mode="json"))
    _write(output / f"explanations/{identifier}/study.json", raw_study)
    packet = asdict(
        render_verification_explanation(
            room.model_copy(deep=True),
            plan.model_copy(deep=True),
            context.model_copy(deep=True),
            report.model_copy(deep=True),
        )
    )
    _write(output / f"explanations/{identifier}/packet.json", _encoded(packet))
    packets = explanations_audit.ExplanationPackets(
        study_sha256=sha256(raw_study),
        packets=[explanations_audit.SavedExplanation(case_id=identifier, packet=packet)],
    )
    grade = explanations_audit.score_captured_explanations(
        study, packets, study_sha256=sha256(raw_study), study_type=FrozenExplanationStudy
    )
    _write(output / f"explanations/{identifier}/grade.json", _encoded(grade))
    return grade


def _alternative(
    target: TargetInput,
    config: FrozenAlternativeConfiguration,
    identifier: str,
    output: Path,
) -> dict:
    raw_input = _encoded(
        {
            "target": target.model_dump(mode="json"),
            "configuration_sha256": sha256(_encoded(config.model_dump(mode="json"))),
        }
    )
    _write(output / f"alternatives/{identifier}/input.json", raw_input)
    row = {
        "target_id": identifier,
        "state": "evaluation_error",
        "reported_offers": 0,
        "offers": [],
        "input_sha256": sha256(raw_input),
        "source_product_id": next(
            (
                i.product_id
                for i in target.source.items
                if isinstance(i, CatalogueItem) and i.id == target.target_item_id
            ),
            None,
        ),
    }
    original_target, original_config = target.model_copy(deep=True), config.model_copy(deep=True)
    try:
        result = find_similar_for_less(
            target.room,
            target.source,
            target.context,
            config.catalogue,
            config.vectors.vectors,
            config.vectors.space,
            config.limits,
            target_item_id=target.target_item_id,
            as_of=config.as_of,
        )
        raw = result.model_dump(mode="json")
        _write(output / f"alternatives/{identifier}/raw.json", _encoded(raw))
        row.update(service_status=result.status, reported_offers=len(result.alternatives))
        grade = alternatives_audit.audit_result(
            original_target,
            original_config.catalogue,
            original_config.vectors,
            original_config.as_of,
            raw,
            target_id=identifier,
            input_sha256=sha256(raw_input),
        )
        if target != original_target or config != original_config:
            grade["audit_issues"].append("service_mutated_input")
            grade["audit_passed"] = False
            for offer in grade["offers"]:
                offer["valid_cheaper_offer"] = False
        row.update(grade)
        row["state"] = "evaluated" if grade["audit_passed"] else "audit_failed"
    except Exception as exc:
        row["error_type"] = type(exc).__name__
    _write(output / f"alternatives/{identifier}/grade.json", _encoded(row))
    return row


def summarize(rows: list[dict], alternative_rows: list[dict], *, evidence_valid: bool) -> dict:
    """All budgets/registered targets remain denominators, including invalid/missing sources."""
    grades = [row["explanation_grade"] for row in rows if row.get("explanation_grade")]
    matched = sum(grade["all_registered_packets_match"] for grade in grades)
    numeric = sum(grade["expected_numeric_facts"] for grade in grades)
    numeric_matched = sum(grade["matched_numeric_facts"] for grade in grades)
    fully_audited = len(grades) == len(rows) and all(
        grade["reference_code_unchanged"]
        and not grade["reference_audit_errors"]
        and not grade["failed_packets_without_numeric_reference"]
        for grade in grades
    )
    alternatives = alternatives_audit.summarize(alternative_rows)
    alternatives.update(
        scope="held_out_engine_cheaper_alternatives",
        partition="held_out",
        limitations=LIMITATIONS + alternatives_audit.LIMITATIONS[1:],
    )
    if not evidence_valid:
        for key in (
            "independently_valid_cheaper_offers",
            "targets_with_verified_top_three",
            "distinct_products_with_verified_top_three",
            "targets_with_at_least_one_verified_offer",
        ):
            alternatives[key] = None
    return {
        "version": "final-internal-summary-1",
        "scope": "held_out_engine_internal_checks",
        "partition": "held_out",
        "evidence_valid": evidence_valid,
        "registered_room_budget_slots": len(rows),
        "slot_states": dict(Counter(row["state"] for row in rows)),
        "slots_with_unknown_target_registration": sum(
            row["alternative_registration"] == "unknown" for row in rows
        ),
        "source_outcomes": dict(Counter(row.get("source_outcome", "not_run") for row in rows)),
        "explanations": {
            "registered_cases": len(rows),
            "audited_cases": len(grades),
            "unavailable_or_invalid_cases": len(rows) - len(grades),
            "exact_packet_matches": matched if evidence_valid else None,
            "exact_packet_agreement_all_slots": matched / len(rows)
            if rows and evidence_valid
            else None,
            "all_registered_packets_match": bool(rows) and matched == len(rows) and evidence_valid,
            "expected_numeric_facts_audited_cases": numeric,
            "matched_numeric_facts": numeric_matched if evidence_valid else None,
            "numeric_fact_agreement": numeric_matched / numeric
            if numeric and fully_audited and evidence_valid
            else None,
        },
        "alternatives": alternatives,
        "model_calls": 0,
        "kpi_completion_certified": False,
        "human_ratings": None,
        "limitations": LIMITATIONS,
    }


def run_final_internal(
    root: Path,
    manifest: Path,
    *,
    expected_sha256: str,
    final_evaluation_request: str,
    output: Path,
) -> dict:
    """Capture through the gate before reading registration or producing evaluation evidence."""
    snapshot = load_verified_frozen(
        root,
        manifest,
        expected_sha256=expected_sha256,
        final_evaluation_request=final_evaluation_request,
    )
    seal = FreezeManifest.model_validate_json(snapshot.manifest_bytes)
    rooms = [
        case for case in seal.index.cases if case.partition == "held_out" and case.kind == "room"
    ]
    if not rooms or len(rooms) > 100:
        raise ValueError("internal checks require one to one hundred frozen rooms")
    _new_output(output)
    before = _identity()
    output.mkdir(parents=True, exist_ok=False)
    _write(output / "frozen-manifest.json", snapshot.manifest_bytes)
    for path, raw in snapshot.held_out_bytes.items():
        _write(output / "frozen" / path, raw)
    _write(
        output / "run.json",
        _encoded(
            {
                "version": "final-internal-run-1",
                "partition": "held_out",
                "started_at": datetime.now(UTC).isoformat(),
                "freeze_sha256": expected_sha256,
                "request_reference": final_evaluation_request,
                "code_before": before,
                "non_room_cases_not_evaluated": [
                    case.id
                    for case in seal.index.cases
                    if case.partition == "held_out" and case.kind != "room"
                ],
                "limitations": LIMITATIONS,
            }
        ),
    )
    rows, alternative_rows = [], []
    with (output / "slots.jsonl").open("x", encoding="utf-8", newline="\n") as stream:
        for room_index, inventory in enumerate(rooms):
            settings, engine_requests, room = None, {}, None
            registrations = {}
            error_type = None
            try:
                raw_settings = _json_object(snapshot.held_out_bytes[inventory.provenance_path])[
                    "internal_checks"
                ]
                # Preserve valid target registration even when separate settings are invalid.
                requests = raw_settings.get("requests") if isinstance(raw_settings, dict) else None
                if isinstance(requests, list) and len(requests) <= 3:
                    duplicated = set()
                    for value in requests:
                        try:
                            registered = FrozenInternalRequest.model_validate(value)
                        except (ValueError, TypeError):
                            continue
                        budget = registered.budget_cents
                        if budget in registrations:
                            duplicated.add(budget)
                        elif budget in inventory.budgets_cents:
                            registrations[budget] = registered
                    for budget in duplicated:
                        registrations.pop(budget, None)
                settings = FrozenInternalRoom.model_validate(raw_settings)
                if {r.budget_cents for r in settings.requests} != set(inventory.budgets_cents):
                    raise ValueError("internal budgets differ from sealed inventory")
                expected = RoomEngineExpectations.model_validate_json(
                    snapshot.held_out_bytes[inventory.expected_path]
                )
                if {r.budget_cents for r in expected.requests} != set(inventory.budgets_cents):
                    raise ValueError("engine budgets differ from sealed inventory")
                room = RoomInput.model_validate_json(
                    snapshot.held_out_bytes[inventory.input_path]
                ).room
                engine_requests = {r.budget_cents: r for r in expected.requests}
            except (ValueError, KeyError, TypeError) as exc:
                error_type = type(exc).__name__
            sources, source_error = {}, None
            if not error_type:
                try:
                    sources = {
                        row.budget_cents: row
                        for row in _evaluate_room(
                            inventory,
                            dict(snapshot.held_out_bytes),
                            settings.source_limits,
                            output / "source",
                        )
                    }
                except Exception as exc:
                    source_error = type(exc).__name__
            for budget_index, budget in enumerate(inventory.budgets_cents):
                identifier = f"room_{room_index}_budget_{budget_index}"
                registered = registrations.get(budget)
                targets = registered.alternative_targets if registered else []
                row = {
                    "slot_id": identifier,
                    "case_id": inventory.id,
                    "budget_cents": budget,
                    "source_group": inventory.source_group,
                    "state": "invalid_registration",
                    "alternative_registration": "known" if registered else "unknown",
                    "registered_alternative_targets": targets,
                }
                if settings:
                    row.update(purpose=settings.purpose, provenance=settings.provenance)
                if error_type:
                    row["error_type"] = error_type
                else:
                    source = sources.get(budget)
                    row["source_state"] = source.state if source else "missing_or_error"
                    row["source_outcome"] = (
                        source.engine.outcome if source and source.engine else "not_run"
                    )
                    row["state"] = "source_unavailable"
                    engine = source.engine if source else None
                    if not source:
                        row["error_type"] = source_error or "MissingSourceResult"
                    if (
                        source
                        and source.state == "evaluated"
                        and engine
                        and engine.released
                        and engine.recheck_passed
                        and not engine.error_type
                    ):
                        final = engine.recovery.attempts[-1].result
                        context = engine_requests[budget].context
                        row["state"] = "explanation_error"
                        try:
                            grade = _explanation(
                                room,
                                final.plan,
                                context,
                                final.report,
                                settings.purpose,
                                identifier,
                                output,
                            )
                            row["explanation_grade"] = grade
                            row["state"] = (
                                "evaluated"
                                if grade["all_registered_packets_match"]
                                else "explanation_failed"
                            )
                        except Exception as exc:
                            row["error_type"] = type(exc).__name__
                        for target_index, target_id in enumerate(targets):
                            target = TargetInput(
                                room=room,
                                source=final.plan,
                                context=context,
                                target_item_id=target_id,
                                limits=settings.alternatives.limits,
                            )
                            alternative_rows.append(
                                _alternative(
                                    target.model_copy(deep=True),
                                    settings.alternatives.model_copy(deep=True),
                                    f"{identifier}_target_{target_index}",
                                    output,
                                )
                            )
                if row["state"] in {"invalid_registration", "source_unavailable"}:
                    for target_index, target_id in enumerate(targets):
                        alternative_rows.append(
                            {
                                "target_id": f"{identifier}_target_{target_index}",
                                "state": row["state"],
                                "registered_item_id": target_id,
                                "reported_offers": 0,
                                "offers": [],
                                "source_product_id": next(
                                    (
                                        i.product_id
                                        for i in engine_requests[budget].selection.items
                                        if isinstance(i, CatalogueItem) and i.id == target_id
                                    ),
                                    None,
                                )
                                if budget in engine_requests
                                else None,
                            }
                        )
                rows.append(row)
                _write(output / f"slots/{identifier}.json", _encoded(row))
                print(json.dumps(row, allow_nan=False), file=stream)
                stream.flush()
    after = _identity()
    summary = summarize(
        rows, alternative_rows, evidence_valid=before == after and len(rows) == len(rooms) * 3
    )
    summary["purposes"] = sorted({row["purpose"] for row in rows if "purpose" in row})
    _write(output / "alternatives.json", _encoded(alternative_rows))
    _write(output / "summary.json", _encoded(summary))
    record = {
        "version": "final-internal-evidence-1",
        "code_after": after,
        "files": {
            p.relative_to(output).as_posix(): sha256(p.read_bytes())
            for p in sorted(output.rglob("*"))
            if p.is_file()
        },
    }
    raw_manifest = _encoded(record)
    _write(output / "manifest.json", raw_manifest)
    return {"run_sha256": sha256(raw_manifest), "summary": summary}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--final-evaluation-request", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = run_final_internal(
            args.root,
            args.manifest,
            expected_sha256=args.expected_sha256,
            final_evaluation_request=args.final_evaluation_request,
            output=args.output,
        )
        print(json.dumps(result, indent=2, allow_nan=False))
        summary = result["summary"]
        return int(
            not summary["evidence_valid"]
            or not summary["explanations"]["all_registered_packets_match"]
            or any(
                state != "evaluated" and count
                for state, count in summary["alternatives"]["target_states"].items()
            )
            or any(
                summary["alternatives"]["service_statuses"].get(state, 0)
                for state in ("invalid_input", "error")
            )
        )
    except (ValueError, OSError, KeyError, TypeError, MemoryError) as exc:
        print(f"Final internal checks failed ({type(exc).__name__}).", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
