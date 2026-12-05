"""Offline reports from captured runs; no solving or original frozen-source reads."""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from roomcraft_schema import Plan, Room, SolveLimits, VerificationContext, compute_input_hash
from roomcraft_solver.checker import context_hash

from .benchmark import BenchmarkCase, CaseResult
from .benchmark import summarize as summarize_engine
from .dataset import read_regular_bytes
from .feng_shui import RULE_IDS, PairEvaluation, assert_input_parity
from .feng_shui import summarize as summarize_pairs
from .final import LIMITATIONS as FINAL_LIMITATIONS
from .final import FinalRequestResult, RoomEngineExpectations, summarize_final
from .freeze import EvaluationCase, FreezeManifest, RoomInput

Kind = Literal["engine-dev", "feng-shui-dev", "final-engine"]
Hash = Annotated[str, Field(pattern=r"^sha256:[0-9a-f]{64}$")]
Count = Annotated[int, Field(ge=1, le=1000)]
MAX_FILE_BYTES = 16 * 1024 * 1024
MAX_TOTAL_BYTES = 64 * 1024 * 1024
MAX_ROWS = 1000
OUTCOMES = (
    "verified",
    "infeasible",
    "timeout",
    "search_limit",
    "invalid_input",
    "error",
    "needs_substitution",
    "revision_limit",
)
NOTICE = (
    "Recorded development observations only. The exporter checks artifact consistency and "
    "recomputes arithmetic; it does not reverify geometry or authenticate source truth. "
    "Hashes identify captured bytes, not approval. No held-out, physical, human or full KPI claim. "
    "Timings and zero API cost cover the engine only, excluding models, embeddings, API, database "
    "and browser."
)
FINAL_NOTICE = (
    "Recorded final-engine artifacts only, restricted to frozen room requests. "
    "Wish/edit cases remain unevaluated. This exporter checks captured evidence and arithmetic; "
    "it does not reverify geometry, authenticate source truth or certify full proposal KPIs. "
    "Hashes identify bytes, not approval. Engine timings and zero API cost exclude models, "
    "embeddings, API, database and browser. No physical or human results are created."
)


class ReportError(ValueError):
    """Invalid, inconsistent or unsupported evidence; safe to present without raw input."""


