"""Development-only engine benchmark. No model, product API, frozen inputs or KPI claim."""

from __future__ import annotations

import argparse
import json
import math
import os
import platform
import statistics
import subprocess
import sys
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from time import monotonic
from typing import Annotated, Literal

from pydantic import Field, StrictInt, model_validator

from roomcraft_schema import (
    CatalogueItem,
    CheckPolicy,
    CheckReport,
    DoorOpening,
    KeepFreeZone,
    Obstacle,
    Plan,
    Preference,
    ProductSnapshot,
    RecoveryResult,
    Room,
    SlopedZone,
    SolveLimits,
    VerificationContext,
    WindowOpening,
)
from roomcraft_schema.common import StrictModel
from roomcraft_solver.checker import report_is_current, verify_plan
from roomcraft_solver.recovery import solve_with_recovery

from .dataset import DevelopmentRoom, SourceSplit, sha256
from .prepare_data import validate_development, write_immutable

ROOT = Path(__file__).resolve().parents[1]


class SyntheticProfile(StrictModel):
    kind: Literal["synthetic_engine_fixture"]
    description: str = Field(min_length=1)
    budgets_cents: tuple[StrictInt, StrictInt, StrictInt]
    policy: CheckPolicy
    products: dict[str, ProductSnapshot]

    @model_validator(mode="after")
    def _fixture_scope(self) -> SyntheticProfile:
        low, middle, high = self.budgets_cents
        if not (0 < low < 30000 <= middle <= 70000 < high):
            raise ValueError("benchmark needs all three proposal budget bands")
        if set(self.products) != {"test_bed", "test_desk", "test_chair", "test_wardrobe"}:
            raise ValueError("this stress profile requires four explicitly synthetic products")
        if any(p.delivery_mode != "per_item" for p in self.products.values()):
            raise ValueError("this fixture uses explicit per-item test fees")
        return self


@dataclass(frozen=True)
class BenchmarkCase:
    id: str
    source_group: str
    variant: str
    room: Room
    selection: Plan
    context: VerificationContext
    limits: SolveLimits

    def input_hash(self) -> str:
        payload = {
            "case": self.id,
            "source_group": self.source_group,
            "variant": self.variant,
            "room": self.room.model_dump(mode="json"),
            "selection": self.selection.model_dump(mode="json"),
            "context": self.context.model_dump(mode="json"),
            "limits": self.limits.model_dump(mode="json"),
        }
        return sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode())


class CaseResult(StrictModel):
    case_id: str
    source_group: str
    variant: str
    budget_cents: StrictInt
    input_hash: str
    outcome: str
    elapsed_s: Annotated[float, Field(ge=0, allow_inf_nan=False)]
    revision_rounds: Annotated[StrictInt, Field(ge=0, le=3)]
    resolved_by: Literal["initial", "rule", "agent"] | None
    recovery: RecoveryResult | None = None
    independent_recheck: CheckReport | None = Field(
        default=None,
        description="Legacy name: repeated release checker; consistency, not a new K1 audit.",
    )
    released: bool
    recheck_passed: bool
    error_type: str | None = None
    model_calls: Literal[0] = 0
    api_cost_eur: Literal[0] = 0
    cost_scope: Literal["engine_only_no_model_calls"] = "engine_only_no_model_calls"


