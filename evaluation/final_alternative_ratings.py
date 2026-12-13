"""Gated saved style ratings for completed final-internal alternative runs.

No generation, engine replay, dataset access or authentication of human observations.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Literal

from pydantic import Field, JsonValue

from roomcraft_schema import CatalogueItem, Room
from roomcraft_schema.common import StrictModel

from . import alternatives, final, final_internal
from .benchmark import BenchmarkCase, CaseResult
from .dataset import Digest, sha256
from .freeze import (
    EvaluationCase,
    FreezeManifest,
    RoomInput,
    _invalid_constant,
    _json_object,
    _object,
)

ROOT = Path(__file__).resolve().parents[1]
LIMITATIONS = [
    "Saved ratings of captured held-out engine-library offers only; no production B execution.",
    "The independently recorded run digest binds evidence bytes; it does not authenticate authors.",
    "Rater IDs, purpose and observations are caller assertions, not certified human fieldwork.",
    "Repeated room/budget targets do not establish distinct products or the twenty-product study.",
    "Failed targets and unknown registrations remain explicit; missing ratings earn no score.",
    "No model calls, physical validation, live availability, UAT or KPI completion is certified.",
    "The final-request reference records authorization asserted by the caller; it cannot grant it.",
]


class FinalRunManifest(StrictModel):
    version: Literal["final-internal-evidence-1"]
    code_after: dict[str, JsonValue]
    files: dict[str, Digest] = Field(min_length=1)


class FinalTargetInput(StrictModel):
    target: alternatives.TargetInput
    configuration_sha256: Digest


def _identity() -> dict[str, str]:
    paths = [
        ROOT / "evaluation" / name
        for name in (
            "final_alternative_ratings.py",
            "alternatives.py",
            "final_internal.py",
            "freeze.py",
            "final.py",
            "benchmark.py",
            "dataset.py",
        )
    ]
    paths.extend((ROOT / "schema/roomcraft_schema").rglob("*.py"))
    paths.extend(ROOT / name for name in ("pyproject.toml", "uv.lock"))
    return {path.relative_to(ROOT).as_posix(): sha256(path.read_bytes()) for path in sorted(paths)}


def _capture(
    run_directory: Path, expected_sha256: str
) -> tuple[FinalRunManifest, dict[str, bytes]]:
    raw = alternatives._bytes(run_directory / "manifest.json")
    if sha256(raw) != expected_sha256:
        raise ValueError("final run manifest digest changed")
    manifest = FinalRunManifest.model_validate(_json_object(raw))
    captured = {"manifest.json": raw}
    size = len(raw)
    for relative, digest in manifest.files.items():
        path = PurePosixPath(relative)
        if (
            path.is_absolute()
            or ".." in path.parts
            or str(path) != relative
            or "\\" in relative
            or path.suffix not in {".json", ".jsonl"}
            or relative == "manifest.json"
        ):
            raise ValueError("run artifact path is invalid")
        content = alternatives._bytes(run_directory / relative)
        size += len(content)
        if size > alternatives.MAX_CAPTURE_BYTES or sha256(content) != digest:
            raise ValueError("final run evidence changed or exceeds capture limit")
        captured[relative] = content
    return manifest, captured


def _array(raw: bytes) -> list[dict]:
    value = json.loads(raw, object_pairs_hook=_object, parse_constant=_invalid_constant)
    json.dumps(value, allow_nan=False)
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError("expected an array of records")
    return value


@dataclass
class _FrozenRoom:
    registrations: dict[int, final_internal.FrozenInternalRequest]
    settings: final_internal.FrozenInternalRoom | None = None
    requests: dict[int, final.EngineRequest] | None = None
    room: Room | None = None
    invalid: bool = True


def _frozen_room(case: EvaluationCase, captured: dict[str, bytes]) -> _FrozenRoom:
    """Mirror the producer's two-stage parsing, retaining valid partial registrations."""
    frozen = _FrozenRoom(registrations={})
    try:
        raw = _json_object(captured["frozen/" + case.provenance_path])["internal_checks"]
        requests = raw.get("requests") if isinstance(raw, dict) else None
        if isinstance(requests, list) and len(requests) <= 3:
            duplicates = set()
            for value in requests:
                try:
                    registered = final_internal.FrozenInternalRequest.model_validate(value)
                except (ValueError, TypeError):
                    continue
                budget = registered.budget_cents
                if budget in frozen.registrations:
                    duplicates.add(budget)
                elif budget in case.budgets_cents:
                    frozen.registrations[budget] = registered
            for budget in duplicates:
                frozen.registrations.pop(budget, None)
        frozen.settings = final_internal.FrozenInternalRoom.model_validate(raw)
        if {r.budget_cents for r in frozen.settings.requests} != set(case.budgets_cents):
            raise ValueError("internal budgets differ from sealed inventory")
        expected = final.RoomEngineExpectations.model_validate_json(
            captured["frozen/" + case.expected_path]
        )
        if {r.budget_cents for r in expected.requests} != set(case.budgets_cents):
            raise ValueError("engine budgets differ from sealed inventory")
        frozen.room = RoomInput.model_validate_json(captured["frozen/" + case.input_path]).room
        frozen.requests = {r.budget_cents: r for r in expected.requests}
        frozen.invalid = False
    except (ValueError, KeyError, TypeError):
        pass
    return frozen


