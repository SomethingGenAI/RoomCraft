"""Offline audit of code-owned numeric fact packets, never of arbitrary model prose."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator

from roomcraft_schema import CheckReport, Plan, Room, VerificationContext, Violation
from roomcraft_schema.common import Id, StrictModel
from roomcraft_solver.checker import CHECKER_VERSION, report_is_current, verify_plan

from .dataset import Digest, sha256
from .freeze import _read

AUDITED_RENDERER_VERSION = "facts-0.1.0"
# This independent reference intentionally does not import the renderer or its templates.
MESSAGES = {
    "verified": "Current verification checks passed.",
    "rejected": "This candidate failed verification.",
    "unavailable": "Verification facts are unavailable.",
    "outdated": "Verification is outdated; check the current inputs again.",
    "incomplete": "Verification is incomplete; fit and budget are not confirmed.",
}
QUALITATIVE = {
    "OUT_OF_ROOM": "Furniture extends outside the room.",
    "ITEM_OVERLAP": "Furniture envelopes overlap.",
    "OBSTACLE_OVERLAP": "Furniture overlaps an obstacle's reserved space.",
    "KEEP_FREE_BLOCKED": "Furniture blocks a keep-free zone.",
    "DOOR_SWING_BLOCKED": "Furniture blocks the reserved door swing.",
    "CLEARANCE_BLOCKED": "Operating clearance is blocked.",
    "WINDOW_BLOCKED": "Furniture blocks window clearance.",
    "CEILING_TOO_LOW": "Furniture exceeds the available ceiling height.",
    "ANCHOR_WALL_UNAVAILABLE": "The required wall anchoring is unavailable.",
    "INSTALLATION_CLEARANCE_BLOCKED": "Installation clearance exceeds the available height.",
    "NO_WALKWAY": "The required access route is unavailable.",
    "OVER_BUDGET": "The candidate exceeds the budget.",
    "MISSING_MUST_HAVE": "A required item is missing.",
    "UNPLACED_ITEM": "An item has no placement.",
}


class ExplanationCase(StrictModel):
    id: Id
    room: Room
    plan: Plan
    context: VerificationContext
    report: CheckReport | None


class ExplanationStudy(StrictModel):
    version: Literal["explanation-development-1"] = "explanation-development-1"
    partition: Literal["dev"]
    purpose: Literal["authored_smoke", "provided_development"]
    cases: list[ExplanationCase] = Field(max_length=100)

    @model_validator(mode="after")
    def _unique(self) -> ExplanationStudy:
        if len({case.id for case in self.cases}) != len(self.cases):
            raise ValueError("duplicate registered case")
        return self


class SavedExplanation(StrictModel):
    case_id: Id
    # The packet stays untrusted, including malformed structures and unknown fields.
    packet: object


class ExplanationPackets(StrictModel):
    version: Literal["explanation-packets-1"] = "explanation-packets-1"
    study_sha256: Digest
    packets: list[SavedExplanation] = Field(max_length=100)

    @model_validator(mode="after")
    def _unique(self) -> ExplanationPackets:
        if len({entry.case_id for entry in self.packets}) != len(self.packets):
            raise ValueError("duplicate packet case")
        return self


def _canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def _same(actual: object, expected: object) -> bool:
    # JSON bytes distinguish integer values from booleans and decimal floats.
    return _canonical(actual) == _canonical(expected)


def _reference_identity() -> dict[str, str]:
    root = Path(__file__).resolve().parents[1]
    paths = [Path(__file__), root / "evaluation/freeze.py", root / "evaluation/dataset.py"]
    paths.extend((root / "solver/src/roomcraft_solver").glob("checker*.py"))
    paths.extend((root / "schema/roomcraft_schema").glob("*.py"))
    return {path.relative_to(root).as_posix(): sha256(path.read_bytes()) for path in sorted(paths)}


def _money(cents: int) -> str:
    # Independent integer-format reference; no renderer/helper import.
    return f"€{cents // 100}.{cents % 100:02d}"


def _reference_fact(
    case: ExplanationCase, report: CheckReport, index: int | None
) -> dict[str, object]:
    if index is None:
        assert report.total_cents is not None
        return {
            "template_id": "verified_total",
            "source": "total",
            "violation_index": None,
            "code": None,
            "items": [],
            "target": None,
            "value": report.total_cents,
            "unit": "cents",
            "text": f"Verified total: {_money(report.total_cents)}.",
        }
    violation = report.violations[index]
    template, value, unit, text = _violation_reference(case, report, violation)
    return {
        "template_id": template,
        "source": "violation",
        "violation_index": index,
        "code": violation.code,
        "items": list(violation.items),
        "target": violation.target,
        "value": value,
        "unit": unit,
        "text": text,
    }


def _violation_reference(
    case: ExplanationCase, report: CheckReport, violation: Violation
) -> tuple[str, int | None, str | None, str]:
    code, cm, cents = violation.code, violation.amount_cm, violation.amount_cents
    if (cm is not None and cm <= 0) or (cents is not None and cents <= 0):
        raise ValueError("unsupported nonpositive measurement")
    qualitative = (code.lower(), None, None, QUALITATIVE[code])
    if code == "OVER_BUDGET":
        if cm is not None:
            raise ValueError("invalid money unit")
        if cents is None:
            return qualitative
        if report.total_cents is None or cents != report.total_cents - case.context.budget_cents:
            raise ValueError("wrong budget difference")
        return code.lower(), cents, "cents", f"Over budget by {_money(cents)}."
    if cents is not None:
        raise ValueError("unexpected money field")
    if cm is None:
        return qualitative
    height_subjects = {
        "CEILING_TOO_LOW": "Furniture height",
        "INSTALLATION_CLEARANCE_BLOCKED": "Required installation height",
    }
    height = code in height_subjects
    if code == "CLEARANCE_BLOCKED":
        slope_matches = sum(z.id == violation.target for z in case.room.sloped_zones)
        other_matches = sum(
            feature.id == violation.target
            for feature in [*case.room.obstacles, *case.room.openings]
        ) + sum(
            item.id == violation.target and item.id not in violation.items
            for item in case.plan.items
        )
        if violation.target is None or slope_matches + other_matches != 1:
            return qualitative
        height = slope_matches == 1
        height_subjects[code] = "Required operating height"
    elif code not in height_subjects and code not in {
        "ITEM_OVERLAP",
        "OBSTACLE_OVERLAP",
        "KEEP_FREE_BLOCKED",
        "DOOR_SWING_BLOCKED",
        "WINDOW_BLOCKED",
    }:
        raise ValueError("code has no measured length")
    if height:
        text = f"{height_subjects[code]} exceeds the available height by {cm} cm (rounded up)."
        return f"{code.lower()}_height", cm, "cm", text
    text = QUALITATIVE[code] + (
        f" Minimum axis-aligned separation for this conflict: {cm} cm (rounded up)."
    )
    return f"{code.lower()}_separation", cm, "cm", text


def _reference(case: ExplanationCase) -> dict[str, object]:
    # Recompute independently of the renderer. Never accept a matching hash alone.
    def packet(
        state: str, reason: str | None = None, report: CheckReport | None = None
    ) -> dict[str, object]:
        return {
            "renderer_version": AUDITED_RENDERER_VERSION,
            "state": state,
            "message": MESSAGES[state],
            "reason_code": reason,
            "input_hash": report.input_hash if report else None,
            "context_hash": report.context_hash if report else None,
            "checker_version": report.checker_version if report else None,
            "facts": [],
        }

    report = case.report
    if report is None:
        return packet("unavailable", "missing_report")
    if not report_is_current(report, case.room, case.plan, case.context):
        return packet("outdated", "stale_report")
    # A scorer-side checker exception is an audit error, not a confirmed renderer pass.
    fresh = verify_plan(case.room, case.plan, case.context)
    if not _same(
        fresh.model_dump(mode="json", exclude={"checked_at"}),
        report.model_dump(mode="json", exclude={"checked_at"}),
    ):
        return packet("unavailable", "report_mismatch")
    if not fresh.complete or fresh.input_issues:
        return packet("incomplete", "incomplete_check", fresh)
    result = packet("verified" if fresh.passed else "rejected", report=fresh)
    try:
        result["facts"] = (
            [_reference_fact(case, fresh, None)]
            if fresh.passed
            else [_reference_fact(case, fresh, index) for index in range(len(fresh.violations))]
        )
    except (ValueError, KeyError):
        return packet("unavailable", "unsupported_finding")
    return result


def score_explanations(
    study: ExplanationStudy, packets: ExplanationPackets, *, study_sha256: str
) -> dict[str, object]:
    """Compare complete bound packets to independently resolved fresh checker facts."""
    return score_captured_explanations(
        study, packets, study_sha256=study_sha256, study_type=ExplanationStudy
    )


def score_captured_explanations(
    study: ExplanationStudy,
    packets: ExplanationPackets,
    *,
    study_sha256: str,
    study_type: type[ExplanationStudy],
) -> dict[str, object]:
    """Trusted adapter reuse; the development reader and grader remain development-only.

    The caller must capture/authorize final inputs before supplying its explicit inherited
    study type. JSON cannot choose this type or bypass a final adapter's freeze gate.
    """
    if not issubclass(study_type, ExplanationStudy):
        raise TypeError("an inherited explanation study type is required")
    study = study_type.model_validate(study.model_dump())
    packets = ExplanationPackets.model_validate(packets.model_dump())
    if packets.study_sha256 != study_sha256:
        raise ValueError("packet batch refers to different study bytes")
    supplied = {entry.case_id: entry.packet for entry in packets.packets}
    if not set(supplied) <= {case.id for case in study.cases}:
        raise ValueError("unregistered explanation case")
    identity = _reference_identity()
    rows = []
    for case in study.cases:
        row: dict[str, object] = {
            "case_id": case.id,
            "input_sha256": sha256(_canonical(case.model_dump(mode="json"))),
            "state": "audit_error",
            "expected_state": None,
            "expected_numeric_facts": 0,
            "matched_numeric_facts": 0,
            "numeric_fact_agreement": None,
            "issues": [],
        }
        try:
            expected = _reference(case)
            reference_facts = expected["facts"]
            numeric = [f for f in reference_facts if f["value"] is not None]
            row.update(
                expected_state=expected["state"],
                expected_numeric_facts=len(numeric),
                reference_sha256=sha256(_canonical(expected)),
            )
            if case.id not in supplied:
                row["state"] = "missing"
                row["issues"] = ["missing_packet"]
            else:
                packet = supplied[case.id]
                row["packet_sha256"] = sha256(_canonical(packet))
                issues = []
                if not isinstance(packet, dict) or set(packet) != set(expected):
                    issues.append("packet_shape")
                else:
                    issues.extend(
                        f"packet_{key}"
                        for key, value in expected.items()
                        if key != "facts" and not _same(packet[key], value)
                    )
                    if not _same(packet["facts"], reference_facts):
                        issues.append("source_bound_facts")
                    # Any header/extra-fact error prevents numeric credit: numbers must
                    # belong to this exact complete packet, not appear somewhere in it.
                    if not issues:
                        row["matched_numeric_facts"] = len(numeric)
                row["issues"] = issues
                row["state"] = "matched" if not issues else "mismatch"
            if numeric:
                row["numeric_fact_agreement"] = row["matched_numeric_facts"] / len(numeric)
        except Exception as exc:
            row["error_type"] = type(exc).__name__
            row["issues"] = ["reference_audit_unavailable"]
        rows.append(row)
    count = sum(row["expected_numeric_facts"] for row in rows)
    matched = sum(row["matched_numeric_facts"] for row in rows)
    audit_errors = sum(row["state"] == "audit_error" for row in rows)
    unscorable_failures = sum(
        row["state"] != "matched" and row["expected_numeric_facts"] == 0 for row in rows
    )
    unchanged = identity == _reference_identity()
    exact_matches = sum(row["state"] == "matched" for row in rows)
    return {
        "scope": (
            "held_out_code_owned_explanation_packets"
            if study.partition == "held_out"
            else "development_code_owned_explanation_packets"
        ),
        "partition": study.partition,
        "purpose": study.purpose,
        "study_sha256": study_sha256,
        "registered_cases": len(rows),
        "states": dict(Counter(row["state"] for row in rows)),
        "expected_states": dict(Counter(row["expected_state"] for row in rows)),
        "exact_packet_matches": exact_matches if unchanged else 0,
        "all_registered_packets_match": bool(rows) and exact_matches == len(rows) and unchanged,
        "exact_packet_agreement": (
            exact_matches / len(rows) if rows and unchanged and not audit_errors else None
        ),
        "expected_numeric_facts": count,
        "matched_numeric_facts": matched if unchanged else 0,
        "numeric_fact_agreement": (
            matched / count
            if count and not audit_errors and not unscorable_failures and unchanged
            else None
        ),
        "failed_packets_without_numeric_reference": unscorable_failures,
        "reference_code_sha256": identity,
        "reference_code_unchanged": unchanged,
        "reference_audit_errors": audit_errors,
        "kpi_completion_certified": False,
        "model_calls": 0,
        "checker_version": CHECKER_VERSION,
        "rows": rows,
        "limitations": [
            "Only structured code-owned facts are audited; arbitrary model prose is not.",
            "Current source binding does not certify catalogue approval or physical fit.",
            "Missing and mismatched packets remain in the registered denominator.",
            "No numeric rate with zero facts, audit errors or failed "
            "zero-number-reference packets.",
            "The adapter owns partition/access provenance; no application integration "
            "or human evaluation is established by this arithmetic.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study", required=True, type=Path)
    parser.add_argument("--packets", required=True, type=Path)
    args = parser.parse_args()
    try:
        raw_study, value = _read(args.study.parent, args.study.name)
        study = ExplanationStudy.model_validate(value)
        raw_packets, value = _read(args.packets.parent, args.packets.name)
        packets = ExplanationPackets.model_validate(value)
        report = score_explanations(study, packets, study_sha256=sha256(raw_study))
        report["packets_sha256"] = sha256(raw_packets)
        report["scorer_sha256"] = sha256(Path(__file__).read_bytes())
        print(json.dumps(report, indent=2, allow_nan=False))
        return 0
    except (ValueError, OSError, RecursionError) as exc:
        print(f"Explanation audit failed ({type(exc).__name__}).", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
