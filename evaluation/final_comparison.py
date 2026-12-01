"""Gated frozen comparisons using captured inputs; no held-out access during development.

The generate command is the isolated LLM-only baseline, never a product endpoint.
The pair command is offline and preserves raw failures separately from valid presentations.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from contextlib import ExitStack
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from pydantic import AwareDatetime, Field, field_validator

from roomcraft_api.config import get_settings
from roomcraft_schema import SolveLimits
from roomcraft_schema.catalogue import CatalogueFile
from roomcraft_schema.common import StrictModel
from roomcraft_schema.embeddings import EmbeddingSpace

from . import k4_pairing as k4
from .alternatives import _encoded, _write
from .baseline import BaselineResult, grade_call, summarize
from .baseline_contract import PROMPT_PATH, BaselineCase, render_prompt
from .baseline_provider import BaselineSettings, GeminiBaseline, GenerationCall, GenerationFailure
from .dataset import Digest, sha256
from .final import RoomEngineExpectations
from .freeze import FreezeManifest, RoomInput, _json_object, load_verified_frozen
from .style import StylePair


class FrozenBaselineCase(BaselineCase):
    """Same trusted-input validators; truthful final partition, never a dev file input."""

    partition: Literal["held_out"] = "held_out"


class FrozenStylePair(StylePair):
    partition: Literal["held_out"] = "held_out"


class FrozenBaselineResult(BaselineResult):
    case: FrozenBaselineCase


class ComparisonConfiguration(StrictModel):
    """Identical, sealed experiment settings for every room/budget slot."""

    purpose: Literal["authored_smoke", "provided_evidence"]
    provenance: str = Field(min_length=1, max_length=2000)
    catalogue: CatalogueFile
    as_of: AwareDatetime
    ranking_space: EmbeddingSpace
    presentation_limits: SolveLimits
    baseline_model: str = Field(min_length=1, max_length=200)
    baseline_settings: BaselineSettings
    prompt_template_sha256: Digest

    @field_validator("baseline_settings", mode="before")
    @classmethod
    def _explicit_settings(cls, value: object) -> BaselineSettings:
        # BaseSettings consults environment/.env for missing fields. A sealed study
        # must provide every setting, so current operator defaults cannot change it.
        return BaselineSettings.from_record(value)


class FrozenRequest(StrictModel):
    case: FrozenBaselineCase
    style_text: str = Field(min_length=1, max_length=2000)
    language: Literal["en"]
    style_provenance: str = Field(min_length=1, max_length=2000)


class FrozenRoomComparisons(StrictModel):
    """Sealed provenance's comparisons field; one trial per declared engine budget."""

    version: Literal["frozen-room-comparisons-1"] = "frozen-room-comparisons-1"
    configuration: ComparisonConfiguration
    requests: list[FrozenRequest] = Field(min_length=3, max_length=3)


class FrozenEvidenceJoin(k4.EvidenceJoin):
    entries: list[k4.JoinedPair] = Field(max_length=300)


class FrozenRegistry(k4.K4DevelopmentRegistry):
    """Derived registration bound to the seal; never accepted by capture_study()."""

    version: Literal["final-comparison-registry-1"] = "final-comparison-registry-1"
    partition: Literal["held_out"] = "held_out"
    freeze_sha256: Digest
    baseline_model: str
    baseline_settings: BaselineSettings
    prompt_template_sha256: Digest
    entries: list[k4.RegisteredPair] = Field(min_length=1, max_length=300)

    @field_validator("baseline_settings", mode="before")
    @classmethod
    def _explicit_settings(cls, value: object) -> BaselineSettings:
        return BaselineSettings.from_record(value)


def _retain(files: dict[str, bytes], path: str, raw: bytes) -> None:
    if sum(map(len, files.values())) - len(files.get(path, b"")) + len(raw) > k4.MAX_CAPTURE_BYTES:
        raise MemoryError("comparison evidence exceeds capture limit")
    files[path] = raw


