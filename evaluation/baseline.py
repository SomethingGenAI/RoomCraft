"""Development LLM-only baseline and offline replay. No frozen-test input or product response."""

from __future__ import annotations

import argparse
import json
import platform
import subprocess
from collections import Counter
from contextlib import ExitStack
from datetime import UTC, datetime
from decimal import Decimal
from importlib.metadata import version
from pathlib import Path
from typing import Literal

from pydantic import Field

from roomcraft_api.config import get_settings
from roomcraft_schema import SolveLimits
from roomcraft_schema.common import StrictModel

from .baseline_contract import PROMPT_PATH, BaselineCase, BaselineGrade, grade_raw, render_prompt
from .baseline_provider import BaselineSettings, GeminiBaseline, GenerationCall, GenerationFailure
from .baseline_provider_bedrock import BedrockBaseline, BedrockBaselineSettings
from .benchmark import ROOT, CaseResult, SyntheticProfile, build_cases, evaluate_case
from .dataset import SourceSplit, sha256
from .prepare_data import validate_development, write_immutable

Provider = Literal["gemini", "bedrock"]
GRADED_OUTCOMES = {"valid", "invalid", "no_plan", "malformed", "invalid_selection"}


def _operational_failure(summary: dict) -> bool:
    outcomes = (
        summary["registered_outcomes"] if "registered_outcomes" in summary else summary["outcomes"]
    )
    return bool(
        not summary.get("evidence_valid", True)
        or summary.get("invalid_registered_inputs", 0)
        or summary.get("unknown_provider_call_outcomes", 0)
        or summary["provider_or_limit_codes"]
        or any(count and state not in GRADED_OUTCOMES for state, count in outcomes.items())
    )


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
            "Settings/revision/output recorded; model responses need not be repeatable.",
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
        path.relative_to(ROOT).as_posix(): sha256(path.read_bytes())
        for folder in ("api/src", "evaluation", "solver/src", "schema/roomcraft_schema")
        for path in sorted((ROOT / folder).rglob("*.py"))
    }


def _provider_settings(provider: Provider) -> BaselineSettings | BedrockBaselineSettings:
    return BedrockBaselineSettings() if provider == "bedrock" else BaselineSettings()


def _open_provider(
    config: BaselineSettings | BedrockBaselineSettings,
) -> GeminiBaseline | BedrockBaseline:
    if isinstance(config, BedrockBaselineSettings):
        return BedrockBaseline(get_settings(), config)
    return GeminiBaseline(get_settings(), config)


def _provider_identity(
    provider: GeminiBaseline | BedrockBaseline, config: BaselineSettings | BedrockBaselineSettings
) -> dict:
    """Manifest facts. Gemini's keys stay exactly as in earlier runs."""
    if isinstance(provider, BedrockBaseline):
        return {**provider.identity, "boto3": version("boto3")}
    return {
        "model": provider.model,
        "model_revision": config.model_revision,
        "settings": config.model_dump(mode="json"),
    }


