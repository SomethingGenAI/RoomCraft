"""Development-only paired on/off engine evaluation; no model or held-out access."""

from __future__ import annotations

import argparse
import json
import platform
import statistics
import subprocess
from collections import Counter
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from time import monotonic
from typing import Literal, get_args

from pydantic import Field

from roomcraft_schema import CatalogueItem, CheckReport, SolveLimits, VerificationContext
from roomcraft_schema.common import StrictModel
from roomcraft_schema.feng_shui import (
    FengShuiBed,
    FengShuiConfig,
    FengShuiReport,
    FengShuiRuleId,
)
from roomcraft_solver.checker import report_is_current, verify_plan
from roomcraft_solver.feng_shui import score_feng_shui

from .benchmark import ROOT, BenchmarkCase, CaseResult, SyntheticProfile, build_cases, evaluate_case
from .benchmark import summarize as summarize_engine
from .dataset import SourceSplit, sha256
from .prepare_data import validate_development, write_immutable

RULE_IDS: tuple[str, ...] = get_args(FengShuiRuleId)


class ModeEvaluation(StrictModel):
    engine: CaseResult
    assessment_state: Literal[
        "scored", "no_released_plan", "release_gate_failed", "recheck_failed", "error"
    ]
    scoring_check: CheckReport | None = None
    assessment: FengShuiReport | None = None
    assessment_elapsed_s: float = Field(ge=0, allow_inf_nan=False)
    assessment_error_type: str | None = None


class PairEvaluation(StrictModel):
    case_id: str
    source_group: str
    hard_inputs_hash: str
    run_order: Literal["standard_then_enabled", "enabled_then_standard"]
    standard: ModeEvaluation
    enabled: ModeEvaluation


def case_payload(case: BenchmarkCase, *, hard_only: bool = False) -> dict[str, object]:
    """Retain all inputs; only the explicit cultural configuration may differ between arms."""
    context = case.context.model_dump(mode="json")
    if hard_only:
        context.pop("feng_shui", None)
    return {
        "case_id": case.id,
        "source_group": case.source_group,
        "variant": case.variant,
        "room": case.room.model_dump(mode="json"),
        "selection": case.selection.model_dump(mode="json"),
        "context": context,
        "limits": case.limits.model_dump(mode="json"),
    }


def _digest(value: object) -> str:
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode())


def assert_input_parity(standard: BenchmarkCase, enabled: BenchmarkCase) -> str:
    """Reject unequal rooms, selections, pins, money, facts, preferences or resource limits."""
    if standard.context.feng_shui is not None or enabled.context.feng_shui is None:
        raise ValueError("comparison needs one standard arm and one explicitly enabled arm")
    a, b = case_payload(standard, hard_only=True), case_payload(enabled, hard_only=True)
    if a != b:
        raise ValueError("paired hard inputs, standard preferences and limits must be identical")
    return _digest(a)


def make_pair(case: BenchmarkCase) -> tuple[BenchmarkCase, BenchmarkCase]:
    """Author headboard semantics for test_bed only; never infer a real product's role."""
    bed = next((item for item in case.selection.items if item.id == "bed"), None)
    if (
        case.context.feng_shui is not None
        or not case.context.catalogue_snapshot.startswith("synthetic:sha256:")
        or not isinstance(bed, CatalogueItem)
        or bed.product_id != "test_bed"
        or bed.snapshot != case.context.products.get("test_bed")
    ):
        raise ValueError("this dev comparison requires the explicit synthetic test_bed fixture")
    arms = [
        BenchmarkCase(
            case.id,
            case.source_group,
            case.variant,
            case.room.model_copy(deep=True),
            case.selection.model_copy(deep=True),
            case.context.model_copy(deep=True),
            case.limits.model_copy(deep=True),
        )
        for _ in range(2)
    ]
    arms[1].context.feng_shui = FengShuiConfig(
        beds=[
            FengShuiBed(
                item_id="bed",
                product_id="test_bed",
                catalogue_snapshot=case.context.catalogue_snapshot,
                headboard_side="back",
                semantics_confirmed=True,
            )
        ]
    )
    assert_input_parity(*arms)
    return arms[0], arms[1]