def capture_final_study(
    root: Path, manifest: Path, *, expected_sha256: str, final_evaluation_request: str
) -> k4.CapturedStudy:
    """Cross the freeze gate once, then derive every input exclusively from captured bytes."""
    snapshot = load_verified_frozen(
        root,
        manifest,
        expected_sha256=expected_sha256,
        final_evaluation_request=final_evaluation_request,
    )
    seal = FreezeManifest.model_validate_json(snapshot.manifest_bytes)
    rooms = [c for c in seal.index.cases if c.partition == "held_out" and c.kind == "room"]
    if not rooms or len(rooms) > 100:
        raise ValueError("frozen comparisons require one to one hundred registered rooms")
    captured = dict(snapshot.held_out_bytes)
    files = {
        "frozen-manifest.json": snapshot.manifest_bytes,
        "inputs/source-split.json": _encoded(seal.index.source_split.model_dump(mode="json")),
        "inputs/final-request.json": _encoded(
            {
                "freeze_sha256": expected_sha256,
                "request_reference": final_evaluation_request,
                "non_room_cases_not_evaluated": [
                    c.id for c in seal.index.cases if c.partition == "held_out" and c.kind != "room"
                ],
            }
        ),
        **{f"frozen/{path}": raw for path, raw in captured.items()},
    }
    if sum(map(len, files.values())) > k4.MAX_CAPTURE_BYTES:
        raise MemoryError("frozen comparison input capture exceeds limit")
    parsed: dict[str, FrozenRoomComparisons] = {}
    room_errors: dict[str, str] = {}
    configuration = None
    for inventory in rooms:
        try:
            raw_expected = _json_object(captured[inventory.provenance_path])["comparisons"]
            common = ComparisonConfiguration.model_validate(raw_expected["configuration"])
            if configuration is None:
                configuration = common
            if common != configuration:
                raise k4.CaseRejected("COMMON_CONFIGURATION_DIFFERS")
            expected = FrozenRoomComparisons.model_validate(raw_expected)
            room = RoomInput.model_validate(_json_object(captured[inventory.input_path])).room
            engine = RoomEngineExpectations.model_validate(
                _json_object(captured[inventory.expected_path])
            )
            engine_requests = {r.budget_cents: r for r in engine.requests}
            if set(engine_requests) != set(inventory.budgets_cents):
                raise k4.CaseRejected("FROZEN_ENGINE_BUDGETS_DIFFER")
            if {r.case.context.budget_cents for r in expected.requests} != set(
                inventory.budgets_cents
            ):
                raise k4.CaseRejected("FROZEN_BUDGETS_DIFFER")
            for request in expected.requests:
                original = engine_requests[request.case.context.budget_cents]
                if (
                    request.case.initial_selection != original.selection
                    or request.case.context != original.context
                ):
                    raise k4.CaseRejected("COMPARISON_DIFFERS_FROM_FROZEN_ENGINE_REQUEST")
                if request.case.room != room or request.case.source_group != inventory.source_group:
                    raise k4.CaseRejected("FROZEN_ROOM_IDENTITY_DIFFERS")
                if (
                    request.case.initial_selection.placements
                    or request.case.initial_selection.verification
                ):
                    raise k4.CaseRejected("INITIAL_SELECTION_MUST_BE_UNPLACED")
            parsed[inventory.id] = expected
        except (ValueError, KeyError, TypeError) as exc:
            room_errors[inventory.id] = (
                str(exc) if isinstance(exc, k4.CaseRejected) else "INVALID_FROZEN_COMPARISON"
            )
    if configuration is None:
        raise ValueError("no valid sealed comparison configuration; no run or rate produced")
    template = PROMPT_PATH.read_bytes()
    if sha256(template) != configuration.prompt_template_sha256:
        raise ValueError("current baseline prompt differs from the frozen template identity")
    _retain(files, "inputs/prompt-template.txt", template)
    _retain(
        files, "inputs/catalogue.json", _encoded(configuration.catalogue.model_dump(mode="json"))
    )
    entries, cases, errors, metadata = [], {}, {}, {}
    case_ids: dict[str, str] = {}
    for room_index, inventory in enumerate(rooms):
        expected = parsed.get(inventory.id)
        requests = {r.case.context.budget_cents: r for r in expected.requests} if expected else {}
        for budget_index, budget in enumerate(inventory.budgets_cents):
            entry_id = f"room-{room_index:03d}-budget-{budget_index}"
            path = f"inputs/cases/{entry_id}.json"
            request = requests.get(budget)
            metadata[entry_id] = {
                "case_id": request.case.id if request else None,
                "source_group": inventory.source_group,
                "frozen_case_id": inventory.id,
                "budget_cents": budget,
            }
            entries.append(
                k4.RegisteredPair(
                    id=entry_id,
                    case_path=path,
                    case_id=request.case.id if request else None,
                    source_group=inventory.source_group,
                    trial=1,
                    style_text=request.style_text if request else "Unavailable frozen style brief.",
                    language="en",
                    style_provenance=request.style_provenance
                    if request
                    else "Invalid frozen input.",
                )
            )
            if request is None:
                errors[entry_id] = room_errors.get(inventory.id, "INVALID_FROZEN_COMPARISON")
                continue
            _retain(files, path, _encoded(request.case.model_dump(mode="json")))
            try:
                if request.case.id in case_ids:
                    previous = case_ids[request.case.id]
                    errors[previous] = "DUPLICATE_FROZEN_CASE_ID"
                    cases.pop(previous, None)
                    raise k4.CaseRejected("DUPLICATE_FROZEN_CASE_ID")
                case_ids[request.case.id] = entry_id
                k4._case_authority(request.case, configuration.catalogue, configuration.as_of)
                cases[entry_id] = request.case
            except (ValueError, KeyError, TypeError) as exc:
                errors[entry_id] = (
                    str(exc) if isinstance(exc, k4.CaseRejected) else "INVALID_CASE_AUTHORITY"
                )
    registry = FrozenRegistry(
        partition="held_out",
        purpose=configuration.purpose,
        provenance=configuration.provenance,
        catalogue_path="inputs/catalogue.json",
        as_of=configuration.as_of,
        ranking_space=configuration.ranking_space,
        presentation_limits=configuration.presentation_limits,
        entries=entries,
        freeze_sha256=expected_sha256,
        baseline_model=configuration.baseline_model,
        baseline_settings=configuration.baseline_settings,
        prompt_template_sha256=configuration.prompt_template_sha256,
    )
    _retain(files, "inputs/registry.json", _encoded(registry.model_dump(mode="json")))
    return k4.CapturedStudy(registry, configuration.catalogue, files, cases, errors, metadata)