def run_development(
    output: Path | None, max_cases: int, trials: int, provider_name: Provider = "gemini"
) -> Path:
    """Run bounded paid dev attempts; save raw calls before grading or engine comparison."""
    split = SourceSplit.model_validate_json(
        (ROOT / "evaluation/data/source-split.json").read_text(encoding="utf-8")
    )
    rooms = validate_development(ROOT / "evaluation/data/dev", split)
    profile = SyntheticProfile.model_validate_json(
        (ROOT / "evaluation/data/synthetic-engine-profile.json").read_text(encoding="utf-8")
    )
    engine_cases = build_cases(
        rooms, profile, SolveLimits(time_limit_s=3, max_candidates=40), split
    )
    chosen = engine_cases[:max_cases]
    prepared = []
    for engine_case in chosen:
        case = BaselineCase(
            id=engine_case.id,
            source_group=engine_case.source_group,
            room=engine_case.room,
            initial_selection=engine_case.selection,
            context=engine_case.context,
            allowed_products={item.id: [item.product_id] for item in engine_case.selection.items},
            wish_text="Use the required items and layout preferences.",
        )
        prepared.append((engine_case, case, render_prompt(case)))
    config = _provider_settings(provider_name)
    directory = _directory(output, "baseline-dev-")
    with _open_provider(config) as provider:
        manifest = {
            "scope": "dev_fixture_llm_only_not_full_agent_comparison",
            "full_cases": len(engine_cases),
            "selected_cases": len(chosen),
            "trials_per_case": trials,
            **_provider_identity(provider, config),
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
        with (directory / "results.jsonl").open("x", encoding="utf-8", newline="\n") as handle:
            for engine_case, case, prompt in prepared:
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
    with (directory / "results.jsonl").open("x", encoding="utf-8", newline="\n") as handle:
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


def run_registered(registry_path: Path, output: Path, provider_name: Provider = "gemini") -> dict:
    """Generate once per registered dev slot, retaining the same inputs used by pairing."""
    # Lazy import keeps the offline pairing path free of provider construction.
    from .alternatives import _encoded, _write
    from .k4_pairing import (
        LIMITATIONS,
        capture_study,
        code_identity,
        create_output,
        finish_output,
    )

    study = capture_study(registry_path)
    before = code_identity()
    captured = dict(study.files)
    for entry in study.registry.entries:
        case = study.cases.get(entry.id)
        request = {
            "id": entry.id,
            "trial": entry.trial,
            **study.metadata.get(entry.id, {}),
            "input_sha256": study.input_hash(entry.id)
            if f"inputs/cases/{entry.id}.json" in study.files
            else None,
            "error_code": study.errors.get(entry.id),
        }
        if case is not None:
            prompt = render_prompt(case).encode()
            captured[f"prompts/{entry.id}.txt"] = prompt
            request["prompt_sha256"] = sha256(prompt)
        captured[f"requests/{entry.id}.json"] = _encoded(request)
    create_output(output, captured)
    config = _provider_settings(provider_name)
    provider_identity = {"settings": config.model_dump(mode="json")}
    if provider_name == "bedrock":
        provider_identity["provider"] = provider_name
    provider = None
    results = []
    rows = []
    with ExitStack() as stack:
        if study.cases:
            try:
                provider = stack.enter_context(_open_provider(config))
                provider_identity.update(_provider_identity(provider, config))
            except GenerationFailure as exc:
                provider_identity["setup_error"] = str(exc)
        _write(
            output / "run.json",
            _encoded(
                {
                    "version": "baseline-registered-run-1",
                    "purpose": study.registry.purpose,
                    "started_at": datetime.now(UTC).isoformat(),
                    "code_before": before,
                    "provider": provider_identity,
                    "registered_slots": [entry.id for entry in study.registry.entries],
                    "limitations": LIMITATIONS,
                }
            ),
        )
        for entry in study.registry.entries:
            row = {"id": entry.id, "trial": entry.trial, **study.metadata.get(entry.id, {})}
            case = study.cases.get(entry.id)
            if case is None:
                row.update(state="invalid_registered_input", error_code=study.errors[entry.id])
            else:
                prompt = captured[f"prompts/{entry.id}.txt"].decode()
                if provider is None:
                    call = GenerationCall(
                        outcome="not_attempted",
                        prompt_sha256=sha256(prompt.encode()),
                        elapsed_s=0,
                        error_code=provider_identity.get("setup_error", "PROVIDER_NOT_READY"),
                    )
                else:
                    try:
                        call = provider.generate(prompt)
                    except Exception as exc:
                        # No raw call record exists; do not fabricate usage or retry.
                        row.update(
                            state="provider_execution_error",
                            error_type=type(exc).__name__,
                            attempted_generation_and_cost="unknown",
                        )
                        rows.append(row)
                        _write(output / f"outcomes/{entry.id}.json", _encoded(row))
                        provider_identity["setup_error"] = "EXECUTION_STOPPED"
                        provider = None
                        continue
                # Save the original call BEFORE parsing or checking its raw reply.
                _write(output / f"raw/{entry.id}.json", _encoded(call.model_dump(mode="json")))
                result = BaselineResult(
                    case=case, trial=entry.trial, call=call, grade=grade_call(case, call)
                )
                _write(
                    output / f"results/{entry.id}.json",
                    _encoded(result.model_dump(mode="json")),
                )
                row.update(
                    state=result.grade.outcome if result.grade else call.outcome,
                    generation_attempted=call.generation_attempted,
                )
                results.append(result)
            rows.append(row)
            _write(output / f"outcomes/{entry.id}.json", _encoded(row))
    summary = summarize(results)
    summary.update(
        scope="registered_development_llm_only",
        purpose=study.registry.purpose,
        registered_trials=len(study.registry.entries),
        requests_including_not_attempted=len(study.registry.entries),
        invalid_registered_inputs=len(study.errors),
        unknown_provider_call_outcomes=sum(
            row["state"] == "provider_execution_error" for row in rows
        ),
        registered_outcomes=dict(Counter(row["state"] for row in rows)),
        source_rooms=len(
            {m["source_group"] for m in study.metadata.values() if m.get("source_group")}
        ),
        valid_rate_all_requests=summary["valid_plans"] / len(study.registry.entries),
        failure_or_missing_rate_all_requests=(len(study.registry.entries) - summary["valid_plans"])
        / len(study.registry.entries),
        limitations=LIMITATIONS
        + [
            "One bounded generation per slot; no solver/recovery or response repair.",
            "USD costs are estimates; no same-model B or human comparison claimed.",
        ],
    )
    return finish_output(output, "baseline-registered-evidence-1", before, summary)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run-dev")
    run.add_argument("--max-cases", type=int, default=3)
    run.add_argument("--trials", type=int, default=1)
    run.add_argument("--output", type=Path)
    run.add_argument("--provider", choices=["gemini", "bedrock"], default="gemini")
    registered = commands.add_parser("run-registered-dev")
    registered.add_argument("--registry", type=Path, required=True)
    registered.add_argument("--output", type=Path, required=True)
    registered.add_argument("--provider", choices=["gemini", "bedrock"], default="gemini")
    offline = commands.add_parser("replay")
    offline.add_argument("results", type=Path)
    offline.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "run-registered-dev":
            value = run_registered(args.registry, args.output, args.provider)
            print(json.dumps(value, indent=2, allow_nan=False))
            summary = value["summary"]
            return int(_operational_failure(summary))
        if args.command == "run-dev":
            if not 1 <= args.max_cases <= 60 or not 1 <= args.trials <= 10:
                parser.error("choose 1–60 development cases and 1–10 trials")
            directory = run_development(args.output, args.max_cases, args.trials, args.provider)
            summary = json.loads((directory / "summary.json").read_text(encoding="utf-8"))
            print(directory)
            return int(_operational_failure(summary))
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