def evaluate_mode(
    case: BenchmarkCase, scoring_context: VerificationContext, *, raw_path: Path | None = None
) -> ModeEvaluation:
    """Retain the original outcome, then score its unchanged layout under a fresh hard check."""
    original_inputs = case_payload(case)
    engine = evaluate_case(case)
    if raw_path is not None:
        write_immutable(raw_path, engine.model_dump_json(indent=2) + "\n")
    started = monotonic()
    state, check, assessment, error = "no_released_plan", None, None, None
    try:
        if original_inputs != case_payload(case):
            raise ValueError("engine mutated comparison inputs")
        if engine.released:
            state = "release_gate_failed"
            if engine.recheck_passed and engine.recovery is not None:
                final = engine.recovery.attempts[-1].result
                if final.plan is None:
                    raise ValueError("released result lacks its raw plan")
                before = final.plan.model_dump(mode="json")
                # In particular, the standard report has the wrong context identity for
                # cultural scoring. Recheck raw geometry; do not move or repair anything.
                check = verify_plan(case.room, final.plan, scoring_context)
                state = "recheck_failed"
                if check.passed and report_is_current(
                    check, case.room, final.plan, scoring_context
                ):
                    assessment = score_feng_shui(
                        case.room, final.plan, scoring_context, check, objective_mode="recheck_only"
                    )
                    if assessment is None or (
                        assessment.input_hash != check.input_hash
                        or assessment.context_hash != check.context_hash
                    ):
                        raise ValueError("missing or mismatched cultural assessment")
                    keys = [(r.item_id, r.rule_id) for r in assessment.rules]
                    if len(keys) != len(set(keys)) or any(
                        item != "bed" or rule not in RULE_IDS for item, rule in keys
                    ):
                        raise ValueError("unexpected or duplicate rule result")
                    state = "scored"
                if before != final.plan.model_dump(mode="json"):
                    raise ValueError("scoring mutated the original layout")
    except Exception as exc:
        state, error = "error", type(exc).__name__
    return ModeEvaluation(
        engine=engine,
        assessment_state=state,
        scoring_check=check,
        assessment=assessment,
        assessment_elapsed_s=monotonic() - started,
        assessment_error_type=error,
    )


def evaluate_pair(
    standard: BenchmarkCase,
    enabled: BenchmarkCase,
    *,
    enabled_first: bool = False,
    raw_directory: Path | None = None,
) -> PairEvaluation:
    """Run each arm once, with separately retained results and no repairs/substitutions."""
    identity = assert_input_parity(standard, enabled)
    cases = {"standard": standard, "enabled": enabled}
    order = ("enabled", "standard") if enabled_first else ("standard", "enabled")
    results = {}
    for name in order:
        results[name] = evaluate_mode(
            cases[name],
            enabled.context.model_copy(deep=True),
            raw_path=raw_directory / (name + ".json") if raw_directory else None,
        )
    return PairEvaluation(
        case_id=standard.id,
        source_group=standard.source_group,
        hard_inputs_hash=identity,
        run_order="enabled_then_standard" if enabled_first else "standard_then_enabled",
        **results,
    )


def _rule_map(mode: ModeEvaluation) -> dict[str, str]:
    if mode.assessment_state != "scored" or mode.assessment is None:
        return {}
    return {r.rule_id: r.status for r in mode.assessment.rules if r.item_id == "bed"}


def _arm_summary(modes: list[ModeEvaluation]) -> dict[str, object]:
    rules = {}
    for rule in RULE_IDS:
        statuses = [_rule_map(mode).get(rule) for mode in modes]
        counts = Counter(statuses)
        rules[rule] = {
            "expected": len(modes),
            "assessed": counts["satisfied"] + counts["unsatisfied"],
            "satisfied": counts["satisfied"],
            "unsatisfied": counts["unsatisfied"],
            "not_assessed_including_missing": counts["not_assessed"] + counts[None],
            "missing_report_or_rule": counts[None],
        }
    originals = [
        mode.engine.recovery.attempts[-1].result.feng_shui
        for mode in modes
        if mode.engine.recovery is not None
    ]
    return {
        "engine": summarize_engine([mode.engine for mode in modes]),
        "assessment_states": dict(Counter(mode.assessment_state for mode in modes)),
        "assessment_error_types": dict(
            Counter(mode.assessment_error_type for mode in modes if mode.assessment_error_type)
        ),
        "rules": rules,
        "original_feng_shui_objective_modes": dict(
            Counter(report.objective_mode for report in originals if report is not None)
        ),
        "requests_without_original_feng_shui_report": len(modes)
        - sum(report is not None for report in originals),
        "median_extra_recheck_and_scoring_seconds": statistics.median(
            mode.assessment_elapsed_s for mode in modes
        )
        if modes
        else None,
    }