def _validate_target_source(
    envelope: FinalTargetInput,
    case: EvaluationCase,
    budget: int,
    frozen: _FrozenRoom,
    captured: dict[str, bytes],
) -> None:
    """Bind historical target facts without replaying any solver or checker."""
    if frozen.invalid or frozen.settings.alternatives is None:
        raise ValueError("executed target lacks valid frozen settings")
    target, settings = envelope.target, frozen.settings
    request = frozen.requests[budget]
    if (
        envelope.configuration_sha256
        != alternatives._digest(settings.alternatives.model_dump(mode="json"))
        or target.limits != settings.alternatives.limits
        or target.room != frozen.room
        or target.context != request.context
    ):
        raise ValueError("target configuration, room or context differs from frozen input")
    identifier = f"{case.id}__{budget}"
    benchmark = BenchmarkCase(
        identifier,
        case.source_group,
        "frozen_unmodified",
        frozen.room,
        request.selection,
        request.context,
        settings.source_limits,
    )
    expected_input = {
        "room": frozen.room.model_dump(mode="json"),
        "selection": request.selection.model_dump(mode="json"),
        "context": request.context.model_dump(mode="json"),
        "limits": settings.source_limits.model_dump(mode="json"),
        "input_hash": benchmark.input_hash(),
    }
    if expected_input != _json_object(captured[f"source/engine-inputs/{identifier}.json"]):
        raise ValueError("saved source engine input differs from frozen input")
    source = CaseResult.model_validate(
        _json_object(captured[f"source/raw-results/{identifier}.json"])
    )
    if (
        source.case_id != identifier
        or source.source_group != case.source_group
        or source.budget_cents != budget
        or source.input_hash != benchmark.input_hash()
        or not source.released
        or not source.recheck_passed
        or source.error_type is not None
        or source.recovery is None
        or not source.recovery.attempts
        or target.source != source.recovery.attempts[-1].result.plan
    ):
        raise ValueError("target source differs from captured released engine plan")


