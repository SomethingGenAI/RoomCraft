"""Registered development selection comparisons; never repairs raw baseline evidence."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Literal

from pydantic import AwareDatetime, Field, StrictInt, model_validator

from roomcraft_api.catalogue import validate_catalogue
from roomcraft_schema import CatalogueItem, CheckReport, Plan, SolveLimits, VerificationContext
from roomcraft_schema.catalogue import CatalogueFile
from roomcraft_schema.common import Id, StrictModel
from roomcraft_schema.embeddings import EmbeddingSpace
from roomcraft_solver.checker import report_is_current, verify_plan
from roomcraft_solver.placement import solve_layout

from .alternatives import MAX_CAPTURE_BYTES, ROOT, _bytes, _encoded, _identity, _write
from .baseline import BaselineResult, grade_call
from .baseline_contract import PROMPT_PATH, BaselineCase, render_prompt, selection_context
from .dataset import Digest, SourceSplit, sha256
from .freeze import EvaluationCase, _json_object
from .style import PairScore, StylePair, image_path, score_pair
from .style import summarize as summarize_style
from .style_clip import LocalClip, VectorCache

Purpose = Literal["authored_smoke", "provided_evidence"]
LIMITATIONS = [
    "Development selection comparison only; no held-out or KPI completion claim.",
    "Raw baseline failures remain separate from solver-created presentation layouts.",
    "Both presentations use the same solver/settings; this does not rate original agent layouts.",
    "Provenance/model labels and approvals are supplied evidence, not authenticated people.",
    "Only equal access-side product pools per slot are supported; no front-only fallback.",
    "Owned furniture remains in geometry but has no invented product-image style score.",
    "Missing arms/CLIP observations remain in all registered denominators.",
    "Historical catalogue/check results do not refresh retailer facts or permit a live release.",
]


class RegisteredPair(StrictModel):
    id: Id
    case_path: str
    case_id: Id | None = None
    source_group: str | None = Field(default=None, min_length=1, max_length=200)
    trial: Annotated[StrictInt, Field(ge=1, le=10)]
    style_text: str = Field(min_length=1, max_length=2000)
    language: Literal["en"]
    style_provenance: str = Field(min_length=1, max_length=2000)

    @model_validator(mode="after")
    def _entry(self) -> RegisteredPair:
        EvaluationCase._relative_json(self.case_path)
        if not self.style_text.strip():
            raise ValueError("style brief must not be blank")
        return self


class K4DevelopmentRegistry(StrictModel):
    version: Literal["k4-development-1"] = "k4-development-1"
    partition: Literal["dev"]
    purpose: Purpose
    provenance: str = Field(min_length=1, max_length=2000)
    catalogue_path: str
    as_of: AwareDatetime
    ranking_space: EmbeddingSpace
    presentation_limits: SolveLimits
    entries: list[RegisteredPair] = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def _registry(self) -> K4DevelopmentRegistry:
        EvaluationCase._relative_json(self.catalogue_path)
        if len({e.id for e in self.entries}) != len(self.entries):
            raise ValueError("registered slot IDs must be unique")
        if len({(e.case_path, e.trial) for e in self.entries}) != len(self.entries):
            raise ValueError("case/trial slots must be unique")
        if any(e.case_path == self.catalogue_path for e in self.entries):
            raise ValueError("case and catalogue paths must differ")
        return self


class EvidenceFile(StrictModel):
    path: str
    sha256: Digest

    @model_validator(mode="after")
    def _path(self) -> EvidenceFile:
        EvaluationCase._relative_json(self.path)
        return self


class JoinedPair(StrictModel):
    id: Id
    baseline_manifest: EvidenceFile | None = None
    roomcraft: EvidenceFile | None = None


class EvidenceJoin(StrictModel):
    version: Literal["k4-evidence-join-1"] = "k4-evidence-join-1"
    registry_sha256: Digest
    entries: list[JoinedPair] = Field(max_length=100)

    @model_validator(mode="after")
    def _unique(self) -> EvidenceJoin:
        if len({e.id for e in self.entries}) != len(self.entries):
            raise ValueError("duplicate evidence join")
        return self


class RoomcraftEvidence(StrictModel):
    """Saved shared selection/context, not a B implementation or proof that a model ran."""

    version: Literal["k4-roomcraft-evidence-1"] = "k4-roomcraft-evidence-1"
    input_sha256: Digest
    purpose: Purpose
    provenance: str = Field(min_length=1, max_length=2000)
    plan: Plan
    context: VerificationContext
    report: CheckReport | None = None
    model: str | None = Field(default=None, max_length=200)
    model_revision: str | None = Field(default=None, max_length=200)
    source_artifact_hashes: dict[str, Digest] = Field(default_factory=dict)


class CaseRejected(ValueError):
    """Fixed diagnostic code; never include raw input in a report error."""


@dataclass
class CapturedStudy:
    registry: K4DevelopmentRegistry
    catalogue: CatalogueFile
    files: dict[str, bytes]
    cases: dict[str, BaselineCase]
    errors: dict[str, str]
    metadata: dict[str, dict]

    def input_hash(self, entry_id: str) -> str:
        return sha256(
            _encoded(
                {
                    "registry": sha256(self.files["inputs/registry.json"]),
                    "catalogue": sha256(self.files["inputs/catalogue.json"]),
                    "case": sha256(self.files[f"inputs/cases/{entry_id}.json"]),
                    "registered_slot": entry_id,
                }
            )
        )


def code_identity() -> dict:
    identity = _identity()
    paths = [
        "evaluation/k4_pairing.py",
        "evaluation/baseline.py",
        "evaluation/baseline_contract.py",
        "evaluation/baseline_provider.py",
        "evaluation/baseline_provider_bedrock.py",
        "api/src/roomcraft_api/llm_tiers.json",
        "evaluation/final.py",
        "evaluation/style.py",
        "evaluation/style_clip.py",
        "evaluation/data/clip-model.json",
        "evaluation/data/source-split.json",
    ]
    if (ROOT / "evaluation/final_comparison.py").is_file():
        paths.append("evaluation/final_comparison.py")
    identity["source_hashes"].update({p: sha256((ROOT / p).read_bytes()) for p in paths})
    identity["prompt_sha256"] = sha256(PROMPT_PATH.read_bytes())
    return identity


def _case_authority(case: BaselineCase, catalogue: CatalogueFile, as_of: datetime) -> None:
    if case.context.delivery is None or not case.allowed_products:
        raise CaseRejected("EXPLICIT_CATALOGUE_DELIVERY_AND_PRODUCT_POOLS_REQUIRED")
    validation = validate_catalogue(
        catalogue,
        postal_code=case.context.delivery.postal_code,
        as_of=as_of,
        bed_access_profile=case.catalogue_validation.bed_access_profile
        if case.catalogue_validation is not None
        else "catalogue_default",
    )
    eligible = {a.product_id: a.snapshot for a in validation.assessments if a.eligible}
    if case.catalogue_validation is not None and case.catalogue_validation != validation:
        raise CaseRejected("CATALOGUE_QUOTE_AUTHORITY_MISMATCH")
    if validation.quote_options is not None and case.catalogue_validation is None:
        raise CaseRejected("EXPLICIT_COMPILED_QUOTE_AUTHORITY_REQUIRED")
    expected_delivery = (
        selection_context(case, case.initial_selection).delivery
        if case.catalogue_validation is not None
        else validation.delivery
    )
    if (
        case.context.catalogue_snapshot != validation.snapshot_id
        or case.context.products != eligible
        or case.context.delivery != expected_delivery
    ):
        raise CaseRejected("CATALOGUE_AUTHORITY_MISMATCH")
    products = {p.id: p for p in catalogue.products}
    access = {a.product_id: a.access_sides for a in validation.assessments}
    for slot, pool in case.allowed_products.items():
        if not set(pool) <= eligible.keys():
            raise CaseRejected("INELIGIBLE_POOL_PRODUCT")
        if any(products[pid].image_sha256 is None for pid in pool):
            raise CaseRejected("MISSING_POOL_IMAGE_IDENTITY")
        if any(set(access[pid]) != set(case.context.access_sides[slot]) for pid in pool):
            raise CaseRejected("UNSUPPORTED_DIFFERING_PRODUCT_ACCESS_SIDES")


def capture_study(registry_path: Path) -> CapturedStudy:
    """Capture the full registered denominator before generation/presentation calls."""
    registry_raw = _bytes(registry_path)
    registry = K4DevelopmentRegistry.model_validate(_json_object(registry_raw))
    catalogue_raw = _bytes(registry_path.parent / registry.catalogue_path)
    catalogue = CatalogueFile.model_validate(_json_object(catalogue_raw))
    split_raw = _bytes(ROOT / "evaluation/data/source-split.json")
    split = SourceSplit.model_validate(_json_object(split_raw))
    files = {
        "inputs/registry.json": registry_raw,
        "inputs/catalogue.json": catalogue_raw,
        "inputs/source-split.json": split_raw,
        "inputs/prompt-template.txt": PROMPT_PATH.read_bytes(),
    }
    cases, errors, metadata = {}, {}, {}
    identities = {}
    case_versions = {}
    for entry in registry.entries:
        metadata[entry.id] = {
            "case_id": entry.case_id,
            "source_group": entry.source_group,
        }
        try:
            if entry.case_id is None or not entry.source_group or not entry.source_group.strip():
                raise CaseRejected("MISSING_REGISTERED_CASE_IDENTITY")
            if entry.source_group in split.held_out:
                raise CaseRejected("HELD_OUT_SOURCE_GROUP")
            raw = _bytes(registry_path.parent / entry.case_path)
            if sum(map(len, files.values())) + len(raw) > MAX_CAPTURE_BYTES:
                raise MemoryError("registered input capture exceeds limit")
            files[f"inputs/cases/{entry.id}.json"] = raw
            case = BaselineCase.model_validate(_json_object(raw))
            if (case.id, case.source_group) != (entry.case_id, entry.source_group):
                raise CaseRejected("REGISTERED_CASE_IDENTITY_MISMATCH")
            key = (case.id, entry.trial)
            if key in identities:
                previous = identities[key]
                errors[previous] = "DUPLICATE_CASE_TRIAL"
                cases.pop(previous, None)
                raise CaseRejected("DUPLICATE_CASE_TRIAL")
            identities[key] = entry.id
            signature = (sha256(raw), entry.style_text, entry.style_provenance)
            if case.id in case_versions and case_versions[case.id] != signature:
                raise CaseRejected("CASE_OR_STYLE_CHANGED_BETWEEN_TRIALS")
            case_versions[case.id] = signature
            _case_authority(case, catalogue, registry.as_of)
            cases[entry.id] = case
        except (ValueError, OSError, KeyError) as exc:
            errors[entry.id] = str(exc) if isinstance(exc, CaseRejected) else type(exc).__name__
    if sum(map(len, files.values())) > MAX_CAPTURE_BYTES:
        raise ValueError("registered input capture exceeds limit")
    return CapturedStudy(registry, catalogue, files, cases, errors, metadata)


def create_output(output: Path, files: dict[str, bytes]) -> None:
    if output.exists() or any(p.is_symlink() for p in (output, *output.parents)):
        raise ValueError("output must be a new nonsymlink directory")
    normalized = output.resolve()
    if (
        normalized.is_relative_to(ROOT)
        and subprocess.run(
            ["git", "check-ignore", "-q", str(normalized)], cwd=ROOT, check=False
        ).returncode
    ):
        raise ValueError("repository output must be ignored")
    if sum(map(len, files.values())) > MAX_CAPTURE_BYTES:
        raise ValueError("evidence capture exceeds limit")
    output.mkdir(parents=True, exist_ok=False)
    for relative, raw in files.items():
        _write(output / relative, raw)


def finish_output(output: Path, kind: str, before: dict, summary: dict) -> dict:
    after = code_identity()
    summary.update(evidence_valid=before == after, code_unchanged_during_run=before == after)
    if before != after:
        summary["positive_results_usable"] = False
        for key in (
            "presentation_ready_pairs",
            "verified_presentation_arms",
            "baseline_raw_valid",
            "baseline_raw_valid_rate_checked",
            "baseline_raw_valid_rate_all_registered",
            "valid_plans",
            "valid_rate_all_requests",
            "independent_pass_rate_checked_candidates",
        ):
            if key in summary:
                summary[key] = None
        if "style" in summary:
            summary["style"]["higher_mean_all_requested"] = None
            summary["style"]["comparison_complete"] = False
            for key in summary["style"]:
                if key.startswith("mean_"):
                    summary["style"][key] = None
        # These exclusive output files were created by this invocation only.
        for path in (output / "presentations").glob("*.json"):
            path.unlink()
    _write(output / "summary.json", _encoded(summary))
    artifacts = {
        p.relative_to(output).as_posix(): _bytes(p) for p in output.rglob("*") if p.is_file()
    }
    if sum(map(len, artifacts.values())) > MAX_CAPTURE_BYTES:
        raise ValueError("completed evidence exceeds capture limit")
    manifest = {
        "version": kind,
        "code_after": after,
        "files": {path: sha256(raw) for path, raw in sorted(artifacts.items())},
    }
    raw = _encoded(manifest)
    _write(output / "manifest.json", raw)
    return {"run_sha256": sha256(raw), "summary": summary}


def read_run(reference: EvidenceFile, base: Path) -> dict[str, bytes]:
    manifest_path = base / reference.path
    raw = _bytes(manifest_path)
    if sha256(raw) != reference.sha256:
        raise ValueError("baseline run manifest changed")
    manifest = _json_object(raw)
    if set(manifest) != {"version", "code_after", "files"} or manifest["version"] != (
        "baseline-registered-evidence-1"
    ):
        raise ValueError("registered baseline evidence required")
    if not isinstance(manifest["files"], dict) or not manifest["files"]:
        raise ValueError("baseline run manifest must list evidence files")
    files = {"manifest.json": raw}
    for relative, expected in manifest["files"].items():
        # The only non-JSON artifacts are exact saved prompt/template bytes.
        test_path = relative[:-4] + ".json" if relative.endswith(".txt") else relative
        EvaluationCase._relative_json(test_path)
        if relative == "manifest.json":
            raise ValueError("manifest cannot list itself")
        content = _bytes(manifest_path.parent / relative)
        if sha256(content) != expected:
            raise ValueError("baseline run evidence changed")
        files[relative] = content
        if sum(map(len, files.values())) > MAX_CAPTURE_BYTES:
            raise ValueError("baseline run evidence exceeds capture limit")
    if _json_object(files["summary.json"])["evidence_valid"] is not True:
        raise ValueError("baseline run invalidated")
    return files


def _baseline_result(
    study: CapturedStudy,
    entry: RegisteredPair,
    files: dict[str, bytes],
    *,
    result_type: type[BaselineResult] = BaselineResult,
    run_version: str = "baseline-registered-run-1",
) -> BaselineResult:
    case = study.cases[entry.id]
    run = _json_object(files["run.json"])
    if (
        run["version"] != run_version
        or run["purpose"] != study.registry.purpose
        or files["inputs/registry.json"] != study.files["inputs/registry.json"]
        or files["inputs/catalogue.json"] != study.files["inputs/catalogue.json"]
        or files[f"inputs/cases/{entry.id}.json"] != study.files[f"inputs/cases/{entry.id}.json"]
        or files["inputs/prompt-template.txt"] != study.files["inputs/prompt-template.txt"]
    ):
        raise ValueError("baseline experiment inputs differ")
    record = result_type.model_validate(_json_object(files[f"results/{entry.id}.json"]))
    call = _json_object(files[f"raw/{entry.id}.json"])
    prompt = files[f"prompts/{entry.id}.txt"]
    request = _json_object(files[f"requests/{entry.id}.json"])
    if (
        record.case != case
        or record.trial != entry.trial
        or record.call.model_dump(mode="json") != call
        or prompt != render_prompt(case).encode()
        or record.call.prompt_sha256 != sha256(prompt)
        or request["input_sha256"] != study.input_hash(entry.id)
    ):
        raise ValueError("baseline prompt/call/case binding differs")
    if record.grade is not None and record.grade.raw_sha256 != sha256(
        (record.call.raw_text or "").encode()
    ):
        raise ValueError("baseline grade does not bind raw reply")
    if record.call.outcome == "ok":
        candidates = record.call.raw_candidates
        if (
            not record.call.generation_attempted
            or record.call.finish_reason != "STOP"
            or len(candidates) != 1
            or candidates[0].get("finish_reason") != "STOP"
        ):
            raise ValueError("complete call has no matching visible raw candidate")
        parts = candidates[0].get("parts", [])
        if (
            not isinstance(parts, list)
            or not parts
            or any(
                not isinstance(part, dict)
                or set(part) - {"text", "thought"}
                or part.get("thought")
                or not isinstance(part.get("text"), str)
                for part in parts
            )
            or "".join(part.get("text", "") for part in parts) != record.call.raw_text
        ):
            raise ValueError("raw reply differs from retained visible candidate")
    return record


def selection_for_presentation(case: BaselineCase, selected: Plan) -> Plan:
    """Validate exact choices/protection; use common preferences, never rescue a bad selection."""
    if any(
        getattr(selected, field) != getattr(case.initial_selection, field)
        for field in ("room_id", "room_revision", "budget_cents", "catalogue_snapshot")
    ):
        raise ValueError("selection experiment identity changed")
    originals = {i.id: i for i in case.initial_selection.items}
    choices = {i.id: i for i in selected.items}
    required = (
        set(case.context.required_item_ids)
        | set(case.context.pinned_product_ids)
        | {
            i.id
            for i in originals.values()
            if not isinstance(i, CatalogueItem) or i.role == "must_have" or i.pinned
        }
    )
    if not required <= choices.keys() or not choices.keys() <= originals.keys():
        raise ValueError("required/owned/pinned or unknown slot violation")
    items = []
    for original in originals.values():
        item = choices.get(original.id)
        if item is None:
            continue
        if isinstance(original, CatalogueItem):
            if (
                not isinstance(item, CatalogueItem)
                or item.product_id not in case.allowed_products[item.id]
            ):
                raise ValueError("product outside common pool")
            if (original.pinned or original.id in case.context.pinned_product_ids) and (
                item.product_id != original.product_id
            ):
                raise ValueError("pinned product changed")
            expected = original.model_copy(
                update={
                    "product_id": item.product_id,
                    "snapshot": case.context.products[item.product_id],
                },
                deep=True,
            )
            if item != expected:
                raise ValueError("selection changed trusted item facts/role/protection")
        elif item != original:
            raise ValueError("owned reference changed")
        items.append(item.model_dump())
    data = case.initial_selection.model_dump(exclude={"verification", "placements", "delivery"})
    data["items"] = items
    data["preferences"] = [
        p.model_dump()
        for p in case.initial_selection.preferences
        if p.item in choices and (p.target not in originals or p.target in choices)
    ]
    return Plan.model_validate(data)


def _present(case: BaselineCase, selection: Plan, limits: SolveLimits) -> dict:
    trusted = selection_context(case, selection)
    room, plan, context, settings = (
        case.room.model_copy(deep=True),
        selection.model_copy(deep=True),
        trusted.model_copy(deep=True),
        limits.model_copy(deep=True),
    )
    result = solve_layout(room, plan, context, settings)
    row = {"state": result.status, "result": result.model_dump(mode="json")}
    if case.catalogue_validation is not None:
        row["context"] = trusted.model_dump(mode="json")
    if (room, plan, context, settings) != (case.room, selection, trusted, limits):
        row["state"] = "audit_failed"
        row["error_code"] = "SOLVER_MUTATED_INPUT"
        return row
    if result.status == "verified":
        fresh = verify_plan(case.room, result.plan, trusted)
        row["independent_report"] = fresh.model_dump(mode="json")
        try:
            exact = selection_for_presentation(case, result.plan) == selection
        except ValueError:
            exact = False
        if (
            not fresh.passed
            or not report_is_current(result.report, case.room, result.plan, trusted)
            or fresh.model_dump(exclude={"checked_at"})
            != result.report.model_dump(exclude={"checked_at"})
            or not exact
            or result.plan.preferences != selection.preferences
            or result.elapsed_s > limits.time_limit_s
        ):
            row["state"] = "audit_failed"
    return row


def _roomcraft(
    study: CapturedStudy, entry: RegisteredPair, raw: bytes
) -> tuple[RoomcraftEvidence, Plan, CheckReport]:
    evidence = RoomcraftEvidence.model_validate(_json_object(raw))
    case = study.cases[entry.id]
    selection = selection_for_presentation(case, evidence.plan)
    context = selection_context(case, selection)
    if (
        evidence.input_sha256 != study.input_hash(entry.id)
        or evidence.purpose != study.registry.purpose
        or evidence.context != context
    ):
        raise ValueError("RoomCraft evidence uses different common authority")
    recheck = verify_plan(case.room, evidence.plan, context)
    if evidence.report is not None and (
        not report_is_current(evidence.report, case.room, evidence.plan, context)
        or evidence.report.model_dump(exclude={"checked_at"})
        != recheck.model_dump(exclude={"checked_at"})
    ):
        raise ValueError("RoomCraft original report is not current")
    return evidence, selection, recheck


def _style_pair(
    study: CapturedStudy,
    entry: RegisteredPair,
    selections: dict[str, Plan],
    bindings: dict,
    *,
    pair_type: type[StylePair] = StylePair,
) -> StylePair:
    case = study.cases[entry.id]
    products = {p.id: p for p in study.catalogue.products}
    selected = {
        arm: {i.id: i.product_id for i in plan.items if isinstance(i, CatalogueItem)}
        for arm, plan in selections.items()
    }
    return pair_type(
        id=entry.id,
        partition=study.registry.partition,
        purpose="authored_smoke"
        if study.registry.purpose == "authored_smoke"
        else "provided_selections",
        style_text=entry.style_text,
        language=entry.language,
        catalogue_snapshot=case.context.catalogue_snapshot,
        ranking_space=study.registry.ranking_space,
        images={
            pid: products[pid].image_sha256
            for pool in case.allowed_products.values()
            for pid in pool
        },
        allowed_products=case.allowed_products,
        required_slots=[
            slot for slot in case.context.required_item_ids if slot in case.allowed_products
        ],
        roomcraft=selected["roomcraft"],
        llm_only=selected["llm_only"],
        roomcraft_evidence=sha256(_encoded(bindings["roomcraft"])),
        llm_only_evidence=sha256(_encoded(bindings["llm_only"])),
    )


def run_pairing(
    registry_path: Path, evidence_path: Path, output: Path, model_dir: Path | None
) -> dict:
    """Join actual saved evidence, solve exact selections, and independently score local images."""
    study = capture_study(registry_path)
    join_raw = _bytes(evidence_path)
    join = EvidenceJoin.model_validate(_json_object(join_raw))
    if join.registry_sha256 != sha256(study.files["inputs/registry.json"]):
        raise ValueError("evidence join refers to a different registry")
    entries = {e.id: e for e in join.entries}
    if not entries.keys() <= {e.id for e in study.registry.entries}:
        raise ValueError("evidence join contains an unregistered slot")
    captured = {**study.files, "inputs/evidence-join.json": join_raw}
    baselines, roomcraft, source_errors = {}, {}, {}
    runs = {}
    for entry in study.registry.entries:
        if entry.id not in study.cases:
            continue
        source = entries.get(entry.id)
        if source is None:
            continue
        for arm, ref in (("llm_only", source.baseline_manifest), ("roomcraft", source.roomcraft)):
            if ref is None:
                continue
            try:
                if arm == "llm_only":
                    key = (ref.path, ref.sha256)
                    if key not in runs:
                        files = read_run(ref, evidence_path.parent)
                        if sum(map(len, captured.values())) + sum(map(len, files.values())) > (
                            MAX_CAPTURE_BYTES
                        ):
                            raise MemoryError("joined evidence capture exceeds limit")
                        prefix = f"sources/baseline-{len(runs):03d}"
                        captured.update({f"{prefix}/{name}": raw for name, raw in files.items()})
                        runs[key] = files
                    baselines[entry.id] = runs[key]
                else:
                    raw = _bytes(evidence_path.parent / ref.path)
                    if sha256(raw) != ref.sha256:
                        raise ValueError("RoomCraft evidence bytes changed")
                    if sum(map(len, captured.values())) + len(raw) > MAX_CAPTURE_BYTES:
                        raise MemoryError("joined evidence capture exceeds limit")
                    roomcraft[entry.id] = raw
                    captured[f"sources/roomcraft/{entry.id}.json"] = raw
            except (ValueError, OSError, KeyError, TypeError) as exc:
                source_errors[(entry.id, arm)] = type(exc).__name__
    return run_captured_pairing(
        study, baselines, roomcraft, source_errors, captured, output, model_dir
    )


def run_captured_pairing(
    study: CapturedStudy,
    baselines: dict[str, dict[str, bytes]],
    roomcraft: dict[str, bytes],
    source_errors: dict[tuple[str, str], str],
    captured: dict[str, bytes],
    output: Path,
    model_dir: Path | None,
    *,
    baseline_result_type: type[BaselineResult] = BaselineResult,
    style_pair_type: type[StylePair] = StylePair,
    baseline_run_version: str = "baseline-registered-run-1",
) -> dict:
    """Execute already captured inputs; trusted adapters own partition/file-access gates.

    Class parameters come from internal code, never from an external selector. The
    development loader keeps its strict models; the gated final adapter supplies
    explicit inherited models that retain the held-out partition and validators.
    """
    partition = study.registry.partition
    if partition not in {"dev", "held_out"}:
        raise ValueError("unsupported captured partition")
    if not issubclass(baseline_result_type, BaselineResult) or not issubclass(
        style_pair_type, StylePair
    ):
        raise ValueError("pairing requires inherited result/style models")
    if (
        type(study.registry).model_validate(_json_object(study.files["inputs/registry.json"]))
        != study.registry
        or CatalogueFile.model_validate(_json_object(study.files["inputs/catalogue.json"]))
        != study.catalogue
    ):
        raise ValueError("captured common inputs differ from validated study")
    for entry_id, case in study.cases.items():
        if (
            case.partition != partition
            or type(case).model_validate(_json_object(study.files[f"inputs/cases/{entry_id}.json"]))
            != case
        ):
            raise ValueError("captured case or partition differs from validated study")
        _case_authority(case, study.catalogue, study.registry.as_of)
    if any(captured.get(path) != raw for path, raw in study.files.items()):
        raise ValueError("output capture differs from validated study bytes")
    final = partition == "held_out"
    limitations = list(LIMITATIONS)
    if final:
        limitations[0] = "Final selection comparison execution; no KPI or human-results claim."
    before = code_identity()
    create_output(output, captured)
    _write(
        output / "run.json",
        _encoded(
            {
                "version": "k4-final-pairing-run-1" if final else "k4-pairing-run-1",
                "partition": partition,
                "started_at": datetime.now(UTC).isoformat(),
                "purpose": study.registry.purpose,
                "code_before": before,
                "registered_slots": [e.id for e in study.registry.entries],
                "counterbalancing": "Registry order: even RoomCraft=A; odd RoomCraft=B.",
                "limitations": limitations,
            }
        ),
    )
    model, model_error = None, "CLIP_NOT_REQUESTED"
    if model_dir is not None:
        try:
            model = LocalClip(model_dir, VectorCache(ROOT / ".roomcraft-cache/clip/vectors"))
            model_error = None
        except (ValueError, OSError, RuntimeError, ImportError) as exc:
            model_error = type(exc).__name__
    rows, scores, failures, exports = [], [], [], {}
    for index, entry in enumerate(study.registry.entries):
        row = {
            "id": entry.id,
            "trial": entry.trial,
            **study.metadata.get(entry.id, {}),
            "input_sha256": study.input_hash(entry.id)
            if f"inputs/cases/{entry.id}.json" in study.files
            else None,
            "input_error": study.errors.get(entry.id),
            "arms": {},
            "presentation_ready": False,
            "style_state": "missing_bound_selection",
        }
        selections, bindings = {}, {}
        case = study.cases.get(entry.id)
        for arm in ("llm_only", "roomcraft"):
            arm_row = {"state": "missing_evidence", "presentation": {"state": "not_attempted"}}
            row["arms"][arm] = arm_row
            if case is None:
                arm_row["state"] = "invalid_registered_input"
                continue
            if (entry.id, arm) in source_errors:
                arm_row.update(state="evidence_error", error_type=source_errors[(entry.id, arm)])
                continue
            try:
                if arm == "llm_only":
                    files = baselines.get(entry.id)
                    if files is None:
                        continue
                    record = _baseline_result(
                        study,
                        entry,
                        files,
                        result_type=baseline_result_type,
                        run_version=baseline_run_version,
                    )
                    grade = grade_call(case, record.call)
                    arm_row.update(
                        original_grade=record.grade.model_dump(mode="json")
                        if record.grade
                        else None,
                        raw_regrade=grade.model_dump(mode="json") if grade else None,
                        call=record.call.model_dump(mode="json"),
                        state=grade.outcome if grade else record.call.outcome,
                        provider_identity=_json_object(files["run.json"])["provider"],
                    )
                    if (
                        grade is None
                        or grade.candidate is None
                        or grade.outcome not in {"valid", "invalid"}
                    ):
                        continue
                    selection = selection_for_presentation(case, grade.candidate)
                    binding = {
                        "manifest_sha256": sha256(files["manifest.json"]),
                        "result_sha256": sha256(files[f"results/{entry.id}.json"]),
                        "raw_sha256": grade.raw_sha256,
                    }
                else:
                    raw = roomcraft.get(entry.id)
                    if raw is None:
                        continue
                    evidence, selection, report = _roomcraft(study, entry, raw)
                    arm_row.update(
                        state="bound_selection",
                        original_recheck=report.model_dump(mode="json"),
                        source_model=evidence.model,
                        source_model_revision=evidence.model_revision,
                        provenance=evidence.provenance,
                    )
                    binding = {"source_sha256": sha256(raw)}
                # Unsupported baskets cannot contribute a positive style/fit result.
                # Fee resolution does not repair the raw model's coordinates.
                selection_context(case, selection)
                selections[arm] = selection
                binding.update(
                    input_sha256=row["input_sha256"],
                    selection=selection.model_dump(mode="json"),
                )
                arm_row["bound_selection"] = selection.model_dump(mode="json")
                try:
                    arm_row["presentation"] = _present(
                        case, selection, study.registry.presentation_limits
                    )
                except Exception as exc:
                    arm_row["presentation"] = {"state": "error", "error_type": type(exc).__name__}
                binding["presentation"] = arm_row["presentation"]
                bindings[arm] = binding
            except (ValueError, KeyError, TypeError) as exc:
                arm_row.update(state="binding_failed", error_type=type(exc).__name__)
        if len(selections) == 2:
            row["presentation_ready"] = all(
                a["presentation"]["state"] == "verified" for a in row["arms"].values()
            )
            try:
                pair = _style_pair(study, entry, selections, bindings, pair_type=style_pair_type)
                _write(output / f"pairs/{entry.id}.json", _encoded(pair.model_dump(mode="json")))
                _write(output / f"bindings/{entry.id}.json", _encoded(bindings))
                if model is None:
                    raise CaseRejected(model_error)
                text = model.text(pair.style_text)
                selected_ids = set(pair.roomcraft.values()) | set(pair.llm_only.values())
                images = {
                    pid: model.image(image_path(pid, pair.images[pid]), pair.images[pid])
                    for pid in sorted(selected_ids)
                }
                score = score_pair(pair, text, images)
                _write(
                    output / f"vectors/{entry.id}.json",
                    _encoded(
                        {
                            "text": text.model_dump(mode="json"),
                            "images": {pid: v.model_dump(mode="json") for pid, v in images.items()},
                        }
                    ),
                )
                _write(output / f"scores/{entry.id}.json", _encoded(score.model_dump(mode="json")))
                scores.append(score)
                row["style_state"] = "scored"
            except (ValueError, KeyError, OSError, RuntimeError, ImportError) as exc:
                row["style_state"] = "error"
                row["style_error"] = (
                    str(exc) if isinstance(exc, CaseRejected) else type(exc).__name__
                )
        if row["style_state"] != "scored":
            failures.append({"case_id": entry.id, "state": row["style_state"]})
        if row["presentation_ready"]:
            order = ["roomcraft", "llm_only"] if index % 2 == 0 else ["llm_only", "roomcraft"]
            exports[entry.id] = {
                "id": entry.id,
                "partition": partition,
                "room": case.room.model_dump(mode="json"),
                "context": case.context.model_dump(mode="json"),
                "layouts": {
                    label: row["arms"][arm]["presentation"]["result"]["plan"]
                    for label, arm in zip(("A", "B"), order, strict=True)
                },
                "reports": {
                    label: row["arms"][arm]["presentation"]["independent_report"]
                    for label, arm in zip(("A", "B"), order, strict=True)
                },
            }
            if case.catalogue_validation is not None:
                exports[entry.id].pop("context")
                exports[entry.id]["contexts"] = {
                    label: row["arms"][arm]["presentation"]["context"]
                    for label, arm in zip(("A", "B"), order, strict=True)
                }
            _write(
                output / f"private-mapping/{entry.id}.json",
                _encoded(dict(zip(("A", "B"), order, strict=True))),
            )
        _write(output / f"grades/{entry.id}.json", _encoded(row))
        rows.append(row)
    unchanged = before == code_identity()
    if unchanged:
        for entry_id, export in exports.items():
            _write(output / f"presentations/{entry_id}.json", _encoded(export))
    summary = summarize_pairs(rows, scores, failures)
    summary["purpose"] = study.registry.purpose
    summary["partition"] = partition
    summary["limitations"] = limitations
    if final:
        summary["scope"] = "registered_final_selection_pairing"
        summary["style"]["limitations"][0] = (
            "CLIP is an automatic proxy; no human style/layout or blind-preference ratings."
        )
    return finish_output(
        output,
        "k4-final-pairing-evidence-1" if final else "k4-pairing-evidence-1",
        before,
        summary,
    )


def summarize_pairs(rows: list[dict], scores: list[PairScore], failures: list[dict]) -> dict:
    baseline = [r["arms"]["llm_only"] for r in rows]
    raw_checked = [
        a["raw_regrade"]
        for a in baseline
        if a.get("raw_regrade", {}) and a["raw_regrade"].get("report")
    ]
    return {
        "scope": "registered_development_selection_pairing",
        "registered_trials": len(rows),
        "known_distinct_cases": len({r["case_id"] for r in rows if r.get("case_id")}),
        "known_distinct_source_groups": len(
            {r["source_group"] for r in rows if r.get("source_group")}
        ),
        "invalid_registered_inputs": sum(r["input_error"] is not None for r in rows),
        "baseline_states": dict(Counter(a["state"] for a in baseline)),
        "baseline_raw_outcomes": dict(
            Counter(
                a["raw_regrade"]["outcome"] if a.get("raw_regrade") else a["call"]["outcome"]
                for a in baseline
                if a.get("call")
            )
        ),
        "baseline_joined_sources": sum(bool(a.get("call")) for a in baseline),
        "baseline_generation_attempts": sum(
            bool(a.get("call", {}).get("generation_attempted")) for a in baseline
        ),
        "baseline_raw_checked": len(raw_checked),
        "baseline_raw_valid": sum(g["outcome"] == "valid" for g in raw_checked),
        "baseline_raw_valid_rate_checked": sum(g["outcome"] == "valid" for g in raw_checked)
        / len(raw_checked)
        if raw_checked
        else None,
        "baseline_raw_valid_rate_all_registered": sum(g["outcome"] == "valid" for g in raw_checked)
        / len(rows),
        "roomcraft_states": dict(Counter(r["arms"]["roomcraft"]["state"] for r in rows)),
        "presentation_states": {
            arm: dict(Counter(r["arms"][arm]["presentation"]["state"] for r in rows))
            for arm in ("roomcraft", "llm_only")
        },
        "verified_presentation_arms": sum(
            a["presentation"]["state"] == "verified" for r in rows for a in r["arms"].values()
        ),
        "presentation_ready_pairs": sum(r["presentation_ready"] for r in rows),
        "style": summarize_style(scores, failures, len(rows)),
        "human_ratings": None,
        "same_model_actual_agent_comparison_certified": False,
        "k4_satisfied": None,
        "model_calls": 0,
        "limitations": LIMITATIONS,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--model-dir", type=Path, default=ROOT / ".roomcraft-cache/clip/model")
    parser.add_argument("--skip-clip", action="store_true")
    args = parser.parse_args()
    try:
        value = run_pairing(
            args.registry, args.evidence, args.output, None if args.skip_clip else args.model_dir
        )
        print(json.dumps(value, indent=2, allow_nan=False))
        summary = value["summary"]
        return int(
            not summary["evidence_valid"]
            or summary["presentation_ready_pairs"] != summary["registered_trials"]
            or (not args.skip_clip and not summary["style"]["comparison_complete"])
        )
    except (ValueError, OSError, KeyError, TypeError, MemoryError) as exc:
        print(f"K4 pairing failed: {type(exc).__name__}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
