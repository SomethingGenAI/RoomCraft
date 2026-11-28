"""Development LLM-only baseline and offline replay. No frozen-test input or product response."""

from __future__ import annotations

import argparse
import json
import platform
import subprocess
from collections import Counter
from datetime import UTC, datetime
from decimal import Decimal
from importlib.metadata import version
from pathlib import Path

from pydantic import Field

from roomcraft_api.config import get_settings
from roomcraft_schema import SolveLimits
from roomcraft_schema.common import StrictModel

from .baseline_contract import PROMPT_PATH, BaselineCase, BaselineGrade, grade_raw, render_prompt
from .baseline_provider import BaselineSettings, GeminiBaseline, GenerationCall, GenerationFailure
from .benchmark import ROOT, CaseResult, SyntheticProfile, build_cases, evaluate_case
from .dataset import SourceSplit, sha256
from .prepare_data import validate_development, write_immutable


class BaselineResult(StrictModel):
    case: BaselineCase
    trial: int = Field(ge=1)
    call: GenerationCall
    grade: BaselineGrade | None = None
    engine_reference: CaseResult | None = None


def grade_call(case: BaselineCase, call: GenerationCall) -> BaselineGrade | None:
    """Only complete textual responses can form a candidate; failures stay in the denominator."""
    return grade_raw(case, call.raw_text) if call.outcome == "ok" and call.raw_text else None


def summarize(results: list[BaselineResult]) -> dict:
    outcomes = Counter(r.grade.outcome if r.grade else r.call.outcome for r in results)
    count = len(results)
    checked = sum(bool(r.grade and r.grade.report) for r in results)
    return {
        "scope": "dev_fixture_llm_only_not_full_agent_comparison",
        "requests_including_not_attempted": count,
        "source_rooms": len({r.case.source_group for r in results}),
        "generation_attempts": sum(r.call.generation_attempted for r in results),
        "valid_plans": outcomes["valid"],
        "independent_checks_completed": checked,
        "independent_pass_rate_checked_candidates": outcomes["valid"] / checked
        if checked
        else None,
        "valid_rate_all_requests": outcomes["valid"] / count if count else None,
        "failure_or_missing_rate_all_requests": (count - outcomes["valid"]) / count
        if count
        else None,
        "outcomes": dict(outcomes),
        "provider_or_limit_codes": dict(
            Counter(r.call.error_code for r in results if r.call.error_code)
        ),
        "violations": dict(
            Counter(
                v.code
                for r in results
                if r.grade and r.grade.report
                for v in r.grade.report.violations
            )
        ),
        "input_issues": dict(
            Counter(
                i.code
                for r in results
                if r.grade and r.grade.report
                for i in r.grade.report.input_issues
            )
        ),
        "accounted_usd": str(sum((r.call.accounted_usd for r in results), Decimal(0))),
        "cost_bases": dict(Counter(r.call.cost_basis for r in results)),
        "response_model_versions": dict(
            Counter(r.call.response_model_version for r in results if r.call.response_model_version)
        ),
        "engine_reference_verified": sum(
            bool(r.engine_reference and r.engine_reference.recheck_passed) for r in results
        ),
        "limitations": [
            "Authored fixture wishes/facts; candidate pools contain the initial products only.",
            "Real B agent integration, same-model paired runs and style selection remain pending.",
            "One uncorrected generation per trial; failed and missing outputs count.",
            "Settings/revision/output recorded; temperature zero is not necessarily repeatable.",
            "Engine references contain no model calls; these are not full-system K6 measurements.",
            "Costs are configured USD estimates/reservations, not billing or EUR K6 evidence.",
            "No held-out, K4 human preference, CLIP, physical or UAT result.",
        ],
    }


def _directory(path: Path | None, prefix: str) -> Path:
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    directory = path or ROOT / "artifacts/evaluation" / (prefix + stamp)
    directory.mkdir(parents=True, exist_ok=False)
    return directory


def _code_hashes() -> dict[str, str]:
    return {
        str(path.relative_to(ROOT)): sha256(path.read_bytes())
        for folder in ("evaluation", "solver/src", "schema/roomcraft_schema")
        for path in sorted((ROOT / folder).rglob("*.py"))
    }