LIMITATIONS = [
    "Frozen baseline/selection comparisons only; no production release or complete KPI claim.",
    "A request reference records an actual team's authorisation; the string grants none itself.",
    "Raw baseline failures remain unchanged and separate from solver-created K4 presentations.",
    "One registered trial per room-budget; missing/error slots remain in all-request counts.",
    "Human ratings, physical checks, B integration and real same-model provenance remain separate.",
    "Catalogue approval and model labels are supplied assertions, not authenticated people.",
    "USD estimates/reservations are not billing or production EUR K6 evidence.",
]


def generate_final(
    root: Path,
    manifest: Path,
    *,
    expected_sha256: str,
    final_evaluation_request: str,
    output: Path,
) -> dict:
    """After the explicit freeze gate, make bounded baseline calls; never solve or repair."""
    study = capture_final_study(
        root,
        manifest,
        expected_sha256=expected_sha256,
        final_evaluation_request=final_evaluation_request,
    )
    before = k4.code_identity()
    captured = dict(study.files)
    for entry in study.registry.entries:
        case = study.cases.get(entry.id)
        request = {
            "id": entry.id,
            "trial": entry.trial,
            **study.metadata[entry.id],
            "input_sha256": study.input_hash(entry.id) if case is not None else None,
            "error_code": study.errors.get(entry.id),
        }
        if case is not None:
            prompt = render_prompt(case).encode()
            _retain(captured, f"prompts/{entry.id}.txt", prompt)
            request["prompt_sha256"] = sha256(prompt)
        _retain(captured, f"requests/{entry.id}.json", _encoded(request))
    k4.create_output(output, captured)
    config = study.registry.baseline_settings
    identity = {
        "settings": config.model_dump(mode="json"),
        "model": study.registry.baseline_model.removeprefix("models/"),
        "model_revision": config.model_revision,
    }
    provider, results, rows = None, [], []
    with ExitStack() as stack:
        if study.cases:
            try:
                application = get_settings().model_copy(
                    update={"llm_model": study.registry.baseline_model}
                )
                provider = stack.enter_context(GeminiBaseline(application, config))
                if provider.model != identity["model"]:
                    raise GenerationFailure("PROVIDER_MODEL_DIFFERS")
            except Exception as exc:
                identity["setup_error"] = (
                    str(exc) if isinstance(exc, GenerationFailure) else type(exc).__name__
                )
                provider = None
        _write(
            output / "run.json",
            _encoded(
                {
                    "version": "baseline-final-run-1",
                    "partition": "held_out",
                    "purpose": study.registry.purpose,
                    "started_at": datetime.now(UTC).isoformat(),
                    "freeze_sha256": expected_sha256,
                    "final_evaluation_request": final_evaluation_request,
                    "code_before": before,
                    "provider": identity,
                    "registered_slots": [e.id for e in study.registry.entries],
                    "limitations": LIMITATIONS,
                }
            ),
        )
        for entry in study.registry.entries:
            row = {"id": entry.id, "trial": entry.trial, **study.metadata[entry.id]}
            case = study.cases.get(entry.id)
            if case is None:
                row.update(state="invalid_frozen_input", error_code=study.errors[entry.id])
            else:
                prompt = captured[f"prompts/{entry.id}.txt"].decode()
                if provider is None:
                    call = GenerationCall(
                        outcome="not_attempted",
                        prompt_sha256=sha256(prompt.encode()),
                        elapsed_s=0,
                        error_code=identity.get("setup_error", "PROVIDER_NOT_READY"),
                    )
                else:
                    try:
                        call = provider.generate(prompt)
                    except Exception as exc:
                        row.update(
                            state="provider_execution_error",
                            error_type=type(exc).__name__,
                            attempted_generation_and_cost="unknown",
                        )
                        rows.append(row)
                        _write(output / f"outcomes/{entry.id}.json", _encoded(row))
                        identity["setup_error"] = "EXECUTION_STOPPED"
                        provider = None
                        continue
                # Retain exactly what the provider returned BEFORE compiling/checking it.
                _write(output / f"raw/{entry.id}.json", _encoded(call.model_dump(mode="json")))
                result = FrozenBaselineResult(
                    case=case, trial=entry.trial, call=call, grade=grade_call(case, call)
                )
                _write(
                    output / f"results/{entry.id}.json", _encoded(result.model_dump(mode="json"))
                )
                results.append(result)
                row.update(
                    state=result.grade.outcome if result.grade else call.outcome,
                    generation_attempted=call.generation_attempted,
                )
            rows.append(row)
            _write(output / f"outcomes/{entry.id}.json", _encoded(row))
    summary = summarize(results)
    count = len(study.registry.entries)
    summary.update(
        scope="frozen_final_llm_only",
        partition="held_out",
        freeze_sha256=expected_sha256,
        purpose=study.registry.purpose,
        registered_trials=count,
        requests_including_not_attempted=count,
        invalid_registered_inputs=len(study.errors),
        source_rooms=len({m["source_group"] for m in study.metadata.values()}),
        registered_outcomes=dict(Counter(row["state"] for row in rows)),
        unknown_provider_call_outcomes=sum(
            row["state"] == "provider_execution_error" for row in rows
        ),
        valid_rate_all_requests=summary["valid_plans"] / count,
        failure_or_missing_rate_all_requests=(count - summary["valid_plans"]) / count,
        limitations=LIMITATIONS,
    )
    return k4.finish_output(output, "baseline-final-evidence-1", before, summary)