def _validate_run(
    manifest: FinalRunManifest, captured: dict[str, bytes]
) -> tuple[dict, dict, list[dict], list[dict], FreezeManifest]:
    run = _json_object(captured["run.json"])
    summary = _json_object(captured["summary.json"])
    if (
        run.get("version") != "final-internal-run-1"
        or run.get("partition") != "held_out"
        or run.get("code_before") != manifest.code_after
        or not manifest.code_after
        or summary.get("evidence_valid") is not True
        or sha256(captured["frozen-manifest.json"]) != run.get("freeze_sha256")
    ):
        raise ValueError("final run identity or original code was invalidated")
    seal = FreezeManifest.model_validate_json(captured["frozen-manifest.json"])
    held_out_paths = {
        name
        for case in seal.index.cases
        if case.partition == "held_out"
        for name in (case.input_path, case.expected_path, case.provenance_path)
    }
    for entry in seal.files:
        if entry.path in held_out_paths:
            raw = captured["frozen/" + entry.path]
            if sha256(raw) != entry.sha256 or len(raw) != entry.byte_count:
                raise ValueError("archived frozen input differs from its seal")
    slots = [_json_object(line) for line in captured["slots.jsonl"].splitlines()]
    rooms = [
        case for case in seal.index.cases if case.partition == "held_out" and case.kind == "room"
    ]
    expected_slots = [
        (f"room_{i}_budget_{j}", case, budget)
        for i, case in enumerate(rooms)
        for j, budget in enumerate(case.budgets_cents)
    ]
    if not rooms or len(slots) != len(expected_slots):
        raise ValueError("room-budget denominator differs from frozen inventory")
    frozen_rooms = {case.id: _frozen_room(case, captured) for case in rooms}
    registered, target_sources = {}, {}
    for slot, (identifier, case, budget) in zip(slots, expected_slots, strict=True):
        if (
            slot.get("slot_id") != identifier
            or slot.get("case_id") != case.id
            or slot.get("budget_cents") != budget
            or slot.get("source_group") != case.source_group
            or slot != _json_object(captured[f"slots/{identifier}.json"])
        ):
            raise ValueError("slot identity or saved row differs")
        frozen = frozen_rooms[case.id]
        request = frozen.registrations.get(budget)
        targets = request.alternative_targets if request else []
        if (
            slot.get("alternative_registration") != ("known" if request else "unknown")
            or slot.get("registered_alternative_targets") != targets
            or slot.get("purpose") != (frozen.settings.purpose if frozen.settings else None)
            or slot.get("provenance") != (frozen.settings.provenance if frozen.settings else None)
            or (slot.get("state") == "invalid_registration") != frozen.invalid
        ):
            raise ValueError("slot registration or purpose differs from frozen settings")
        for index, item_id in enumerate(targets):
            target_id = f"{identifier}_target_{index}"
            registered[target_id] = item_id
            target_sources[target_id] = (case, budget, frozen, slot)
    rows = _array(captured["alternatives.json"])
    if [row.get("target_id") for row in rows] != list(registered):
        raise ValueError("alternative targets differ from registered slot inventory")
    for row in rows:
        identifier = row["target_id"]
        state = row.get("state")
        case, budget, frozen, slot = target_sources[identifier]
        if state not in {
            "evaluated",
            "audit_failed",
            "evaluation_error",
            "invalid_registration",
            "source_unavailable",
        }:
            raise ValueError("unknown target outcome")
        if state in {"invalid_registration", "source_unavailable"}:
            source_product = (
                next(
                    (
                        item.product_id
                        for item in frozen.requests[budget].selection.items
                        if isinstance(item, CatalogueItem) and item.id == registered[identifier]
                    ),
                    None,
                )
                if frozen.requests
                else None
            )
            if (
                state != slot["state"]
                or row.get("offers") != []
                or row.get("reported_offers") != 0
                or row.get("registered_item_id") != registered[identifier]
                or row.get("source_product_id") != source_product
            ):
                raise ValueError("failed target coverage was changed")
            continue
        if slot["state"] in {"invalid_registration", "source_unavailable"}:
            raise ValueError("unavailable source cannot supply an executed target")
        if row != _json_object(captured[f"alternatives/{identifier}/grade.json"]):
            raise ValueError("target grade differs from registered result")
        raw_input = captured[f"alternatives/{identifier}/input.json"]
        envelope = FinalTargetInput.model_validate(_json_object(raw_input))
        target = envelope.target
        _validate_target_source(envelope, case, budget, frozen, captured)
        if (
            sha256(raw_input) != row.get("input_sha256")
            or target.target_item_id != registered[identifier]
        ):
            raise ValueError("alternative target input identity changed")
        source_product = next(
            (
                getattr(item, "product_id", None)
                for item in target.source.items
                if item.id == target.target_item_id
            ),
            None,
        )
        if row.get("source_product_id") != source_product:
            raise ValueError("source product identity changed")
        if state == "evaluation_error":
            if row.get("offers") != [] or row.get("audit_passed"):
                raise ValueError("errored target cannot supply verified offers")
            continue
        raw_path = f"alternatives/{identifier}/raw.json"
        if row.get("offers") or raw_path in captured:
            result = alternatives.AlternativeSearchResult.model_validate(
                _json_object(captured[raw_path])
            )
            if len(row["offers"]) != len(result.alternatives) or row.get("reported_offers") != len(
                result.alternatives
            ):
                raise ValueError("raw and graded offer coverage differ")
            for rank, (offer, option) in enumerate(
                zip(row["offers"], result.alternatives, strict=True), 1
            ):
                digest = alternatives._digest(
                    {
                        "target_id": identifier,
                        "input_sha256": sha256(raw_input),
                        "rank": rank,
                        "offer": option.model_dump(mode="json"),
                    }
                )
                if (
                    offer.get("rank") != rank
                    or offer.get("product_id") != option.product_id
                    or offer.get("offer_sha256") != digest
                ):
                    raise ValueError("raw and graded offer identities differ")
    expected_summary = final_internal.summarize(slots, rows, evidence_valid=True)
    expected_summary["purposes"] = sorted({slot["purpose"] for slot in slots if "purpose" in slot})
    if alternatives._encoded(summary) != alternatives._encoded(expected_summary):
        raise ValueError("summary differs from captured target and slot grades")
    return run, summary, slots, rows, seal