def build_cases(
    records: list[DevelopmentRoom],
    profile: SyntheticProfile,
    limits: SolveLimits,
    split: SourceSplit,
) -> list[BenchmarkCase]:
    """Augment after source allocation; all three budgets retain the same source group."""
    if {r.source_id for r in records} != set(split.dev) or len(records) != len(split.dev):
        raise ValueError("benchmark rooms must exactly match the development allocation")
    profile_id = "synthetic:" + sha256(profile.model_dump_json().encode())
    cases = []
    for index, record in enumerate(records):
        room, variant = _augment(record.room, index, profile.policy.walkway_width_cm)
        for budget in profile.budgets_cents:
            context = VerificationContext(
                policy=profile.policy.model_copy(deep=True),
                budget_cents=budget,
                catalogue_snapshot=profile_id,
                products=profile.products,
                required_item_ids=["bed", "desk", "chair"],
                access_sides={name: ["front"] for name in ("bed", "desk", "chair", "wardrobe")},
                entrance_id="entry",
            )
            preferences = [
                Preference(type="against_wall", item="bed", weight=2),
                Preference(type="against_wall", item="wardrobe", weight=1),
                Preference(type="near", item="chair", target="desk", weight=2),
            ]
            window = next((w for w in room.openings if isinstance(w, WindowOpening)), None)
            if window is not None:
                preferences.append(Preference(type="near", item="desk", target=window.id, weight=1))
            case_id = f"{room.id}_{variant}_{budget}"
            selection = Plan(
                schema_version="1.0",
                id=case_id,
                room_id=room.id,
                room_revision=room.revision,
                catalogue_snapshot=profile_id,
                budget_cents=budget,
                preferences=preferences,
                items=[
                    CatalogueItem(
                        id=name,
                        source="catalogue",
                        product_id="test_" + name,
                        snapshot=profile.products["test_" + name].model_copy(deep=True),
                        role="optional" if name == "wardrobe" else "must_have",
                        priority=priority,
                    )
                    for priority, name in enumerate(("bed", "desk", "chair", "wardrobe"), start=1)
                ],
            )
            cases.append(
                BenchmarkCase(case_id, record.source_id, variant, room, selection, context, limits)
            )
    return cases


def _augment(original: Room, index: int, walkway_width_cm: int = 60) -> tuple[Room, str]:
    room = original.model_copy(deep=True)
    w, d = room.bounding_box()
    variant = ("flat", "slope", "radiator", "keep_free")[index % 4]
    if variant == "slope":
        wall = _slope_wall(room, 120 + walkway_width_cm)
        if wall is None:
            return room, "slope_skipped_no_safe_wall"
        room.sloped_zones.append(
            SlopedZone(
                id="authored_slope",
                wall=wall,
                low_height_cm=100,
                full_height_at_cm=120,
            )
        )
    elif variant == "radiator":
        window = next((o for o in room.openings if isinstance(o, WindowOpening)), None)
        if window is None:
            raise ValueError(
                "radiator augmentation requires an existing window; no silent fallback"
            )
        length = min(80, window.width_cm)
        offset = window.offset_cm
        x, y, dx, dy = (
            (offset, 0, length, 15)
            if window.wall == 0
            else (w - 15, offset, 15, length)
            if window.wall == 1
            else (w - offset - length, d - 15, length, 15)
            if window.wall == 2
            else (0, d - offset - length, 15, length)
        )
        room.obstacles.append(
            Obstacle(
                id="authored_radiator",
                kind="radiator",
                x_cm=x,
                y_cm=y,
                w_cm=dx,
                d_cm=dy,
                height_cm=60,
            )
        )
    elif variant == "keep_free":
        room.keep_free_zones.append(
            KeepFreeZone(
                id="authored_keep_free",
                x_cm=w // 3,
                y_cm=d // 3,
                w_cm=60,
                d_cm=120,
            )
        )
    if variant != "flat":
        room.revision += 1
    return Room.model_validate(room.model_dump()), variant


def _slope_wall(room: Room, door_distance_cm: int) -> int | None:
    """Keep the full doorway and walking approach outside the authored low-roof band."""
    doors = [o for o in room.openings if isinstance(o, DoorOpening)]
    endpoints = []
    for door in doors:
        start, end = room.outline[door.wall], room.outline[(door.wall + 1) % len(room.outline)]
        dx, dy = end.x_cm - start.x_cm, end.y_cm - start.y_cm
        length = math.hypot(dx, dy)
        for offset in (door.offset_cm, door.offset_cm + door.width_cm):
            endpoints.append((start.x_cm + dx * offset / length, start.y_cm + dy * offset / length))
    for wall, start in enumerate(room.outline):
        end = room.outline[(wall + 1) % len(room.outline)]
        dx, dy = end.x_cm - start.x_cm, end.y_cm - start.y_cm
        if (dx and dy) or any(door.wall == wall for door in doors):
            continue
        length = math.hypot(dx, dy)
        if endpoints and all(
            (-dy * (x - start.x_cm) + dx * (y - start.y_cm)) / length >= door_distance_cm
            for x, y in endpoints
        ):
            return wall
    return None