def run_development(output: Path | None, max_cases: int, trials: int) -> Path:
    """Run bounded paid dev attempts; save raw calls before grading or engine comparison."""
    split = SourceSplit.model_validate_json(
        (ROOT / "evaluation/data/source-split.json").read_text()
    )
    rooms = validate_development(ROOT / "evaluation/data/dev", split)
    profile = SyntheticProfile.model_validate_json(
        (ROOT / "evaluation/data/synthetic-engine-profile.json").read_text()
    )
    engine_cases = build_cases(
        rooms, profile, SolveLimits(time_limit_s=3, max_candidates=40), split
    )
    chosen = engine_cases[:max_cases]
    config = BaselineSettings()
    directory = _directory(output, "baseline-dev-")
    application = get_settings()
    with GeminiBaseline(application, config) as provider:
        manifest = {
            "scope": "dev_fixture_llm_only_not_full_agent_comparison",
            "full_cases": len(engine_cases),
            "selected_cases": len(chosen),
            "trials_per_case": trials,
            "model": provider.model,
            "model_revision": config.model_revision,
            "settings": config.model_dump(mode="json"),
            "python": platform.python_version(),
            "google_genai": version("google-genai"),
            "prompt_version": PROMPT_PATH.name,
            "prompt_sha256": sha256(PROMPT_PATH.read_bytes()),
            "git_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT)
            .decode()
            .strip(),
            "git_dirty": bool(subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT)),
            "code_hashes": _code_hashes(),
            "engine_inputs": {case.id: case.input_hash() for case in chosen},
            "source_allocation": split.model_dump(),
        }
        write_immutable(directory / "manifest.json", json.dumps(manifest, indent=2) + "\n")
        results = []
        with (directory / "results.jsonl").open("x") as handle:
            for engine_case in chosen:
                case = BaselineCase(
                    id=engine_case.id,
                    source_group=engine_case.source_group,
                    room=engine_case.room,
                    initial_selection=engine_case.selection,
                    context=engine_case.context,
                    allowed_products={
                        item.id: [item.product_id] for item in engine_case.selection.items
                    },
                    wish_text="Use the required items and layout preferences.",
                )
                prompt = render_prompt(case)
                write_immutable(
                    directory / "inputs" / (case.id + ".json"),
                    case.model_dump_json(indent=2) + "\n",
                )
                write_immutable(directory / "prompts" / (case.id + ".txt"), prompt)
                for trial in range(1, trials + 1):
                    call = provider.generate(prompt)
                    write_immutable(
                        directory / "raw" / f"{case.id}-{trial}.json",
                        call.model_dump_json(indent=2) + "\n",
                    )
                    result = BaselineResult(
                        case=case,
                        trial=trial,
                        call=call,
                        grade=grade_call(case, call),
                        engine_reference=evaluate_case(engine_case),
                    )
                    handle.write(result.model_dump_json() + "\n")
                    handle.flush()
                    results.append(result)
                    outcome = result.grade.outcome if result.grade else call.outcome
                    print(
                        f"{case.id} trial {trial}: {outcome}",
                        flush=True,
                    )
        write_immutable(directory / "summary.json", json.dumps(summarize(results), indent=2) + "\n")
    return directory


def replay(source: Path, output: Path | None) -> Path:
    """Regrade preserved visible outputs into a new artifact; no model or solver call occurs."""
    records = []
    if source.is_symlink() or not source.is_file() or source.stat().st_size > 50000000:
        raise ValueError("replay requires a bounded regular results file")
    raw = source.read_bytes()
    for line in raw.splitlines():
        record = BaselineResult.model_validate_json(line)
        if record.call.prompt_sha256 != sha256(render_prompt(record.case).encode()):
            raise ValueError(
                "replay prompt/case differs from this version; use the matching checkout"
            )
        records.append(record)
    directory = _directory(output, "baseline-replay-")
    write_immutable(
        directory / "manifest.json",
        json.dumps(
            {
                "scope": "offline_regrade_no_model_calls",
                "source_results_sha256": sha256(raw),
                "source_results": str(source),
                "requests": len(records),
                "code_hashes": _code_hashes(),
                "grader_sha256": sha256(
                    (Path(__file__).parent / "baseline_contract.py").read_bytes()
                ),
            },
            indent=2,
        )
        + "\n",
    )
    with (directory / "results.jsonl").open("x") as handle:
        for record in records:
            record.grade = grade_call(record.case, record.call)
            handle.write(record.model_dump_json() + "\n")
    summary = summarize(records)
    summary.update(
        scope="offline_regrade_no_model_calls",
        original_calls_and_costs_retained=True,
        new_generation_attempts=0,
        new_api_cost_usd="0",
    )
    write_immutable(directory / "summary.json", json.dumps(summary, indent=2) + "\n")
    return directory


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run-dev")
    run.add_argument("--max-cases", type=int, default=3)
    run.add_argument("--trials", type=int, default=1)
    run.add_argument("--output", type=Path)
    offline = commands.add_parser("replay")
    offline.add_argument("results", type=Path)
    offline.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "run-dev":
            if not 1 <= args.max_cases <= 60 or not 1 <= args.trials <= 10:
                parser.error("choose 1–60 development cases and 1–10 trials")
            directory = run_development(args.output, args.max_cases, args.trials)
        else:
            directory = replay(args.results, args.output)
        print(directory)
        return 0
    except GenerationFailure as exc:
        print("Baseline provider unavailable:", str(exc))
        return 1
    except (ValueError, OSError) as exc:
        print("Baseline operation failed:", type(exc).__name__)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
