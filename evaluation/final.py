"""Offline final engine evidence, gated by an actual team request and recorded freeze digest.

Never call this runner on the real held-out set during development. Its tests construct
only temporary authored inputs. Frozen language cases remain explicitly unevaluated.
"""

from __future__ import annotations

import argparse
import json
import platform
import statistics
import subprocess
import sys
from collections import Counter
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from time import monotonic
from typing import Annotated, Literal

from pydantic import Field, StrictInt, model_validator

from roomcraft_schema import Plan, SolveLimits, VerificationContext, check_plan_against_room
from roomcraft_schema.common import StrictModel
from roomcraft_solver.checker import report_is_current

from .benchmark import ROOT, BenchmarkCase, CaseResult, evaluate_case
from .dataset import sha256
from .freeze import EvaluationCase, FreezeManifest, RoomInput, load_verified_frozen

FinalOutcome = Literal[
    "verified",
    "infeasible",
    "needs_substitution",
    "revision_limit",
    "timeout",
    "search_limit",
    "invalid_input",
    "error",
    "stopped",
]


class EngineRequest(StrictModel):
    """Frozen initial proposal/trusted context, never derived from an expected outcome."""

    budget_cents: Annotated[StrictInt, Field(gt=0)]
    selection: Plan
    context: VerificationContext
    acceptable_outcomes: list[FinalOutcome] | None = Field(default=None, min_length=1)

    @model_validator(mode="after")
    def _budget(self) -> EngineRequest:
        if (
            self.budget_cents != self.selection.budget_cents
            or self.budget_cents != self.context.budget_cents
        ):
            raise ValueError("request, selection and trusted budget must agree")
        if self.selection.placements or self.selection.verification is not None:
            raise ValueError("initial selection must not contain solved placements or verification")
        return self


class RoomEngineExpectations(StrictModel):
    """Versioned room expected_path contract, prepared and reviewed before freezing."""

    version: Literal["engine-room-expectations-1"] = "engine-room-expectations-1"
    requests: list[EngineRequest] = Field(min_length=3, max_length=3)

    @model_validator(mode="after")
    def _unique(self) -> RoomEngineExpectations:
        if len({request.budget_cents for request in self.requests}) != 3:
            raise ValueError("three distinct budget requests are required")
        return self


class FinalRequestResult(StrictModel):
    case_id: str
    request_id: str
    source_group: str
    origin: str
    budget_cents: int
    state: Literal["evaluated", "invalid_frozen_case", "evaluation_error"]
    frozen_artifacts: dict[str, str]
    engine: CaseResult | None = None
    acceptable_outcomes: list[FinalOutcome] | None = None
    expectation_matches: bool | None = None
    error_type: str | None = None
    measured_elapsed_s: float = Field(ge=0, allow_inf_nan=False)


LIMITATIONS = [
    "Engine-only room evaluation; this is partial evidence, not full proposal K1/K2/K6 completion.",
    "Frozen proposals and trusted contexts are fixtures, not the production B planning agent.",
    "No model, substitution callback, LLM-only baseline, live API or embeddings run.",
    "No physical room checks, real-user UAT, SUS, style ratings or measurement certification.",
    "Wish/edit inventory remains unevaluated; the production language pipeline is unavailable.",
    "Catalogue eligibility and provenance truth require human review, not checksum approval.",
    "Timings cover only engine/recheck; zero API calls/cost are not production K6 costs.",
    "A request reference records an assertion; it cannot authenticate or grant permission.",
]