def evaluate_case(case: BenchmarkCase) -> CaseResult:
    """Keep every outcome and repeat the release checker as a consistency check."""
    start = monotonic()
    recovery, recheck, error = None, None, None
    released, passed, resolved_by, rounds, outcome = False, False, None, 0, "error"
    try:
        recovery = solve_with_recovery(case.room, case.selection, case.context, case.limits)
        final = recovery.attempts[-1]
        rounds = final.revision_round
        outcome = final.result.status if recovery.status == "stopped" else recovery.status
        released = final.result.plan is not None
        if released:
            recheck = verify_plan(case.room, final.result.plan, case.context)
            passed = (
                recheck.passed
                and final.result.report.passed
                and report_is_current(
                    final.result.report, case.room, final.result.plan, case.context
                )
            )
        if passed:
            resolved_by = final.resolved_by
    except Exception as exc:
        # Record the failed request, never silently skip it or log user/provider content.
        error = type(exc).__name__
        outcome = "error"
    return CaseResult(
        case_id=case.id,
        source_group=case.source_group,
        variant=case.variant,
        budget_cents=case.context.budget_cents,
        input_hash=case.input_hash(),
        outcome=outcome,
        elapsed_s=monotonic() - start,
        revision_rounds=rounds,
        resolved_by=resolved_by,
        recovery=recovery,
        independent_recheck=recheck,
        released=released,
        recheck_passed=passed,
        error_type=error,
    )