def score_final_ratings(
    run_directory: Path,
    expected_sha256: str,
    ratings_path: Path,
    *,
    final_evaluation_request: str,
) -> dict[str, object]:
    """Bind saved ratings to exact captured final outputs after explicit authorization."""
    if not final_evaluation_request.strip():
        raise PermissionError("an explicit team final-evaluation request is required")
    before = _identity()
    manifest, captured = _capture(run_directory, expected_sha256)
    run, summary, slots, rows, seal = _validate_run(manifest, captured)
    rating_raw = alternatives._bytes(ratings_path)
    batch = alternatives.RatingBatch.model_validate(_json_object(rating_raw))
    if batch.run_sha256 != expected_sha256:
        raise ValueError("ratings refer to a different final run")
    purposes = summary["purposes"]
    if batch.purpose == "provided_ratings" and (
        purposes != ["provided_evidence"] or any("purpose" not in slot for slot in slots)
    ):
        raise ValueError("authored or unknown-purpose evidence cannot become human observations")
    object_hash = alternatives._digest(
        {"rows": rows, "summary": summary, "ratings": batch.model_dump(mode="json")}
    )
    scores = alternatives._score_rating_rows(rows, batch)
    after = _identity()
    if before != after or object_hash != alternatives._digest(
        {"rows": rows, "summary": summary, "ratings": batch.model_dump(mode="json")}
    ):
        raise ValueError("rating grader code or captured objects changed during scoring")
    unknown = summary["slots_with_unknown_target_registration"]
    return {
        "version": "final-alternative-style-scores-1",
        "partition": "held_out",
        "scope": "held_out_engine_alternative_style_ratings_only",
        "inventory_scope": seal.index.scope,
        "run_sha256": expected_sha256,
        "freeze_sha256": run["freeze_sha256"],
        "source_files_sha256": manifest.files,
        "rating_file_sha256": sha256(rating_raw),
        "final_evaluation_request": final_evaluation_request,
        "code_before": before,
        "code_after": after,
        "evidence_valid": True,
        "run_purposes": purposes,
        "purpose": batch.purpose,
        "registered_room_budget_slots": summary["registered_room_budget_slots"],
        "slots_with_unknown_target_registration": unknown,
        "run_alternative_summary": summary["alternatives"],
        "eligible_source_targets": summary["alternatives"]["eligible_source_targets"],
        **scores,
        "rating_coverage_complete": scores["verified_offers"] > 0
        and scores["missing_rating_slots"] == 0,
        "registered_top_three_coverage_complete": scores["registered_targets"] > 0
        and unknown == 0
        and scores["fully_rated_top_three_targets"] == scores["registered_targets"],
        "twenty_product_study_completed": False,
        "kpi_completion_certified": False,
        "human_review": "pending",
        "limitations": LIMITATIONS,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--ratings", type=Path, required=True)
    parser.add_argument("--final-evaluation-request", required=True)
    args = parser.parse_args()
    try:
        report = score_final_ratings(
            args.run,
            args.expected_sha256,
            args.ratings,
            final_evaluation_request=args.final_evaluation_request,
        )
        print(json.dumps(report, indent=2, allow_nan=False))
        return int(not report["registered_top_three_coverage_complete"])
    except (OSError, ValueError, KeyError, TypeError, MemoryError, RecursionError) as exc:
        print(
            f"Final alternative ratings refused or failed ({type(exc).__name__}).", file=sys.stderr
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