def _write_bytes(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as handle:
        handle.write(content)


def _write_json(path: Path, value: object) -> None:
    _write_bytes(path, (json.dumps(value, indent=2, allow_nan=False) + "\n").encode("utf-8"))


def _code_identity() -> dict[str, object]:
    paths = [
        ROOT / "evaluation" / name
        for name in (
            "final.py",
            "freeze.py",
            "benchmark.py",
            "dataset.py",
            "prepare_data.py",
        )
    ]
    paths.extend((ROOT / "solver/src").rglob("*.py"))
    paths.extend((ROOT / "schema/roomcraft_schema").rglob("*.py"))
    paths.extend(ROOT / name for name in ("pyproject.toml", "uv.lock"))
    return {
        "source_hashes": {
            p.relative_to(ROOT).as_posix(): sha256(p.read_bytes()) for p in sorted(paths)
        },
        "python": platform.python_version(),
        "packages": {name: version(name) for name in ("ortools", "pydantic")},
        "git_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT)
        .decode()
        .strip(),
    }


def _evaluate_room(
    case: EvaluationCase,
    raw: dict[str, bytes],
    limits: SolveLimits,
    directory: Path,
) -> list[FinalRequestResult]:
    artifacts = {
        path: sha256(raw[path])
        for path in (
            case.input_path,
            case.expected_path,
            case.provenance_path,
        )
    }
    started = monotonic()
    try:
        room = RoomInput.model_validate_json(raw[case.input_path]).room
        expected = RoomEngineExpectations.model_validate_json(raw[case.expected_path])
        requests = {request.budget_cents: request for request in expected.requests}
        if set(requests) != set(case.budgets_cents):
            raise ValueError("frozen requests must cover exactly the inventory budgets")
    except Exception as exc:
        return [
            FinalRequestResult(
                case_id=case.id,
                request_id=f"{case.id}__{budget}",
                source_group=case.source_group,
                origin=case.origin,
                budget_cents=budget,
                state="invalid_frozen_case",
                frozen_artifacts=artifacts,
                error_type=type(exc).__name__,
                measured_elapsed_s=monotonic() - started,
            )
            for budget in case.budgets_cents
        ]
    results = []
    for budget in case.budgets_cents:
        request, request_id = requests[budget], f"{case.id}__{budget}"
        started = monotonic()
        engine, error, matches = None, None, None
        state = "invalid_frozen_case"
        try:
            if check_plan_against_room(request.selection, room):
                raise ValueError("frozen initial selection does not match the room")
            state = "evaluation_error"
            benchmark = BenchmarkCase(
                request_id,
                case.source_group,
                "frozen_unmodified",
                room.model_copy(deep=True),
                request.selection.model_copy(deep=True),
                request.context.model_copy(deep=True),
                limits.model_copy(deep=True),
            )
            original_hash = benchmark.input_hash()
            _write_json(
                directory / "engine-inputs" / (request_id + ".json"),
                {
                    "room": benchmark.room.model_dump(mode="json"),
                    "selection": benchmark.selection.model_dump(mode="json"),
                    "context": benchmark.context.model_dump(mode="json"),
                    "limits": benchmark.limits.model_dump(mode="json"),
                    "input_hash": original_hash,
                },
            )
            engine = evaluate_case(benchmark)
            # Retain raw output before diagnosing mutation or release-gate failures.
            _write_json(
                directory / "raw-results" / (request_id + ".json"), engine.model_dump(mode="json")
            )
            if benchmark.input_hash() != original_hash or engine.input_hash != original_hash:
                raise RuntimeError("engine evaluation changed or mismatched frozen inputs")
            if engine.released:
                final = engine.recovery.attempts[-1].result if engine.recovery else None
                recheck = engine.independent_recheck
                if (
                    final is None
                    or final.plan is None
                    or final.report is None
                    or not final.report.passed
                    or not final.report.complete
                    or recheck is None
                    or not recheck.complete
                    or not recheck.passed
                    or not report_is_current(
                        final.report, benchmark.room, final.plan, benchmark.context
                    )
                    or not report_is_current(recheck, benchmark.room, final.plan, benchmark.context)
                ):
                    raise RuntimeError("released plan lacks exact current independent evidence")
            state = "evaluated"
            if request.acceptable_outcomes is not None:
                matches = engine.outcome in request.acceptable_outcomes
        except Exception as exc:
            error = type(exc).__name__
        results.append(
            FinalRequestResult(
                case_id=case.id,
                request_id=request_id,
                source_group=case.source_group,
                origin=case.origin,
                budget_cents=budget,
                state=state,
                frozen_artifacts=artifacts,
                engine=engine,
                acceptable_outcomes=request.acceptable_outcomes,
                expectation_matches=matches,
                error_type=error,
                measured_elapsed_s=monotonic() - started,
            )
        )
    return results


def summarize_final(results: list[FinalRequestResult]) -> dict[str, object]:
    """Include invalid/error slots in all-request denominators; success requires current fit."""

    def success(row: FinalRequestResult) -> bool:
        return bool(
            row.state == "evaluated"
            and row.engine
            and row.engine.released
            and row.engine.recheck_passed
            and row.engine.error_type is None
        )

    released = sum(bool(r.engine and r.engine.released) for r in results)
    valid = sum(success(r) for r in results)
    timings = [r.engine.elapsed_s for r in results if r.state == "evaluated" and r.engine]
    successful_timings = [r.engine.elapsed_s for r in results if success(r)]
    initial_rejections = 0
    resolved = Counter()
    rejection_codes = Counter()
    for row in results:
        engine = row.engine
        if not engine or not engine.recovery:
            continue
        first = engine.recovery.attempts[0].result
        initial_rejections += int(first.status != "verified")
        for attempt in engine.recovery.attempts:
            rejection_codes.update(attempt.result.candidate_rejection_codes)
        if success(row):
            final = engine.recovery.attempts[-1]
            resolved[f"{final.revision_round}:{final.resolved_by}"] += 1
    return {
        "scope": "held_out_frozen_engine_rooms_only_partial",
        "room_budget_slots": len(results),
        "source_groups": len({r.source_group for r in results}),
        "evaluated_slots": sum(r.state == "evaluated" for r in results),
        "not_evaluated_or_error_slots": sum(r.state != "evaluated" for r in results),
        "released_plans": released,
        "independently_valid_released_plans": valid,
        "release_gate_or_evidence_failures": released - valid,
        "k1_engine_validity_of_released": valid / released if released else None,
        "k2_engine_plan_found_all_slots": valid / len(results) if results else None,
        "first_engine_solve_not_verified": initial_rejections,
        "initial_solve_observed_slots": sum(bool(r.engine and r.engine.recovery) for r in results),
        "initial_proposal_rejection_rate": None,
        "initial_proposal_rejection_limitation": "No B agent proposal execution.",
        "success_by_round_and_resolver": dict(resolved),
        "candidate_rejection_codes": dict(rejection_codes),
        "outcomes_all_slots": dict(
            Counter(r.engine.outcome if r.engine else r.state for r in results)
        ),
        "engine_invalid_input_slots": sum(
            bool(r.engine and r.engine.outcome == "invalid_input") for r in results
        ),
        "room_budget_slots_by_origin": dict(Counter(r.origin for r in results)),
        "engine_error_slots": sum(bool(r.engine and r.engine.error_type) for r in results),
        "adjudicated_outcome_slots": sum(r.expectation_matches is not None for r in results),
        "outcome_label_mismatches": sum(r.expectation_matches is False for r in results),
        "median_engine_seconds_all_executed": statistics.median(timings) if timings else None,
        "median_engine_seconds_successful_plans": statistics.median(successful_timings)
        if successful_timings
        else None,
        "model_calls": 0,
        "api_cost_eur_engine_only": 0,
        "production_k6_time_or_cost": None,
        "full_proposal_kpi_claim": None,
        "limitations": LIMITATIONS,
    }


def run_final(
    root: Path,
    manifest_path: Path,
    *,
    expected_sha256: str,
    final_evaluation_request: str,
    limits: SolveLimits,
    output: Path,
) -> dict[str, object]:
    """All held-out file reads happen inside the gate, once; execution uses captured bytes."""
    if not final_evaluation_request.strip():
        raise PermissionError("an explicit team final-evaluation request is required")
    limits = SolveLimits.model_validate(limits.model_dump())
    if output.exists() or output.is_symlink():
        raise ValueError("final evidence directory must be new; never overwrite a previous run")
    before = _code_identity()
    snapshot = load_verified_frozen(
        root,
        manifest_path,
        expected_sha256=expected_sha256,
        final_evaluation_request=final_evaluation_request,
    )
    manifest = FreezeManifest.model_validate_json(snapshot.manifest_bytes)
    captured = dict(snapshot.held_out_bytes)
    rooms = [
        case
        for case in manifest.index.cases
        if case.partition == "held_out" and case.kind == "room"
    ]
    omitted = [
        case
        for case in manifest.index.cases
        if case.partition == "held_out" and case.kind != "room"
    ]
    output.mkdir(parents=True, exist_ok=False)
    _write_bytes(output / "frozen-manifest.json", snapshot.manifest_bytes)
    for path, raw in captured.items():
        _write_bytes(output / "sealed-artifacts" / path, raw)
    run = {
        "runner_version": "final-engine-1",
        "started_at": datetime.now(UTC).isoformat(),
        "scope": "held_out_frozen_engine_rooms_only_partial",
        "inventory_scope": manifest.index.scope,
        "manifest_sha256": expected_sha256,
        "final_evaluation_request": final_evaluation_request,
        "limits": limits.model_dump(mode="json"),
        "code_identity_before": before,
        "frozen_artifacts": {path: sha256(raw) for path, raw in captured.items()},
        "requested_room_budget_slots": sum(len(case.budgets_cents) for case in rooms),
        "unevaluated_language_cases": [
            {
                "id": case.id,
                "kind": case.kind,
                "reason": "Engine runner does not execute wish/edit pipelines.",
            }
            for case in omitted
        ],
        "source_cases": [case.model_dump(mode="json") for case in rooms],
        "limitations": LIMITATIONS,
    }
    _write_json(output / "run.json", run)
    results = []
    with (output / "requests.jsonl").open("x", encoding="utf-8", newline="\n") as stream:
        for case in rooms:
            for result in _evaluate_room(case, captured, limits, output):
                results.append(result)
                stream.write(result.model_dump_json() + "\n")
                stream.flush()
    summary = summarize_final(results)
    after = _code_identity()
    summary.update(
        {
            "inventory_scope": manifest.index.scope,
            "room_cases": len(rooms),
            "unevaluated_language_cases": len(omitted),
            "requested_room_budget_slots": run["requested_room_budget_slots"],
            "completed_record_slots": len(results),
            "code_unchanged_during_run": before == after,
            "evidence_valid": before == after
            and len(results) == run["requested_room_budget_slots"],
        }
    )
    if not summary["evidence_valid"]:
        summary["k1_engine_validity_of_released"] = None
        summary["k2_engine_plan_found_all_slots"] = None
        summary["rate_suppression_reason"] = "Runtime identity or completed-slot count changed."
    _write_json(output / "code-identity-after.json", after)
    _write_json(output / "summary.json", summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--final-evaluation-request", required=True)
    parser.add_argument("--time-limit", type=float, default=3.0)
    parser.add_argument("--max-candidates", type=int, default=40)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        summary = run_final(
            args.root,
            args.manifest,
            expected_sha256=args.expected_sha256,
            final_evaluation_request=args.final_evaluation_request,
            limits=SolveLimits(time_limit_s=args.time_limit, max_candidates=args.max_candidates),
            output=args.output,
        )
        print(json.dumps({"output": str(args.output), "summary": summary}, indent=2))
        return int(
            bool(
                not summary["evidence_valid"]
                or summary["not_evaluated_or_error_slots"]
                or summary["release_gate_or_evidence_failures"]
                or summary["engine_error_slots"]
                or summary["engine_invalid_input_slots"]
                or summary["outcome_label_mismatches"]
            )
        )
    except (OSError, ValueError, RecursionError) as exc:
        print(f"Final evaluation refused or failed ({type(exc).__name__}): {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