def _read_final_run(
    reference: k4.EvidenceFile, base: Path, study: k4.CapturedStudy
) -> dict[str, bytes]:
    """Read an independently hash-bound later run; original freeze inputs stay untouched."""
    path = base / reference.path
    raw = k4._bytes(path)
    if sha256(raw) != reference.sha256:
        raise ValueError("baseline manifest digest differs")
    manifest = _json_object(raw)
    if (
        set(manifest) != {"version", "code_after", "files"}
        or manifest["version"] != "baseline-final-evidence-1"
    ):
        raise ValueError("frozen baseline evidence required")
    if not isinstance(manifest["files"], dict) or not manifest["files"]:
        raise ValueError("baseline manifest needs file identities")
    files = {"manifest.json": raw}
    for relative, digest in manifest["files"].items():
        k4.EvaluationCase._relative_json(
            relative[:-4] + ".json" if relative.endswith(".txt") else relative
        )
        if relative == "manifest.json":
            raise ValueError("manifest cannot list itself")
        content = k4._bytes(path.parent / relative)
        if sha256(content) != digest:
            raise ValueError("baseline evidence changed")
        _retain(files, relative, content)
    if _json_object(files["summary.json"])["evidence_valid"] is not True:
        raise ValueError("baseline source was invalidated")
    run = _json_object(files["run.json"])
    if not isinstance(run.get("provider"), dict):
        raise ValueError("baseline provider metadata must be an object")
    expected_provider = {
        "model": study.registry.baseline_model.removeprefix("models/"),
        "model_revision": study.registry.baseline_settings.model_revision,
        "settings": study.registry.baseline_settings.model_dump(mode="json"),
    }
    if (
        run["partition"] != "held_out"
        or run["freeze_sha256"] != study.registry.freeze_sha256
        or any(run["provider"].get(key) != value for key, value in expected_provider.items())
        or files["frozen-manifest.json"] != study.files["frozen-manifest.json"]
    ):
        raise ValueError("baseline run does not match the frozen experiment")
    return files