def summarize(results: list[PairEvaluation]) -> dict[str, object]:
    """Failures/missing reports remain in K1/K2 and per-rule denominators."""
    if len({result.case_id for result in results}) != len(results):
        raise ValueError("duplicate paired case identities")
    paired = Counter()
    penalties = []
    for result in results:
        a = result.standard.engine.released and result.standard.engine.recheck_passed
        b = result.enabled.engine.released and result.enabled.engine.recheck_passed
        paired[
            "both_verified"
            if a and b
            else "standard_only"
            if a
            else "enabled_only"
            if b
            else "neither"
        ] += 1
        ra, rb = _rule_map(result.standard), _rule_map(result.enabled)
        if (
            a
            and b
            and all(ra.get(r) in ("satisfied", "unsatisfied") for r in RULE_IDS)
            and all(rb.get(r) in ("satisfied", "unsatisfied") for r in RULE_IDS)
        ):
            penalties.append(
                (
                    result.standard.assessment.weighted_penalty,
                    result.enabled.assessment.weighted_penalty,
                )
            )
    n = len(penalties)
    return {
        "scope": "synthetic_engine_feng_shui_on_off_development_only",
        "requested_pairs": len(results),
        "source_rooms": len({r.source_group for r in results}),
        "standard": _arm_summary([r.standard for r in results]),
        "enabled": _arm_summary([r.enabled for r in results]),
        "paired_plan_found": {
            key: paired[key]
            for key in ("both_verified", "standard_only", "enabled_only", "neither")
        },
        "enabled_minus_standard_verified_requests": paired["enabled_only"]
        - paired["standard_only"],
        "both_verified_and_all_rules_assessed_pairs": n,
        "incomparable_penalty_pairs": len(results) - n,
        "conditional_penalty_comparison": {
            "scope": "both_verified_and_all_rules_assessed_only",
            "pairs": n,
            "enabled_lower": sum(b < a for a, b in penalties),
            "equal": sum(b == a for a, b in penalties),
            "enabled_higher": sum(b > a for a, b in penalties),
            "mean_standard": statistics.mean(a for a, _ in penalties) if n else None,
            "mean_enabled": statistics.mean(b for _, b in penalties) if n else None,
            "mean_enabled_minus_standard": statistics.mean(b - a for a, b in penalties)
            if n
            else None,
        },
        "no_loss_k1_k2_claim": None,
        "model_calls": 0,
        "limitations": [
            "Authored test_bed headboard=back semantics; no real-product orientation inference.",
            "Synthetic dev inputs; not held-out, buyability, physical or human-rating evidence.",
            "No B agent or substitution callback; every unresolved request remains in the totals.",
            "Scored standard layouts are unchanged and freshly checked under the enabled context.",
            "Conditional penalty means exclude incomplete pairs; per-rule totals include them.",
            "Enabled reports identify fallback; standard soft reports are absent by design.",
            "Attempted grid trials do not establish which objective produced the final layout.",
            "One alternating-order trial per case; timings include local variability, not K6.",
            "No claim that enabling soft preferences preserves K1/K2 outside these observations.",
        ],
    }


def load_development_cases(limits: SolveLimits) -> list[BenchmarkCase]:
    """Only the repository's allocated dev files are reachable through this runner."""
    data = ROOT / "evaluation/data"
    split = SourceSplit.model_validate_json((data / "source-split.json").read_text())
    profile = SyntheticProfile.model_validate_json(
        (data / "synthetic-engine-profile.json").read_text()
    )
    rooms = validate_development(data / "dev", split)
    return build_cases(rooms, profile, limits, split)


def _code_hashes() -> dict[str, str]:
    paths = [
        ROOT / "evaluation" / name
        for name in ("feng_shui.py", "benchmark.py", "dataset.py", "prepare_data.py")
    ]
    paths.extend((ROOT / "solver/src").rglob("*.py"))
    paths.extend((ROOT / "schema/roomcraft_schema").rglob("*.py"))
    return {str(path.relative_to(ROOT)): sha256(path.read_bytes()) for path in sorted(paths)}