class _ManifestBase(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    started_at: str
    full_case_count: Count
    limits: SolveLimits
    python: str
    platform: str | None = None
    machine: str | None = None
    logical_cpus: Annotated[int, Field(ge=1)] | None = None
    ortools: str
    git_head: str
    git_dirty: bool
    source_hashes: dict[str, Hash]


class _EngineManifest(_ManifestBase):
    scope: Literal["synthetic_engine_development_only"]
    selected_case_count: Count
    input_files: dict[str, Hash]
    cases: dict[str, Hash]


class _PairIdentity(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    standard: Hash
    enabled: Hash
    hard_inputs: Hash


class _PairManifest(_ManifestBase):
    scope: Literal["synthetic_engine_feng_shui_on_off_development_only"]
    selected_pair_count: Count
    input_file_hashes: dict[str, Hash]
    fixture_semantics: str
    run_order: str
    cases: dict[str, _PairIdentity]


class _CodeIdentity(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    source_hashes: dict[str, Hash]
    python: str
    packages: dict[str, str]
    git_head: str


class _OmittedLanguage(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    id: str
    kind: Literal["wish", "edit"]
    reason: str = Field(min_length=1)


class _FinalRun(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    runner_version: Literal["final-engine-1"]
    started_at: str
    scope: Literal["held_out_frozen_engine_rooms_only_partial"]
    inventory_scope: Literal["partial", "proposal"]
    manifest_sha256: Hash
    final_evaluation_request: str = Field(min_length=1)
    limits: SolveLimits
    code_identity_before: _CodeIdentity
    frozen_artifacts: dict[str, Hash]
    requested_room_budget_slots: Count
    unevaluated_language_cases: list[_OmittedLanguage]
    source_cases: list[EvaluationCase]
    limitations: list[str]


def _bytes(value: object) -> bytes:
    return (
        json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    ).encode()


def _hash(raw: bytes) -> str:
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def _pairs(values: list[tuple[str, object]]) -> dict[str, object]:
    result = {}
    for key, value in values:
        if key in result:
            raise ReportError("duplicate JSON object key")
        result[key] = value
    return result


def _invalid_constant(_: str) -> None:
    raise ReportError("non-finite JSON number")


def _json(raw: bytes) -> object:
    try:
        return json.loads(raw, object_pairs_hook=_pairs, parse_constant=_invalid_constant)
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise ReportError("invalid, duplicate-key or non-finite JSON") from exc


def _nonsymlink(path: Path) -> None:
    if any(p.is_symlink() for p in (path, *path.parents)):
        raise ReportError("artifact and output paths must not contain symlinks")


@dataclass
class _Capture:
    root: Path
    files: dict[str, bytes] = field(default_factory=dict)

    def read(self, name: str) -> bytes:
        if name in self.files:
            return self.files[name]
        relative = Path(name)
        if relative.is_absolute() or ".." in relative.parts:
            raise ReportError("artifact path must stay inside the declared run")
        path = self.root / relative
        _nonsymlink(path)
        try:
            raw = read_regular_bytes(path, max_bytes=MAX_FILE_BYTES)
        except (OSError, ValueError) as exc:
            raise ReportError(
                "required artifact missing, unsafe or exceeds the file size cap"
            ) from exc
        if (
            len(raw) > MAX_FILE_BYTES
            or sum(map(len, self.files.values())) + len(raw) > MAX_TOTAL_BYTES
        ):
            raise ReportError("artifact size cap exceeded")
        self.files[name] = raw
        return raw

    def json(self, name: str) -> object:
        return _json(self.read(name))


def _rows(capture: _Capture, name: str, model: type[BaseModel]) -> list[BaseModel]:
    lines = capture.read(name).splitlines()
    if not 1 <= len(lines) <= MAX_ROWS or any(not line.strip() for line in lines):
        raise ReportError("raw rows must be nonempty, bounded JSONL without blank records")
    results = []
    for line in lines:
        _json(line)
        results.append(model.model_validate_json(line, strict=True))
    return results


def _engine_row(row: CaseResult, *, frozen_case: BenchmarkCase | None = None) -> None:
    # The dev runner's manifest registers case IDs and input hashes, not separate source IDs.
    match = re.fullmatch(
        r"hf_(gen[0-9]{6})_(flat|slope|radiator|keep_free)_([1-9][0-9]*)", row.case_id
    )
    if frozen_case is not None:
        if (row.case_id, row.source_group, row.variant, row.budget_cents, row.input_hash) != (
            frozen_case.id,
            frozen_case.source_group,
            frozen_case.variant,
            frozen_case.context.budget_cents,
            frozen_case.input_hash(),
        ):
            raise ReportError("raw engine row disagrees with captured final request")
        plan_id, room_id = frozen_case.selection.id, frozen_case.room.id
    elif (
        not match
        or row.source_group != f"{match[1]}_Bedroom-{match[1][3:]}"
        or row.variant != match[2]
        or row.budget_cents != int(match[3])
        or not re.fullmatch(r"sha256:[0-9a-f]{64}", row.input_hash)
    ):
        raise ReportError("raw row source, variant, budget or identity is inconsistent")
    else:
        plan_id, room_id = row.case_id, "hf_" + match[1]
    if row.recovery is None:
        if (
            row.released
            or row.recheck_passed
            or row.independent_recheck is not None
            or row.resolved_by is not None
            or row.revision_rounds != 0
            or row.outcome != "error"
            or row.error_type is None
        ):
            raise ReportError("raw engine row lacks its required recovery evidence")
        return
    attempt = row.recovery.attempts[-1]
    final = attempt.result
    expected = final.status if row.recovery.status == "stopped" else row.recovery.status
    if (
        row.released != (final.plan is not None)
        or row.revision_rounds != attempt.revision_round
        or row.outcome != ("error" if row.error_type else expected)
        or row.resolved_by != (attempt.resolved_by if row.recheck_passed else None)
    ):
        raise ReportError("raw engine flags disagree with recovery evidence")
    if row.recheck_passed:
        check = row.independent_recheck
        if (
            not row.released
            or row.error_type
            or check is None
            or not check.passed
            or final.report is None
            or not final.report.passed
            or check.model_dump(exclude={"checked_at"})
            != final.report.model_dump(exclude={"checked_at"})
        ):
            raise ReportError("claimed independent pass lacks matching recorded reports")
    if not row.released and row.independent_recheck is not None:
        raise ReportError("unreleased row has an unexpected plan recheck")
    if final.plan is not None:
        plan = final.plan
        if (
            (plan.id, plan.room_id, plan.budget_cents) != (plan_id, room_id, row.budget_cents)
            or plan.verification is None
            or final.report is None
            or plan.verification.input_hash != final.report.input_hash
            or plan.verification.total_cents != final.report.total_cents
            or plan.verification.passed != final.report.passed
            or plan.verification.checker_version != final.report.checker_version
            or plan.verification.violations != final.report.violations
        ):
            raise ReportError("released plan identity or embedded evidence is inconsistent")


def _registered(ids: list[str], cases: dict[str, object], selected: int, full: int) -> None:
    if (
        len(ids) != len(set(ids))
        or set(ids) != set(cases)
        or len(ids) != selected
        or selected > full
    ):
        raise ReportError("missing, duplicate, extra or miscounted registered rows")


def _case(value: object) -> BenchmarkCase:
    if not isinstance(value, dict) or set(value) != {
        "case_id",
        "source_group",
        "variant",
        "room",
        "selection",
        "context",
        "limits",
    }:
        raise ReportError("malformed captured paired inputs")
    return BenchmarkCase(
        value["case_id"],
        value["source_group"],
        value["variant"],
        Room.model_validate_json(_bytes(value["room"]), strict=True),
        Plan.model_validate_json(_bytes(value["selection"]), strict=True),
        VerificationContext.model_validate_json(_bytes(value["context"]), strict=True),
        SolveLimits.model_validate_json(_bytes(value["limits"]), strict=True),
    )


def _paired_row(
    row: PairEvaluation, identity: _PairIdentity, capture: _Capture, limits: SolveLimits
) -> None:
    arms = (row.standard, row.enabled)
    for arm in arms:
        _engine_row(arm.engine)
        if arm.engine.case_id != row.case_id or arm.engine.source_group != row.source_group:
            raise ReportError("paired and arm identities disagree")
        if arm.assessment_state == "scored":
            check, assessment = arm.scoring_check, arm.assessment
            if (
                not arm.engine.recheck_passed
                or check is None
                or not check.passed
                or assessment is None
                or arm.assessment_error_type is not None
                or (assessment.input_hash, assessment.context_hash)
                != (check.input_hash, check.context_hash)
            ):
                raise ReportError("scored arm lacks matching recorded check and assessment")
            keys = [(r.item_id, r.rule_id) for r in assessment.rules]
            if len(keys) != len(set(keys)) or any(i != "bed" or r not in RULE_IDS for i, r in keys):
                raise ReportError("duplicate or unexpected paired rule identities")
        elif arm.assessment_state == "no_released_plan" and arm.engine.released:
            raise ReportError("assessment state disagrees with released plan")
        elif arm.assessment_state == "error" and arm.assessment_error_type is None:
            raise ReportError("assessment error lacks an error type")
    if (row.standard.engine.input_hash, row.enabled.engine.input_hash, row.hard_inputs_hash) != (
        identity.standard,
        identity.enabled,
        identity.hard_inputs,
    ):
        raise ReportError("paired input hashes disagree with registration")
    payload = capture.json(f"inputs/{row.case_id}.json")
    if not isinstance(payload, dict) or set(payload) != {"standard", "enabled"}:
        raise ReportError("paired input file needs both arms")
    a, b = _case(payload["standard"]), _case(payload["enabled"])
    if (a.input_hash(), b.input_hash(), assert_input_parity(a, b)) != (
        identity.standard,
        identity.enabled,
        identity.hard_inputs,
    ):
        raise ReportError("captured paired inputs disagree with registration")
    for name, case, arm in zip(("standard", "enabled"), (a, b), arms, strict=True):
        if (case.id, case.source_group, case.variant, case.context.budget_cents) != (
            arm.engine.case_id,
            arm.engine.source_group,
            arm.engine.variant,
            arm.engine.budget_cents,
        ):
            raise ReportError("captured paired inputs disagree with raw row identity")
        if case.limits != limits:
            raise ReportError("captured paired limits disagree with manifest")
        raw = capture.read(f"raw/{row.case_id}/{name}.json")
        _json(raw)
        if CaseResult.model_validate_json(raw, strict=True) != arm.engine:
            raise ReportError("paired arm disagrees with separately recorded raw engine artifact")
        if arm.engine.released:
            final = arm.engine.recovery.attempts[-1].result
            expected_hash = compute_input_hash(final.plan, case.room)
            if final.report.input_hash != expected_hash:
                raise ReportError("recorded paired plan hash does not bind the captured room/plan")
            if arm.scoring_check and arm.scoring_check.input_hash != expected_hash:
                raise ReportError("paired scoring check does not bind the captured room/plan")
            if arm.engine.recheck_passed and final.report.context_hash != context_hash(
                case.context
            ):
                raise ReportError("claimed engine pass does not bind the captured arm context")
            if arm.assessment_state == "scored":
                # Both unchanged layouts are scored under the enabled context. It differs
                # only in soft preferences, which cannot change fit findings or money.
                if arm.scoring_check.context_hash != context_hash(b.context):
                    raise ReportError(
                        "claimed scoring pass does not bind the captured enabled context"
                    )
                ignored = {"checked_at", "context_hash"}
                if arm.scoring_check.model_dump(exclude=ignored) != final.report.model_dump(
                    exclude=ignored
                ):
                    raise ReportError(
                        "scoring check contradicts the recorded unchanged plan report"
                    )


def _load(capture: _Capture, kind: Kind) -> tuple[dict, list[CaseResult], int, int, bool | None]:
    manifest_bytes = capture.read("manifest.json")
    _json(manifest_bytes)
    if kind == "engine-dev":
        manifest = _EngineManifest.model_validate_json(manifest_bytes, strict=True)
        rows = _rows(capture, "requests.jsonl", CaseResult)
        _registered(
            [r.case_id for r in rows],
            manifest.cases,
            manifest.selected_case_count,
            manifest.full_case_count,
        )
        for row in rows:
            _engine_row(row)
            if row.input_hash != manifest.cases[row.case_id]:
                raise ReportError("raw input hash disagrees with manifest registration")
        summary = summarize_engine(rows)
        selected, full, usable = len(rows), manifest.full_case_count, None
    else:
        manifest = _PairManifest.model_validate_json(manifest_bytes, strict=True)
        pairs = _rows(capture, "pairs.jsonl", PairEvaluation)
        _registered(
            [p.case_id for p in pairs],
            manifest.cases,
            manifest.selected_pair_count,
            manifest.full_case_count,
        )
        registration_order = list(manifest.cases)
        for pair in pairs:
            index = registration_order.index(pair.case_id)
            expected = "enabled_then_standard" if index % 2 else "standard_then_enabled"
            if pair.run_order != expected:
                raise ReportError("pair run order disagrees with registered alternating order")
            _paired_row(pair, manifest.cases[pair.case_id], capture, manifest.limits)
        summary = summarize_pairs(pairs)
        summary["code_unchanged_during_run"] = (
            capture.json("source-hashes-after.json") == manifest.source_hashes
        )
        summary["input_files_unchanged_during_run"] = (
            capture.json("input-hashes-after.json") == manifest.input_file_hashes
        )
        usable = (
            summary["code_unchanged_during_run"] and summary["input_files_unchanged_during_run"]
        )
        rows = [arm.engine for p in pairs for arm in (p.standard, p.enabled)]
        selected, full = len(pairs), manifest.full_case_count
    claimed = capture.json("summary.json")
    if _bytes(claimed) != _bytes(summary):
        raise ReportError("claimed summary differs from regenerated raw-row summary")
    return summary, rows, selected, full, usable


def _final_row(
    row: FinalRequestResult, case: EvaluationCase, run: _FinalRun, capture: _Capture
) -> None:
    paths = (case.input_path, case.expected_path, case.provenance_path)
    if (row.case_id, row.request_id, row.source_group, row.origin) != (
        case.id,
        f"{case.id}__{row.budget_cents}",
        case.source_group,
        case.origin,
    ) or row.frozen_artifacts != {p: run.frozen_artifacts[p] for p in paths}:
        raise ReportError("final row identities or frozen references disagree with registration")
    if (row.state == "evaluated") != (row.error_type is None):
        raise ReportError("final row state and error evidence disagree")
    try:
        room = RoomInput.model_validate_json(
            capture.read("sealed-artifacts/" + case.input_path), strict=True
        ).room
        contract = RoomEngineExpectations.model_validate_json(
            capture.read("sealed-artifacts/" + case.expected_path), strict=True
        )
        requests = {r.budget_cents: r for r in contract.requests}
        if set(requests) != set(case.budgets_cents):
            raise ValueError("budget set mismatch")
    except ValueError as exc:
        if (
            row.state != "invalid_frozen_case"
            or row.engine is not None
            or row.acceptable_outcomes is not None
            or row.expectation_matches is not None
        ):
            raise ReportError(
                "invalid frozen contract is not retained as an unexecuted slot"
            ) from exc
        return
    request = requests[row.budget_cents]
    if row.acceptable_outcomes != request.acceptable_outcomes:
        raise ReportError("final outcome labels differ from the captured frozen contract")
    expected_match = (
        row.engine.outcome in request.acceptable_outcomes
        if row.state == "evaluated" and row.engine and request.acceptable_outcomes is not None
        else None
    )
    if row.expectation_matches != expected_match:
        raise ReportError("final outcome label comparison contradicts raw evidence")
    if row.engine is None:
        if row.state == "evaluated":
            raise ReportError("evaluated final slot lacks its engine record")
        return
    if row.state == "invalid_frozen_case":
        raise ReportError("invalid frozen slot unexpectedly contains an executed engine record")
    engine = row.engine
    if (engine.case_id, engine.source_group, engine.variant, engine.budget_cents) != (
        row.request_id,
        case.source_group,
        "frozen_unmodified",
        row.budget_cents,
    ):
        raise ReportError("final engine record does not identify its registered slot")
    benchmark = BenchmarkCase(
        row.request_id,
        case.source_group,
        "frozen_unmodified",
        room,
        request.selection,
        request.context,
        run.limits,
    )
    expected_inputs = dict(
        room=room.model_dump(mode="json"),
        selection=request.selection.model_dump(mode="json"),
        context=request.context.model_dump(mode="json"),
        limits=run.limits.model_dump(mode="json"),
        input_hash=benchmark.input_hash(),
    )
    if _bytes(capture.json(f"engine-inputs/{row.request_id}.json")) != _bytes(expected_inputs):
        raise ReportError("captured engine inputs disagree with the frozen request")
    raw = capture.read(f"raw-results/{row.request_id}.json")
    _json(raw)
    if CaseResult.model_validate_json(raw, strict=True) != engine:
        raise ReportError("final engine record differs from its separately captured raw result")
    # The runner can retain mutated/stale evidence in evaluation_error rows. Never
    # promote those rows; only an evaluated record can contribute a successful result.
    if row.state == "evaluated":
        _engine_row(engine, frozen_case=benchmark)
        if engine.released and engine.recheck_passed:
            final = engine.recovery.attempts[-1].result
            if (final.report.input_hash, final.report.context_hash) != (
                compute_input_hash(final.plan, room),
                context_hash(request.context),
            ):
                raise ReportError("final claimed pass does not bind its captured room/plan/context")


def _load_final(
    capture: _Capture, expected_sha256: str
) -> tuple[dict, list[FinalRequestResult], _FinalRun]:
    run_bytes = capture.read("run.json")
    _json(run_bytes)
    run = _FinalRun.model_validate_json(run_bytes, strict=True)
    frozen_bytes = capture.read("frozen-manifest.json")
    if _hash(frozen_bytes) != expected_sha256 or run.manifest_sha256 != expected_sha256:
        raise ReportError(
            "final run/freeze digest does not match the independently supplied digest"
        )
    _json(frozen_bytes)
    frozen = FreezeManifest.model_validate_json(frozen_bytes, strict=True)
    rooms = [c for c in frozen.index.cases if c.partition == "held_out" and c.kind == "room"]
    omitted = [c for c in frozen.index.cases if c.partition == "held_out" and c.kind != "room"]
    if (
        run.source_cases != rooms
        or run.inventory_scope != frozen.index.scope
        or [(c.id, c.kind) for c in run.unevaluated_language_cases]
        != [(c.id, c.kind) for c in omitted]
        or run.limitations != FINAL_LIMITATIONS
        or not run.final_evaluation_request.strip()
    ):
        raise ReportError(
            "final run scope, room/language inventory or limitations differ from the seal"
        )
    held_paths = {
        p for c in rooms + omitted for p in (c.input_path, c.expected_path, c.provenance_path)
    }
    sealed = {f.path: f for f in frozen.files if f.path in held_paths}
    if run.frozen_artifacts != {p: f.sha256 for p, f in sealed.items()}:
        raise ReportError("final captured-artifact registration differs from the freeze")
    for path, identity in sealed.items():
        # These are copied artifacts inside the run. Never dereference original paths.
        raw = capture.read("sealed-artifacts/" + path)
        value = _json(raw)
        canonical = json.dumps(
            value, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode()
        if (len(raw), _hash(raw), _hash(canonical)) != (
            identity.byte_count,
            identity.sha256,
            identity.canonical_sha256,
        ):
            raise ReportError("captured sealed bytes do not match the expected freeze")
    registered = {f"{c.id}__{b}": c for c in rooms for b in c.budgets_cents}
    if len(registered) != run.requested_room_budget_slots:
        raise ReportError("final requested slot count disagrees with the frozen inventory")
    rows = _rows(capture, "requests.jsonl", FinalRequestResult)
    _registered([r.request_id for r in rows], registered, len(registered), len(registered))
    for row in rows:
        _final_row(row, registered[row.request_id], run, capture)
    summary = summarize_final(rows)
    after_bytes = capture.read("code-identity-after.json")
    _json(after_bytes)
    after = _CodeIdentity.model_validate_json(after_bytes, strict=True)
    unchanged = after == run.code_identity_before
    summary.update(
        inventory_scope=frozen.index.scope,
        room_cases=len(rooms),
        unevaluated_language_cases=len(omitted),
        requested_room_budget_slots=run.requested_room_budget_slots,
        completed_record_slots=len(rows),
        code_unchanged_during_run=unchanged,
        evidence_valid=unchanged and len(rows) == run.requested_room_budget_slots,
    )
    if not summary["evidence_valid"]:
        summary["k1_engine_validity_of_released"] = None
        summary["k2_engine_plan_found_all_slots"] = None
        summary["rate_suppression_reason"] = "Runtime identity or completed-slot count changed."
    if _bytes(capture.json("summary.json")) != _bytes(summary):
        raise ReportError("claimed final summary differs from regenerated raw-row summary")
    return summary, rows, run


def _text(value: object) -> str:
    if value is None:
        return "undefined / not claimed"
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def _escape(value: object) -> str:
    # Encode Markdown punctuation too: labels cannot create links, tables or raw HTML.
    escaped = html.escape(_text(value), quote=True)
    for char in "|`*_[]\\":
        escaped = escaped.replace(char, f"&#{ord(char)};")
    return escaped.replace("\r", "&#13;").replace("\n", "&#10;")


def _flatten(value: object, prefix: str = "") -> list[tuple[str, str]]:
    if isinstance(value, dict):
        if not value:
            return [(prefix, "none recorded (empty map)")]
        return [
            row
            for k, v in sorted(value.items(), key=lambda kv: str(kv[0]))
            for row in _flatten(v, f"{prefix}.{k}" if prefix else str(k))
        ]
    if isinstance(value, list):
        return [(f"{prefix}[{i}]", _text(v)) for i, v in enumerate(value)] or [
            (prefix, "none recorded")
        ]
    return [(prefix, _text(value))]


@dataclass(frozen=True)
class _Table:
    title: str
    headers: tuple[str, ...]
    rows: list[tuple[object, ...]]


def _tables(summary: dict, rows: list[CaseResult], kind: Kind) -> list[_Table]:
    tables = []
    engines = (
        {"engine": summary}
        if kind == "engine-dev"
        else {arm: summary[arm]["engine"] for arm in ("standard", "enabled")}
    )
    for name, engine in engines.items():
        tables.append(
            _Table(
                f"{name}: recorded release denominators",
                ("Measure", "Count", "Denominator"),
                [
                    (
                        "Independently passed / all requests",
                        engine["independently_passed"],
                        engine["requests"],
                    ),
                    ("Released / all requests", engine["released_plans"], engine["requests"]),
                    (
                        "Independent passes / released plans",
                        engine["independently_passed"],
                        engine["released_plans"],
                    ),
                    (
                        "Release gate failures / released plans",
                        engine["release_gate_failures"],
                        engine["released_plans"],
                    ),
                ],
            )
        )
        tables.append(
            _Table(
                f"{name}: all outcomes",
                ("Outcome", "Count", "All requests"),
                [
                    (key, engine["outcomes"].get(key, 0), engine["requests"])
                    for key in sorted(set(OUTCOMES) | set(engine["outcomes"]))
                ],
            )
        )
        tables.append(
            _Table(
                f"{name}: successful resolvers",
                ("Resolver", "Count"),
                [
                    (key, engine["success_by_resolver"].get(key, 0))
                    for key in ("initial", "rule", "agent")
                ],
            )
        )
        tables.append(
            _Table(
                f"{name}: revision rounds, all requests",
                ("Round", "Count"),
                [(key, engine["revision_rounds"].get(key, 0)) for key in range(4)],
            )
        )
    if kind == "feng-shui-dev":
        tables.append(
            _Table(
                "Paired plan availability, all registered pairs",
                ("Category", "Count", "All pairs"),
                [
                    (key, value, summary["requested_pairs"])
                    for key, value in summary["paired_plan_found"].items()
                ],
            )
        )
        comparison = summary["conditional_penalty_comparison"]
        tables.append(
            _Table(
                "Penalty comparison: both verified and all rules assessed only",
                ("Category", "Count", "Assessed pairs"),
                [
                    (key, comparison[key], comparison["pairs"])
                    for key in ("enabled_lower", "equal", "enabled_higher")
                ],
            )
        )
        tables.append(
            _Table(
                "Pair exclusions remain visible",
                ("Measure", "Count"),
                [
                    ("Incomparable penalty pairs", summary["incomparable_penalty_pairs"]),
                    ("All registered pairs", summary["requested_pairs"]),
                ],
            )
        )
        for arm in ("standard", "enabled"):
            rules = summary[arm]["rules"]
            keys = (
                "expected",
                "assessed",
                "satisfied",
                "unsatisfied",
                "not_assessed_including_missing",
                "missing_report_or_rule",
            )
            tables.append(
                _Table(
                    f"{arm}: every rule and missing category",
                    ("Rule", *keys),
                    [(rule, *(rules[rule][key] for key in keys)) for rule in RULE_IDS],
                )
            )
    tables.append(
        _Table(
            "Every recorded request (standard then enabled for each pair)",
            (
                "Case",
                "Outcome",
                "Released",
                "Recorded recheck passed",
                "Round",
                "Resolver",
                "Error",
            ),
            [
                (
                    r.case_id,
                    r.outcome,
                    r.released,
                    r.recheck_passed,
                    r.revision_rounds,
                    r.resolved_by,
                    r.error_type,
                )
                for r in rows
            ],
        )
    )
    tables.append(
        _Table(
            "Complete regenerated summary, including limitations",
            ("Field", "Value"),
            _flatten(summary),
        )
    )
    return tables


def _final_tables(summary: dict, rows: list[FinalRequestResult]) -> list[_Table]:
    valid = summary["evidence_valid"]
    counts = [
        (
            "Independent valid releases / all registered slots",
            summary["independently_valid_released_plans"],
            summary["room_budget_slots"],
        ),
        (
            "Independent valid releases / released plans",
            summary["independently_valid_released_plans"],
            summary["released_plans"],
        ),
        (
            "Release gate or evidence failures / released plans",
            summary["release_gate_or_evidence_failures"],
            summary["released_plans"],
        ),
    ]
    tables = [
        _Table(
            "Recorded final-engine denominators"
            if valid
            else "Diagnostic counts; validity rates suppressed",
            ("Measure", "Count", "Denominator") if valid else ("Measure", "Diagnostic count"),
            counts if valid else [(label, count) for label, count, _ in counts],
        )
    ]
    outcomes = sorted(
        set(OUTCOMES)
        | {"invalid_frozen_case", "evaluation_error"}
        | set(summary["outcomes_all_slots"])
    )
    tables.append(
        _Table(
            "All registered slot outcomes, including unexecuted and failed slots",
            ("Outcome", "Count"),
            [(key, summary["outcomes_all_slots"].get(key, 0)) for key in outcomes],
        )
    )
    tables.append(
        _Table(
            "Every final record state",
            ("State", "Count"),
            [
                (state, sum(row.state == state for row in rows))
                for state in ("evaluated", "invalid_frozen_case", "evaluation_error")
            ],
        )
    )
    tables.append(
        _Table(
            "Successful final requests by revision round and resolver",
            ("Round and resolver", "Count"),
            [
                (
                    f"{round_}:{resolver}",
                    summary["success_by_round_and_resolver"].get(f"{round_}:{resolver}", 0),
                )
                for round_ in range(4)
                for resolver in ("initial", "rule", "agent")
            ],
        )
    )
    tables.append(
        _Table(
            "Every registered room-budget slot",
            (
                "Request",
                "Source group",
                "Origin",
                "Budget cents",
                "State",
                "Engine outcome",
                "Released",
                "Recorded recheck passed",
                "Outer error",
                "Engine error",
            ),
            [
                (
                    r.request_id,
                    r.source_group,
                    r.origin,
                    r.budget_cents,
                    r.state,
                    r.engine.outcome if r.engine else None,
                    bool(r.engine and r.engine.released),
                    bool(r.engine and r.engine.recheck_passed),
                    r.error_type,
                    r.engine.error_type if r.engine else None,
                )
                for r in rows
            ],
        )
    )
    tables.append(
        _Table(
            "Complete regenerated summary, including omitted language and limitations",
            ("Field", "Value"),
            _flatten(summary),
        )
    )
    return tables


def _render(
    tables: list[_Table],
    status: str,
    scope: str,
    *,
    title: str = "RoomCraft development evaluation report",
    notice: str = NOTICE,
) -> tuple[bytes, bytes]:
    intro = [title, status, scope, notice]
    markdown = ["# " + intro[0], *intro[1:]]
    body = ["<h1>" + html.escape(intro[0]) + "</h1>"]
    body.extend(f"<p>{html.escape(text)}</p>" for text in intro[1:])
    for table in tables:
        markdown.extend(
            [
                "## " + _escape(table.title),
                "| " + " | ".join(_escape(h) for h in table.headers) + " |",
                "| " + " | ".join("---" for _ in table.headers) + " |",
                *("| " + " | ".join(_escape(c) for c in row) + " |" for row in table.rows),
            ]
        )
        body.append(
            '<section tabindex="0"><table><caption>'
            + html.escape(table.title)
            + "</caption><thead><tr>"
        )
        body.extend(f'<th scope="col">{html.escape(h)}</th>' for h in table.headers)
        body.append("</tr></thead><tbody>")
        for row in table.rows:
            body.append("<tr>")
            for i, cell in enumerate(row):
                tag = 'th scope="row"' if i == 0 else "td"
                end = "th" if i == 0 else "td"
                body.append(f"<{tag}>{html.escape(_text(cell))}</{end}>")
            body.append("</tr>")
        body.append("</tbody></table>")
        if len(table.headers) == 3 and table.headers[1] == "Count":
            body.append(
                '<ul class="bars" aria-label="' + html.escape(table.title, quote=True) + '">'
            )
            for label, count, total in table.rows:
                if not isinstance(count, int) or not isinstance(total, int):
                    continue
                text = f"{label}: {count} / {total}" + (" (undefined rate)" if total == 0 else "")
                body.append(
                    f'<li><span>{html.escape(text)}</span><meter min="0" '
                    f'max="{max(total, 1)}" value="{count}" '
                    f'aria-label="{html.escape(text, quote=True)}">'
                    f"{html.escape(text)}</meter></li>"
                )
            body.append("</ul>")
        body.append("</section>")
    # No JavaScript, fonts, remote images, links, external styles or active source text.
    document = (
        """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy"
content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>REPORT_TITLE</title><style>
body{font:16px/1.55 system-ui,sans-serif;color:#17222d;background:#fff;margin:2rem auto;
max-width:90rem;padding:0 1rem}h1{font-size:2rem}p{max-width:85ch;overflow-wrap:anywhere}
section{margin:2rem 0;overflow-x:auto}table{border-collapse:collapse;width:100%;min-width:40rem}
caption{text-align:left;font-weight:700;font-size:1.15rem;margin-bottom:.6rem}
th,td{padding:.5rem;border:1px solid #bac6cc;text-align:left;overflow-wrap:anywhere}
thead{background:#edf2f4}thead th{overflow-wrap:normal}
tbody th{font-weight:500}.bars{list-style:none;padding:0}
.bars li{display:grid;gap:.3rem;margin:.5rem 0}meter{width:100%;max-width:40rem;height:1rem}
@media print{body{font-size:10pt;margin:0}section{overflow:visible}tr{break-inside:avoid}}
</style></head><body><main>"""
        + "\n".join(body)
        + "</main></body></html>\n"
    )
    document = document.replace("REPORT_TITLE", html.escape(title), 1)
    # Keep table lines adjacent; separate prose/headings from tables using blank lines.
    md = ""
    for line in markdown:
        md += ("\n" if line.startswith("|") and md.rstrip().endswith("|") else "\n\n") + line
    return (md.lstrip() + "\n").encode(), document.encode()


def export_report(
    run: Path,
    output: Path,
    *,
    kind: Kind,
    expected_sha256: str | None = None,
    final_evaluation_request: str | None = None,
) -> dict[str, str]:
    """Export captured evidence; final authorization/digest gates precede every source read."""
    if kind not in ("engine-dev", "feng-shui-dev", "final-engine"):
        raise ReportError("unsupported scope; stress, baseline and K4 exports are not implemented")
    if kind == "final-engine":
        if not isinstance(final_evaluation_request, str) or not final_evaluation_request.strip():
            raise ReportError(
                "an explicit team final-evaluation request is required before reading artifacts"
            )
        if not isinstance(expected_sha256, str) or not re.fullmatch(
            r"sha256:[0-9a-f]{64}", expected_sha256
        ):
            raise ReportError("an independently recorded expected freeze SHA-256 is required")
    _nonsymlink(run)
    _nonsymlink(output)
    if output.exists() or output.resolve().is_relative_to(run.resolve()):
        raise ReportError("output must be a new directory outside the input run")
    capture = _Capture(run)
    try:
        if kind == "final-engine":
            summary, rows, final_run = _load_final(capture, expected_sha256)
            selected = full = final_run.requested_room_budget_slots
            usable = summary["evidence_valid"]
        else:
            summary, rows, selected, full, usable = _load(capture, kind)
    except ValidationError as exc:
        raise ReportError("artifact schema validation failed") from exc
    status = f"Recorded selection: {selected}/{full} registered development cases or pairs. " + (
        "PARTIAL SELECTION; not a complete run."
        if selected < full
        else "All registered slots present."
    )
    if kind == "final-engine":
        status = (
            f"Recorded room-budget slots: {selected}/{full}. "
            f"Frozen inventory scope: {summary['inventory_scope']}. "
            f"Unevaluated language cases: {summary['unevaluated_language_cases']}. "
            "Room engine evidence only; no full proposal KPI claim."
        )
    if usable is False:
        status += (
            " POSITIVE RESULTS UNUSABLE: source or input identity changed during the run; "
            "counts below are diagnostics."
        )
    elif usable is None:
        status += " Runtime/input stability during this benchmark was not recorded."
    provenance_rows = [(name, _hash(raw)) for name, raw in sorted(capture.files.items())]
    tables = (
        _final_tables(summary, rows) if kind == "final-engine" else _tables(summary, rows, kind)
    )
    tables.append(
        _Table(
            "Captured artifact SHA-256 identities (not source authentication)",
            ("Artifact", "SHA-256"),
            provenance_rows,
        )
    )
    # Retain all runtime/limits/source hashes as producer assertions; never dereference paths.
    tables.append(
        _Table(
            "Recorded manifest metadata and registrations",
            ("Field", "Value"),
            _flatten(capture.json("run.json" if kind == "final-engine" else "manifest.json")),
        )
    )
    notice = FINAL_NOTICE if kind == "final-engine" else NOTICE
    title = (
        "RoomCraft final engine evaluation report"
        if kind == "final-engine"
        else "RoomCraft development evaluation report"
    )
    markdown, document = _render(tables, status, summary["scope"], title=title, notice=notice)
    outputs = {"report.md": markdown, "report.html": document, "summary.json": _bytes(summary)}
    hashes = {name: _hash(raw) for name, raw in sorted(outputs.items())}
    outputs["provenance.json"] = _bytes(
        {
            "exporter_version": "final-engine-report-1"
            if kind == "final-engine"
            else "development-report-1",
            "kind": kind,
            "input_hashes": dict(provenance_rows),
            "output_hashes": hashes,
            "positive_results_usable": usable,
            "selected": selected,
            "full_registered": full,
            "limitations": notice,
            "identity_limit": (
                "Producer manifests are unsigned assertions. Consistent rewriting cannot be "
                "authenticated; export creates no fresh geometry checks."
            ),
        }
    )
    output.mkdir(parents=True, exist_ok=False)
    for name, raw in outputs.items():
        with (output / name).open("xb") as stream:
            stream.write(raw)
    return hashes


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--kind", choices=("engine-dev", "feng-shui-dev", "final-engine"), required=True
    )
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--expected-sha256")
    parser.add_argument("--final-evaluation-request")
    args = parser.parse_args(argv)
    try:
        export_report(
            args.run,
            args.output,
            kind=args.kind,
            expected_sha256=args.expected_sha256,
            final_evaluation_request=args.final_evaluation_request,
        )
    except (ReportError, OSError, ValueError, TypeError, KeyError, RecursionError):
        print(
            "Export refused: missing, invalid, inconsistent or unsupported evidence/output.",
            file=sys.stderr,
        )
        return 2
    print("Evaluation report exported; see report.md, report.html and provenance.json.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