def pair_final(
    root: Path,
    manifest: Path,
    *,
    expected_sha256: str,
    final_evaluation_request: str,
    evidence: Path,
    output: Path,
    model_dir: Path | None = None,
) -> dict:
    """Gate/capture frozen inputs before reading later outputs; pairing itself makes no calls."""
    study = capture_final_study(
        root,
        manifest,
        expected_sha256=expected_sha256,
        final_evaluation_request=final_evaluation_request,
    )
    join_raw = k4._bytes(evidence)
    join = FrozenEvidenceJoin.model_validate(_json_object(join_raw))
    if join.registry_sha256 != sha256(study.files["inputs/registry.json"]):
        raise ValueError("evidence join refers to a different frozen registration")
    entries = {e.id: e for e in join.entries}
    if not entries.keys() <= {e.id for e in study.registry.entries}:
        raise ValueError("evidence contains an unregistered slot")
    captured = dict(study.files)
    _retain(captured, "inputs/evidence-join.json", join_raw)
    baselines, roomcraft, errors, runs = {}, {}, {}, {}
    for entry in study.registry.entries:
        source = entries.get(entry.id)
        if entry.id not in study.cases or source is None:
            continue
        for arm, reference in (
            ("llm_only", source.baseline_manifest),
            ("roomcraft", source.roomcraft),
        ):
            if reference is None:
                continue
            try:
                if arm == "llm_only":
                    key = (reference.path, reference.sha256)
                    if key not in runs:
                        files = _read_final_run(reference, evidence.parent, study)
                        if (
                            sum(map(len, captured.values())) + sum(map(len, files.values()))
                            > k4.MAX_CAPTURE_BYTES
                        ):
                            raise ValueError("joined evidence exceeds capture limit")
                        prefix = f"sources/baseline-{len(runs):03d}"
                        captured.update({f"{prefix}/{name}": raw for name, raw in files.items()})
                        runs[key] = files
                    baselines[entry.id] = runs[key]
                else:
                    raw = k4._bytes(evidence.parent / reference.path)
                    if sha256(raw) != reference.sha256:
                        raise ValueError("RoomCraft evidence changed")
                    supplied = k4.RoomcraftEvidence.model_validate(_json_object(raw))
                    if study.registry.purpose == "provided_evidence" and (
                        supplied.model != study.registry.baseline_model.removeprefix("models/")
                        or supplied.model_revision
                        != study.registry.baseline_settings.model_revision
                    ):
                        raise ValueError(
                            "RoomCraft declared model differs from the sealed comparison"
                        )
                    _retain(captured, f"sources/roomcraft/{entry.id}.json", raw)
                    roomcraft[entry.id] = raw
            except (ValueError, OSError, KeyError, TypeError, MemoryError) as exc:
                errors[(entry.id, arm)] = type(exc).__name__
    return k4.run_captured_pairing(
        study,
        baselines,
        roomcraft,
        errors,
        captured,
        output,
        model_dir,
        baseline_result_type=FrozenBaselineResult,
        style_pair_type=FrozenStylePair,
        baseline_run_version="baseline-final-run-1",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("generate", "pair"))
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--final-evaluation-request", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--evidence", type=Path)
    parser.add_argument("--model-dir", type=Path)
    args = parser.parse_args()
    common = dict(
        expected_sha256=args.expected_sha256,
        final_evaluation_request=args.final_evaluation_request,
        output=args.output,
    )
    try:
        if args.command == "generate":
            if args.evidence is not None or args.model_dir is not None:
                raise ValueError("generation does not accept pairing inputs")
            result = generate_final(args.root, args.manifest, **common)
        else:
            if args.evidence is None:
                raise ValueError("pairing requires a saved-evidence join")
            result = pair_final(
                args.root, args.manifest, evidence=args.evidence, model_dir=args.model_dir, **common
            )
        print(json.dumps(result, indent=2, allow_nan=False))
        summary = result["summary"]
        if not summary["evidence_valid"]:
            return 1
        if args.command == "generate":
            measured = {"valid", "invalid", "no_plan", "malformed", "invalid_selection"}
            return int(
                summary["invalid_registered_inputs"] > 0
                or summary["unknown_provider_call_outcomes"] > 0
                or any(state not in measured for state in summary["registered_outcomes"])
            )
        return int(
            summary["presentation_ready_pairs"] != summary["registered_trials"]
            or (args.model_dir is not None and not summary["style"]["comparison_complete"])
        )
    except (ValueError, OSError, KeyError, TypeError, PermissionError, MemoryError) as exc:
        print(
            f"Final comparison failed ({type(exc).__name__}); no completed result claimed.",
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())