def _input_hashes() -> dict[str, str]:
    data = ROOT / "evaluation/data"
    split_path = data / "source-split.json"
    split = SourceSplit.model_validate_json(split_path.read_text())
    paths = [split_path, data / "synthetic-engine-profile.json"]
    paths.extend(data / "dev" / (source + ".json") for source in split.dev)
    return {str(path.relative_to(ROOT)): sha256(path.read_bytes()) for path in sorted(paths)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--time-limit", type=float, default=3.0)
    parser.add_argument("--max-candidates", type=int, default=40)
    parser.add_argument("--max-cases", type=int, help="Explicit partial dev smoke run")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    limits = SolveLimits(time_limit_s=args.time_limit, max_candidates=args.max_candidates)
    cases = load_development_cases(limits)
    full_count = len(cases)
    if args.max_cases is not None:
        if not 1 <= args.max_cases <= full_count:
            parser.error("max-cases must be between one and the full development case count")
        cases = cases[: args.max_cases]
    pairs = [make_pair(case) for case in cases]
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    directory = args.output or ROOT / "artifacts/evaluation" / ("feng-shui-dev-" + stamp)
    directory.mkdir(parents=True, exist_ok=False)
    hashes = _code_hashes()
    input_hashes = _input_hashes()
    manifest = {
        "scope": "synthetic_engine_feng_shui_on_off_development_only",
        "started_at": stamp,
        "full_case_count": full_count,
        "selected_pair_count": len(pairs),
        "limits": limits.model_dump(),
        "python": platform.python_version(),
        "ortools": version("ortools"),
        "git_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT)
        .decode()
        .strip(),
        "git_dirty": bool(subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT)),
        "source_hashes": hashes,
        "input_file_hashes": input_hashes,
        "fixture_semantics": (
            "Synthetic test_bed is explicitly authored as a bed with local headboard side back; "
            "confirmation binds the exact fixture catalogue snapshot."
        ),
        "run_order": "Alternate standard/enabled first by case index, one trial per arm.",
        "cases": {
            a.id: {
                "standard": a.input_hash(),
                "enabled": b.input_hash(),
                "hard_inputs": assert_input_parity(a, b),
            }
            for a, b in pairs
        },
    }
    write_immutable(directory / "manifest.json", json.dumps(manifest, indent=2) + "\n")
    results = []
    with (directory / "pairs.jsonl").open("x") as handle:
        for index, (standard, enabled) in enumerate(pairs):
            write_immutable(
                directory / "inputs" / (standard.id + ".json"),
                json.dumps(
                    {"standard": case_payload(standard), "enabled": case_payload(enabled)}, indent=2
                )
                + "\n",
            )
            result = evaluate_pair(
                standard,
                enabled,
                enabled_first=bool(index % 2),
                raw_directory=directory / "raw" / standard.id,
            )
            results.append(result)
            handle.write(result.model_dump_json() + "\n")
            handle.flush()
            print(
                f"{index + 1}/{len(pairs)} {standard.id}: "
                f"standard={result.standard.engine.outcome}, "
                f"enabled={result.enabled.engine.outcome}",
                flush=True,
            )
    summary = summarize(results)
    after = _code_hashes()
    input_after = _input_hashes()
    summary["code_unchanged_during_run"] = hashes == after
    summary["input_files_unchanged_during_run"] = input_hashes == input_after
    write_immutable(directory / "source-hashes-after.json", json.dumps(after, indent=2) + "\n")
    write_immutable(directory / "input-hashes-after.json", json.dumps(input_after, indent=2) + "\n")
    write_immutable(directory / "summary.json", json.dumps(summary, indent=2) + "\n")
    print(json.dumps({"output": str(directory), "summary": summary}, indent=2))
    return int(
        hashes != after
        or input_hashes != input_after
        or any(
            mode.engine.error_type
            or mode.assessment_error_type
            or (mode.engine.released and not mode.engine.recheck_passed)
            for result in results
            for mode in (result.standard, result.enabled)
        )
    )


if __name__ == "__main__":
    raise SystemExit(main())