def summarize(results: list[CaseResult]) -> dict[str, object]:
    """Preserve request/released-plan denominators; no released plans is undefined K1-like rate."""
    released = sum(r.released for r in results)
    passed = sum(r.released and r.recheck_passed for r in results)
    elapsed = sorted(r.elapsed_s for r in results)
    rejections = Counter()
    candidate_rejections = Counter()
    for result in results:
        if result.recovery is not None:
            for attempt in result.recovery.attempts:
                candidate_rejections.update(attempt.result.candidate_rejection_codes)
                report = attempt.result.report
                if report is not None and not report.passed:
                    rejections.update(v.code for v in report.violations)
                    rejections.update(i.code for i in report.input_issues)
    return {
        "scope": "synthetic_engine_development_only",
        "requests": len(results),
        "source_rooms": len({r.source_group for r in results}),
        "released_plans": released,
        "independently_passed": passed,
        "recheck_scope": "same_release_checker_consistency",
        "release_gate_failures": released - passed,
        "requests_using_grid_search": sum(
            bool(r.recovery and any(a.result.grid_search_attempted for a in r.recovery.attempts))
            for r in results
        ),
        "pass_rate_of_released": passed / released if released else None,
        "plan_found_rate_all_requests": passed / len(results) if results else None,
        "outcomes": dict(Counter(r.outcome for r in results)),
        "success_by_resolver": dict(Counter(r.resolved_by for r in results if r.recheck_passed)),
        "total_candidates": sum(
            sum(a.result.attempts for a in r.recovery.attempts) for r in results if r.recovery
        ),
        "optional_items_retained": sum(
            sum(isinstance(i, CatalogueItem) and i.role == "optional" for i in final.items)
            for r in results
            if r.recovery and (final := r.recovery.attempts[-1].result.plan) is not None
        ),
        "revision_rounds": dict(Counter(r.revision_rounds for r in results)),
        "rejection_codes_all_attempts": dict(rejections),
        "candidate_rejection_codes": dict(candidate_rejections),
        "median_engine_seconds": statistics.median(elapsed) if elapsed else None,
        "p95_engine_seconds_nearest_rank": elapsed[math.ceil(0.95 * len(elapsed)) - 1]
        if elapsed
        else None,
        "model_calls": 0,
        "api_cost_eur_engine_only": 0,
        "limitations": [
            "Repeated release checker is a consistency check, not an independent K1 experiment.",
            "Synthetic facts/policy; not a buyable-plan or production-catalogue result.",
            "Dev inputs only; not held-out K1/K2/K6, physical checks, style/layout ratings or UAT.",
            "No real agent; substitution-needed results remain unresolved and in the denominator.",
            "Engine timings/costs exclude product API, models, embeddings, database and browser.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", type=Path, default=ROOT / "evaluation/data/source-split.json")
    parser.add_argument("--rooms", type=Path, default=ROOT / "evaluation/data/dev")
    parser.add_argument(
        "--profile", type=Path, default=ROOT / "evaluation/data/synthetic-engine-profile.json"
    )
    parser.add_argument("--time-limit", type=float, default=3.0)
    parser.add_argument("--max-candidates", type=int, default=40)
    parser.add_argument(
        "--max-recovery-candidates",
        type=int,
        default=0,
        help="Extra candidates shared by revisions within the unchanged time limit (default 0).",
    )
    parser.add_argument(
        "--max-cases", type=int, help="Explicit partial smoke run; recorded in the manifest"
    )
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    limits = SolveLimits(
        time_limit_s=args.time_limit,
        max_candidates=args.max_candidates,
        max_recovery_candidates=args.max_recovery_candidates,
    )
    split = SourceSplit.model_validate_json(args.split.read_text(encoding="utf-8"))
    profile = SyntheticProfile.model_validate_json(args.profile.read_text(encoding="utf-8"))
    records = validate_development(args.rooms, split)
    cases = build_cases(records, profile, limits, split)
    full_count = len(cases)
    if args.max_cases is not None:
        if args.max_cases < 1:
            parser.error("max-cases must be positive")
        cases = cases[: args.max_cases]
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    directory = args.output or ROOT / "artifacts/evaluation" / ("dev-" + stamp)
    directory.mkdir(parents=True, exist_ok=False)
    manifest = {
        "started_at": stamp,
        "scope": "synthetic_engine_development_only",
        "full_case_count": full_count,
        "selected_case_count": len(cases),
        "limits": limits.model_dump(),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "logical_cpus": os.cpu_count(),
        "ortools": version("ortools"),
        "git_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT)
        .decode()
        .strip(),
        "git_dirty": bool(subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT)),
        "source_hashes": {
            path.relative_to(ROOT).as_posix(): sha256(path.read_bytes())
            for folder in ("evaluation", "solver/src", "schema/roomcraft_schema")
            for path in sorted((ROOT / folder).rglob("*"))
            if path.is_file() and path.suffix == ".py"
        },
        "input_files": {
            path.as_posix(): sha256(path.read_bytes())
            for path in [
                args.split,
                args.profile,
                *(args.rooms / (source + ".json") for source in split.dev),
            ]
        },
        "cases": {case.id: case.input_hash() for case in cases},
    }
    write_immutable(directory / "manifest.json", json.dumps(manifest, indent=2) + "\n")
    results = []
    with (directory / "requests.jsonl").open("x", encoding="utf-8", newline="\n") as handle:
        for index, case in enumerate(cases, 1):
            result = evaluate_case(case)
            results.append(result)
            handle.write(result.model_dump_json() + "\n")
            handle.flush()
            print(
                f"{index}/{len(cases)} {case.id}: {result.outcome} ({result.elapsed_s:.3f}s)",
                flush=True,
            )
    summary = summarize(results)
    write_immutable(directory / "summary.json", json.dumps(summary, indent=2) + "\n")
    print(json.dumps({"output": str(directory), "summary": summary}, indent=2))
    return 1 if summary["release_gate_failures"] or any(r.error_type for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
