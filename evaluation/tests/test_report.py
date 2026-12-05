"""Authored captured-artifact fixtures; no solver/model/frozen-data execution."""

from __future__ import annotations

import hashlib
import json
import sys
from dataclasses import replace
from pathlib import Path

import pytest

from evaluation import benchmark, report
from evaluation.benchmark import BenchmarkCase, CaseResult, summarize
from evaluation.feng_shui import (
    ModeEvaluation,
    PairEvaluation,
    assert_input_parity,
    case_payload,
)
from evaluation.feng_shui import summarize as summarize_pairs
from roomcraft_schema import (
    CheckPolicy,
    DoorOpening,
    Plan,
    Room,
    SolveLimits,
    VerificationContext,
    compute_input_hash,
)
from roomcraft_schema.feng_shui import FengShuiConfig, FengShuiReport
from roomcraft_solver.checker import context_hash

HASH = "sha256:" + "a" * 64
OTHER_HASH = "sha256:" + "b" * 64
LIMITS = SolveLimits(time_limit_s=1, max_candidates=2)


def _write(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def _error(budget: int = 25000) -> CaseResult:
    return CaseResult(
        case_id=f"hf_gen000000_flat_{budget}",
        source_group="gen000000_Bedroom-000000",
        variant="flat",
        budget_cents=budget,
        input_hash=HASH,
        outcome="error",
        elapsed_s=0.5,
        revision_rounds=0,
        resolved_by=None,
        released=False,
        recheck_passed=False,
        error_type="AuthoredError",
    )


def _manifest() -> dict:
    return dict(
        started_at="authored-no-runtime",
        full_case_count=2,
        limits=LIMITS.model_dump(),
        python="recorded",
        ortools="recorded",
        git_head="authored",
        git_dirty=True,
        source_hashes={"never/dereference.py": HASH},
    )


@pytest.fixture
def engine(tmp_path: Path) -> Path:
    run = tmp_path / "engine"
    rows = [_error(), _error(50000)]
    manifest = _manifest() | dict(
        scope="synthetic_engine_development_only",
        selected_case_count=2,
        input_files={"never/read/source.json": HASH},
        cases={r.case_id: r.input_hash for r in rows},
    )
    _write(run / "manifest.json", manifest)
    (run / "requests.jsonl").write_text("".join(r.model_dump_json() + "\n" for r in rows))
    _write(run / "summary.json", summarize(rows))
    return run


def _case() -> BenchmarkCase:
    room = Room(
        schema_version="1.0",
        id="hf_gen000000",
        revision=1,
        ceiling_height_cm=250,
        outline=[{"x_cm": x, "y_cm": y} for x, y in [(0, 0), (300, 0), (300, 300), (0, 300)]],
    )
    context = VerificationContext(
        policy=CheckPolicy(
            id="authored",
            walkway_width_cm=60,
            window_clearance_cm=60,
            radiator_clearance_cm=10,
            allowed_rotations=[0, 90, 180, 270],
        ),
        budget_cents=25000,
        catalogue_snapshot="authored",
        products={},
        access_sides={},
        entrance_id="entry",
    )
    selection = Plan(
        schema_version="1.0",
        id="hf_gen000000_flat_25000",
        room_id=room.id,
        room_revision=1,
        catalogue_snapshot="authored",
        budget_cents=25000,
        items=[],
    )
    return BenchmarkCase(
        selection.id, "gen000000_Bedroom-000000", "flat", room, selection, context, LIMITS
    )


@pytest.fixture
def paired(tmp_path: Path) -> Path:
    run = tmp_path / "paired"
    a = _case()
    b = BenchmarkCase(
        a.id,
        a.source_group,
        a.variant,
        a.room,
        a.selection,
        a.context.model_copy(update={"feng_shui": FengShuiConfig()}),
        a.limits,
    )
    modes = []
    for name, case in (("standard", a), ("enabled", b)):
        row = _error().model_copy(update={"input_hash": case.input_hash()})
        _write(run / "raw" / case.id / f"{name}.json", row.model_dump(mode="json"))
        modes.append(
            ModeEvaluation(
                engine=row, assessment_state="no_released_plan", assessment_elapsed_s=0.1
            )
        )
    pair = PairEvaluation(
        case_id=a.id,
        source_group=a.source_group,
        hard_inputs_hash=assert_input_parity(a, b),
        run_order="standard_then_enabled",
        standard=modes[0],
        enabled=modes[1],
    )
    manifest = _manifest() | dict(
        scope="synthetic_engine_feng_shui_on_off_development_only",
        full_case_count=1,
        selected_pair_count=1,
        input_file_hashes={"never/read/source.json": HASH},
        fixture_semantics="authored error fixture only",
        run_order="alternating",
        cases={
            a.id: dict(
                standard=a.input_hash(), enabled=b.input_hash(), hard_inputs=pair.hard_inputs_hash
            )
        },
    )
    _write(run / "manifest.json", manifest)
    _write(run / "source-hashes-after.json", manifest["source_hashes"])
    _write(run / "input-hashes-after.json", manifest["input_file_hashes"])
    _write(run / "inputs" / f"{a.id}.json", dict(standard=case_payload(a), enabled=case_payload(b)))
    (run / "pairs.jsonl").write_text(pair.model_dump_json() + "\n")
    _write(
        run / "summary.json",
        summarize_pairs([pair])
        | dict(code_unchanged_during_run=True, input_files_unchanged_during_run=True),
    )
    return run


def test_actual_benchmark_output_can_be_exported(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    case = replace(_case(), limits=SolveLimits(time_limit_s=10, max_candidates=2))
    case.room.openings = [
        DoorOpening(
            id="entry",
            kind="door",
            wall=3,
            offset_cm=20,
            width_cm=80,
            hinge="start",
            swing="inward",
        )
    ]
    monkeypatch.setattr(benchmark, "validate_development", lambda *_: [])
    monkeypatch.setattr(benchmark, "build_cases", lambda *_: [case])
    output = tmp_path / "benchmark"
    monkeypatch.setattr(
        sys,
        "argv",
        ["benchmark", "--time-limit", "10", "--max-cases", "1", "--output", str(output)],
    )
    assert benchmark.main() == 0
    manifest = json.loads((output / "manifest.json").read_bytes())
    assert {"platform", "machine", "logical_cpus"} <= manifest.keys()
    destination = tmp_path / "report"
    report.export_report(output, destination, kind="engine-dev")
    summary = json.loads((destination / "summary.json").read_bytes())
    assert summary["requests"] == summary["released_plans"] == 1


def test_repeatable_outputs_and_hashes_ignore_destination(engine: Path, tmp_path: Path) -> None:
    a, b = tmp_path / "first", tmp_path / "second"
    assert report.export_report(engine, a, kind="engine-dev") == report.export_report(
        engine, b, kind="engine-dev"
    )
    assert {p.name: p.read_bytes() for p in a.iterdir()} == {
        p.name: p.read_bytes() for p in b.iterdir()
    }
    provenance = json.loads((a / "provenance.json").read_text())
    for name, expected in provenance["output_hashes"].items():
        assert expected == "sha256:" + hashlib.sha256((a / name).read_bytes()).hexdigest()
    for name, expected in provenance["input_hashes"].items():
        assert expected == "sha256:" + hashlib.sha256((engine / name).read_bytes()).hexdigest()
    assert provenance["positive_results_usable"] is None


@pytest.mark.parametrize(
    "field,value",
    [("requests", 1), ("released_plans", 2), ("pass_rate_of_released", 1.0), ("model_calls", 1)],
)
def test_forged_summary_refused_before_output(
    engine: Path, tmp_path: Path, field: str, value: object
) -> None:
    summary = json.loads((engine / "summary.json").read_text())
    summary[field] = value
    _write(engine / "summary.json", summary)
    output = tmp_path / "report"
    with pytest.raises(report.ReportError, match="summary"):
        report.export_report(engine, output, kind="engine-dev")
    assert not output.exists()


@pytest.mark.parametrize(
    "change", ["missing", "duplicate", "hash", "source", "budget", "flags", "count", "bool"]
)
def test_altered_rows_or_registration_fail(engine: Path, tmp_path: Path, change: str) -> None:
    rows = [json.loads(line) for line in (engine / "requests.jsonl").read_text().splitlines()]
    if change == "missing":
        rows.pop()
    elif change == "duplicate":
        rows[1] = rows[0]
    elif change == "hash":
        rows[0]["input_hash"] = OTHER_HASH
    elif change == "source":
        rows[0]["source_group"] = "forged-source"
    elif change == "budget":
        rows[0]["budget_cents"] += 1
    elif change == "flags":
        rows[0]["recheck_passed"] = True
    elif change == "bool":
        rows[0]["released"] = 0
    else:
        m = json.loads((engine / "manifest.json").read_text())
        m["selected_case_count"] = 1
        _write(engine / "manifest.json", m)
    (engine / "requests.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    with pytest.raises(report.ReportError):
        report.export_report(engine, tmp_path / "report", kind="engine-dev")


def test_partial_selection_and_zero_release_are_explicit(engine: Path, tmp_path: Path) -> None:
    m = json.loads((engine / "manifest.json").read_text())
    m["full_case_count"] = 60
    _write(engine / "manifest.json", m)
    output = tmp_path / "report"
    report.export_report(engine, output, kind="engine-dev")
    md, page = [(output / name).read_text() for name in ("report.md", "report.html")]
    assert "2/60" in md and "PARTIAL SELECTION" in md
    assert "undefined / not claimed" in md and "undefined rate" in page
    assert "timeout" in md and "needs&#95;substitution" in md
    assert "| agent | 0 |" in md and "| 3 | 0 |" in md
    assert json.loads((output / "summary.json").read_text())["requests"] == 2


def test_output_is_immutable(engine: Path, tmp_path: Path) -> None:
    output = tmp_path / "report"
    report.export_report(engine, output, kind="engine-dev")
    original = {p.name: p.read_bytes() for p in output.iterdir()}
    with pytest.raises(report.ReportError, match="new directory"):
        report.export_report(engine, output, kind="engine-dev")
    assert original == {p.name: p.read_bytes() for p in output.iterdir()}


def test_labels_cannot_create_html_or_markdown_resources(engine: Path, tmp_path: Path) -> None:
    malicious = "<script>alert(1)</script> [x](https://bad.invalid) | `raw` **bold**"
    m = json.loads((engine / "manifest.json").read_text())
    m["python"] = malicious
    _write(engine / "manifest.json", m)
    output = tmp_path / "report"
    report.export_report(engine, output, kind="engine-dev")
    md, page = [(output / name).read_text() for name in ("report.md", "report.html")]
    assert "<script>" not in md + page and "&lt;script&gt;" in md + page
    assert "[x](" not in md and "&#124;" in md and "&#96;raw&#96;" in md
    assert "<script" not in page and "<img" not in page and " src=" not in page
    assert "<a " not in page and " href=" not in page
    assert "<caption>" in page and 'scope="col"' in page and "aria-label=" in page


def test_paired_missing_scores_retain_all_rule_denominators(paired: Path, tmp_path: Path) -> None:
    output = tmp_path / "report"
    report.export_report(paired, output, kind="feng-shui-dev")
    s = json.loads((output / "summary.json").read_text())
    assert s["requested_pairs"] == s["incomparable_penalty_pairs"] == 1
    assert s["conditional_penalty_comparison"]["pairs"] == 0
    assert s["conditional_penalty_comparison"]["mean_enabled"] is None
    for arm in ("standard", "enabled"):
        for counts in s[arm]["rules"].values():
            assert counts["expected"] == counts["missing_report_or_rule"] == 1
            assert counts["satisfied"] == counts["assessed"] == 0


@pytest.mark.parametrize("change", ["hard_hash", "input", "raw", "run_order", "summary"])
def test_paired_tampering_refused(paired: Path, tmp_path: Path, change: str) -> None:
    pair_path = paired / "pairs.jsonl"
    pair = json.loads(pair_path.read_text())
    if change == "hard_hash":
        pair["hard_inputs_hash"] = OTHER_HASH
    elif change == "run_order":
        pair["run_order"] = "enabled_then_standard"
    elif change == "input":
        path = paired / "inputs" / (pair["case_id"] + ".json")
        data = json.loads(path.read_text())
        data["enabled"]["context"]["budget_cents"] += 1
        _write(path, data)
    elif change == "raw":
        path = paired / "raw" / pair["case_id"] / "enabled.json"
        data = json.loads(path.read_text())
        data["elapsed_s"] += 1
        _write(path, data)
    else:
        path = paired / "summary.json"
        data = json.loads(path.read_text())
        data["conditional_penalty_comparison"]["pairs"] = 1
        _write(path, data)
    pair_path.write_text(json.dumps(pair) + "\n")
    with pytest.raises(ValueError):
        report.export_report(paired, tmp_path / "report", kind="feng-shui-dev")
    assert not (tmp_path / "report").exists()


def test_runtime_change_is_diagnostic_not_usable(paired: Path, tmp_path: Path) -> None:
    _write(paired / "source-hashes-after.json", {"never/dereference.py": OTHER_HASH})
    summary = json.loads((paired / "summary.json").read_text())
    summary["code_unchanged_during_run"] = False
    _write(paired / "summary.json", summary)
    output = tmp_path / "report"
    report.export_report(paired, output, kind="feng-shui-dev")
    assert "POSITIVE RESULTS UNUSABLE" in (output / "report.md").read_text()
    assert json.loads((output / "provenance.json").read_text())["positive_results_usable"] is False


def test_unsupported_kind_refused_before_any_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def forbidden(*args: object, **kwargs: object) -> bytes:
        raise AssertionError("must not read final artifacts")

    monkeypatch.setattr(report._Capture, "read", forbidden)
    with pytest.raises(report.ReportError, match="unsupported scope"):
        report.export_report(tmp_path / "unread", tmp_path / "output", kind="baseline-final")


def test_duplicate_json_keys_and_caps_fail_closed(
    engine: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = engine / "summary.json"
    original = path.read_bytes()
    path.write_bytes(b'{"requests":2,"requests":2}')
    with pytest.raises(report.ReportError, match="JSON"):
        report.export_report(engine, tmp_path / "report", kind="engine-dev")
    path.write_bytes(original)
    monkeypatch.setattr(report, "MAX_FILE_BYTES", 10)
    with pytest.raises(report.ReportError, match="cap"):
        report.export_report(engine, tmp_path / "report", kind="engine-dev")


def test_cli_errors_are_concise_and_do_not_echo_source(
    engine: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (engine / "summary.json").write_text("private untrusted content")
    assert (
        report.main(
            ["--kind", "engine-dev", "--run", str(engine), "--output", str(tmp_path / "output")]
        )
        == 2
    )
    captured = capsys.readouterr()
    assert "Export refused" in captured.err and "private untrusted content" not in captured.err
    assert "Traceback" not in captured.err


def test_symlink_output_refused(engine: Path, tmp_path: Path) -> None:
    link = tmp_path / "linked"
    try:
        link.symlink_to(engine, target_is_directory=True)
    except (OSError, NotImplementedError) as exc:
        pytest.skip(f"Symlink creation is unavailable: {exc}")
    with pytest.raises(report.ReportError, match="symlink"):
        report.export_report(link, tmp_path / "output", kind="engine-dev")


def test_nested_output_refused(engine: Path) -> None:
    with pytest.raises(report.ReportError, match="outside"):
        report.export_report(engine, engine / "report", kind="engine-dev")


def _recorded_success(case: BenchmarkCase) -> CaseResult:
    """Authored recorded success, not an engine result or geometry claim."""
    plan = case.selection.model_dump(mode="json")
    plan["placements"] = [
        dict(item=item.id, x_cm=100, y_cm=100, rotation=0) for item in case.selection.items
    ]
    check = dict(
        checker_version="authored",
        checked_at="2026-11-28T00:00:00Z",
        input_hash=compute_input_hash(Plan.model_validate(plan), case.room),
        context_hash=context_hash(case.context),
        complete=True,
        passed=True,
        total_cents=case.selection.total_cents(),
        input_issues=[],
        violations=[],
    )
    plan["verification"] = {
        k: check[k]
        for k in (
            "checker_version",
            "checked_at",
            "input_hash",
            "passed",
            "total_cents",
            "violations",
        )
    }
    recovery = dict(
        status="verified",
        elapsed_s=0.1,
        attempts=[
            dict(
                revision_round=0,
                resolved_by="initial",
                result=dict(
                    status="verified",
                    plan=plan,
                    report=check,
                    attempts=1,
                    elapsed_s=0.1,
                    reason="authored",
                ),
            )
        ],
        feedback=dict(
            revision_round=0,
            reason="authored",
            violations=[],
            input_issues=[],
            protected_item_ids=[],
            removable_item_ids=[],
            remaining_time_s=0.9,
            remaining_candidates=1,
        ),
    )
    raw = _error().model_dump(mode="json") | dict(
        case_id=case.id,
        source_group=case.source_group,
        variant=case.variant,
        budget_cents=case.context.budget_cents,
        input_hash=case.input_hash(),
        outcome="verified",
        released=True,
        recheck_passed=True,
        error_type=None,
        recovery=recovery,
        independent_recheck=check,
        resolved_by="initial",
    )
    return CaseResult.model_validate(raw)


def test_paired_changed_plan_bytes_fail_even_if_duplicate_raw_and_summary_agree(
    paired: Path,
    tmp_path: Path,
) -> None:
    pair = PairEvaluation.model_validate_json((paired / "pairs.jsonl").read_bytes())
    row = _recorded_success(_case())
    pair.standard = ModeEvaluation(
        engine=row,
        assessment_state="error",
        assessment_error_type="AuthoredMissingAssessment",
        assessment_elapsed_s=0.1,
    )
    raw = pair.model_dump(mode="json")
    raw["standard"]["engine"]["recovery"]["attempts"][0]["result"]["plan"]["room_revision"] += 1
    changed = PairEvaluation.model_validate(raw)
    (paired / "pairs.jsonl").write_text(changed.model_dump_json() + "\n")
    _write(
        paired / "raw" / pair.case_id / "standard.json",
        changed.standard.engine.model_dump(mode="json"),
    )
    _write(
        paired / "summary.json",
        summarize_pairs([changed])
        | dict(code_unchanged_during_run=True, input_files_unchanged_during_run=True),
    )
    with pytest.raises(report.ReportError, match="plan hash"):
        report.export_report(paired, tmp_path / "report", kind="feng-shui-dev")


def test_export_never_invokes_solver_model_or_network(
    engine: Path,
    paired: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import socket

    from evaluation import benchmark, feng_shui

    def forbidden(*args: object, **kwargs: object) -> None:
        raise AssertionError("export must only use captured artifacts")

    for module in (benchmark, feng_shui):
        monkeypatch.setattr(module, "evaluate_case", forbidden)
        monkeypatch.setattr(module, "verify_plan", forbidden)
    monkeypatch.setattr(benchmark, "solve_with_recovery", forbidden)
    monkeypatch.setattr(feng_shui, "score_feng_shui", forbidden)
    monkeypatch.setattr(socket, "create_connection", forbidden)
    report.export_report(engine, tmp_path / "report-engine", kind="engine-dev")
    report.export_report(paired, tmp_path / "report-paired", kind="feng-shui-dev")


def _save_pair(run: Path, pair: PairEvaluation) -> None:
    (run / "pairs.jsonl").write_text(pair.model_dump_json() + "\n")
    for name in ("standard", "enabled"):
        _write(
            run / "raw" / pair.case_id / (name + ".json"),
            getattr(pair, name).engine.model_dump(mode="json"),
        )
    _write(
        run / "summary.json",
        summarize_pairs([pair])
        | dict(code_unchanged_during_run=True, input_files_unchanged_during_run=True),
    )


@pytest.fixture
def scored_pair(paired: Path) -> tuple[Path, PairEvaluation]:
    """Author recorded reports; never call a solver, scorer or geometry checker."""
    pair = PairEvaluation.model_validate_json((paired / "pairs.jsonl").read_bytes())
    a = _case()
    b = BenchmarkCase(
        a.id,
        a.source_group,
        a.variant,
        a.room,
        a.selection,
        a.context.model_copy(update={"feng_shui": FengShuiConfig()}),
        a.limits,
    )
    for name, case in (("standard", a), ("enabled", b)):
        row = _recorded_success(case)
        check = row.independent_recheck.model_copy(update={"context_hash": context_hash(b.context)})
        assessment = FengShuiReport(
            profile="spatial-bedroom-v1",
            input_hash=check.input_hash,
            context_hash=check.context_hash,
            objective_mode="recheck_only",
            rules=[],
            satisfied=0,
            unsatisfied=0,
            not_assessed=0,
            weighted_penalty=0,
            limitations=["Authored empty-rule fixture; no geometry evaluation."],
        )
        setattr(
            pair,
            name,
            ModeEvaluation(
                engine=row,
                assessment_state="scored",
                scoring_check=check,
                assessment=assessment,
                assessment_elapsed_s=0.1,
            ),
        )
    _save_pair(paired, pair)
    return paired, pair


@pytest.mark.parametrize(
    "change",
    [
        "scoring_context",
        "scoring_total",
        "independent_total",
        "engine_context",
        "independent_version",
        "embedded_version",
    ],
)
def test_claimed_passes_bind_context_and_stable_report_fields(
    scored_pair: tuple[Path, PairEvaluation],
    tmp_path: Path,
    change: str,
) -> None:
    run, pair = scored_pair
    report.export_report(run, tmp_path / "valid-before-tampering", kind="feng-shui-dev")
    mode = pair.enabled
    final = mode.engine.recovery.attempts[-1].result
    if change == "scoring_context":
        mode.scoring_check.context_hash = OTHER_HASH
        mode.assessment.context_hash = OTHER_HASH
    elif change == "scoring_total":
        mode.scoring_check.total_cents += 12345
    elif change == "independent_total":
        mode.engine.independent_recheck.total_cents += 12345
    elif change == "engine_context":
        final.report.context_hash = OTHER_HASH
        mode.engine.independent_recheck.context_hash = OTHER_HASH
    elif change == "independent_version":
        mode.engine.independent_recheck.checker_version = "other-version"
    else:
        final.plan.verification.checker_version = "other-version"
    _save_pair(run, pair)
    output = tmp_path / "tampered"
    with pytest.raises(report.ReportError):
        report.export_report(run, output, kind="feng-shui-dev")
    assert not output.exists()


def test_recheck_timestamp_can_differ_without_changing_stable_evidence(
    scored_pair: tuple[Path, PairEvaluation],
    tmp_path: Path,
) -> None:
    from datetime import UTC, datetime

    run, pair = scored_pair
    pair.enabled.engine.independent_recheck.checked_at = datetime(2026, 11, 29, tzinfo=UTC)
    pair.standard.scoring_check.checked_at = datetime(2026, 11, 29, tzinfo=UTC)
    _save_pair(run, pair)
    report.export_report(run, tmp_path / "report", kind="feng-shui-dev")


def test_failed_stale_recheck_stays_in_release_failure_denominator(
    scored_pair: tuple[Path, PairEvaluation],
    tmp_path: Path,
) -> None:
    run, pair = scored_pair
    mode = pair.enabled
    mode.engine.independent_recheck.context_hash = OTHER_HASH
    mode.engine.recheck_passed = False
    mode.engine.resolved_by = None
    mode.assessment_state = "release_gate_failed"
    mode.scoring_check = None
    mode.assessment = None
    _save_pair(run, pair)
    output = tmp_path / "report"
    report.export_report(run, output, kind="feng-shui-dev")
    summary = json.loads((output / "summary.json").read_text())
    assert summary["enabled"]["engine"]["release_gate_failures"] == 1
    assert summary["enabled"]["engine"]["pass_rate_of_released"] == 0
    assert summary["enabled"]["assessment_states"]["release_gate_failed"] == 1
    assert summary["conditional_penalty_comparison"]["pairs"] == 0


def _save_final_summary(run: Path) -> None:
    from evaluation.final import FinalRequestResult, summarize_final

    metadata = json.loads((run / "run.json").read_text())
    rows = [
        FinalRequestResult.model_validate_json(line)
        for line in (run / "requests.jsonl").read_bytes().splitlines()
    ]
    unchanged = metadata["code_identity_before"] == json.loads(
        (run / "code-identity-after.json").read_text()
    )
    summary = summarize_final(rows)
    summary.update(
        inventory_scope=metadata["inventory_scope"],
        room_cases=len(metadata["source_cases"]),
        unevaluated_language_cases=len(metadata["unevaluated_language_cases"]),
        requested_room_budget_slots=metadata["requested_room_budget_slots"],
        completed_record_slots=len(rows),
        code_unchanged_during_run=unchanged,
        evidence_valid=unchanged and len(rows) == metadata["requested_room_budget_slots"],
    )
    if not summary["evidence_valid"]:
        summary["k1_engine_validity_of_released"] = None
        summary["k2_engine_plan_found_all_slots"] = None
        summary["rate_suppression_reason"] = "Runtime identity or completed-slot count changed."
    _write(run / "summary.json", summary)


def _authored_final_fixture(tmp_path: Path, *, invalid_contract: bool = False) -> tuple[Path, str]:
    from evaluation import freeze
    from evaluation.final import LIMITATIONS, FinalRequestResult
    from evaluation.tests.test_final import prepared

    # Reuse only the authored data/seal builder, never its runner or actual held-out data.
    root, index, contract = prepared.__wrapped__(tmp_path)
    case = next(c for c in index.cases if c.kind == "room")
    if invalid_contract:
        _write(root / case.expected_path, {"legacy": "not an engine expectation contract"})
    digest = freeze.seal(root, index)
    run = tmp_path / "final-captured"
    run.mkdir()
    (run / "frozen-manifest.json").write_bytes((root / freeze.MANIFEST_NAME).read_bytes())
    files = {}
    omitted = []
    for entry in index.cases:
        if entry.partition != "held_out":
            continue
        for path in (entry.input_path, entry.expected_path, entry.provenance_path):
            raw = (root / path).read_bytes()
            target = run / "sealed-artifacts" / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
            files[path] = "sha256:" + hashlib.sha256(raw).hexdigest()
        if entry.kind != "room":
            omitted.append(
                dict(id=entry.id, kind=entry.kind, reason="Engine does not execute language.")
            )
    identity = dict(
        source_hashes={"authored.py": HASH},
        python="authored",
        packages={"pydantic": "authored", "ortools": "authored"},
        git_head="authored",
    )
    _write(
        run / "run.json",
        dict(
            runner_version="final-engine-1",
            started_at="authored-only",
            scope="held_out_frozen_engine_rooms_only_partial",
            inventory_scope=index.scope,
            manifest_sha256=digest,
            final_evaluation_request="authored captured-fixture request only",
            limits=LIMITS.model_dump(mode="json"),
            code_identity_before=identity,
            frozen_artifacts=files,
            requested_room_budget_slots=3,
            unevaluated_language_cases=omitted,
            source_cases=[case.model_dump(mode="json")],
            limitations=LIMITATIONS,
        ),
    )
    _write(run / "code-identity-after.json", identity)
    room = freeze.RoomInput.model_validate_json((root / case.input_path).read_bytes()).room
    rows = []
    for request in contract.requests:
        rid = f"{case.id}__{request.budget_cents}"
        engine = None
        if not invalid_contract:
            benchmark = BenchmarkCase(
                rid,
                case.source_group,
                "frozen_unmodified",
                room,
                request.selection,
                request.context,
                LIMITS,
            )
            engine = _error(request.budget_cents).model_copy(
                update=dict(
                    case_id=rid,
                    source_group=case.source_group,
                    variant="frozen_unmodified",
                    input_hash=benchmark.input_hash(),
                )
            )
            _write(
                run / "engine-inputs" / (rid + ".json"),
                dict(
                    room=room.model_dump(mode="json"),
                    selection=request.selection.model_dump(mode="json"),
                    context=request.context.model_dump(mode="json"),
                    limits=LIMITS.model_dump(mode="json"),
                    input_hash=benchmark.input_hash(),
                ),
            )
            _write(run / "raw-results" / (rid + ".json"), engine.model_dump(mode="json"))
        rows.append(
            FinalRequestResult(
                case_id=case.id,
                request_id=rid,
                source_group=case.source_group,
                origin=case.origin,
                budget_cents=request.budget_cents,
                state="invalid_frozen_case" if invalid_contract else "evaluated",
                frozen_artifacts={
                    p: files[p] for p in (case.input_path, case.expected_path, case.provenance_path)
                },
                engine=engine,
                acceptable_outcomes=None if invalid_contract else request.acceptable_outcomes,
                expectation_matches=None if invalid_contract else False,
                error_type="ValidationError" if invalid_contract else None,
                measured_elapsed_s=0.1,
            )
        )
    (run / "requests.jsonl").write_text("".join(r.model_dump_json() + "\n" for r in rows))
    _save_final_summary(run)
    return run, digest


@pytest.fixture
def final_artifacts(tmp_path: Path) -> tuple[Path, str]:
    return _authored_final_fixture(tmp_path)


def _export_final(run: Path, output: Path, digest: str) -> dict[str, str]:
    return report.export_report(
        run,
        output,
        kind="final-engine",
        expected_sha256=digest,
        final_evaluation_request="authored unit-test final export only",
    )


@pytest.mark.parametrize(
    "authorization,digest", [(None, HASH), ("  ", HASH), ("authored", None), ("authored", "bad")]
)
def test_final_authorization_and_digest_gate_precede_reads(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    authorization: str | None,
    digest: str | None,
) -> None:
    def forbidden(*args: object, **kwargs: object) -> bytes:
        pytest.fail("no artifact read permitted before final gates")

    monkeypatch.setattr(report._Capture, "read", forbidden)
    with pytest.raises(report.ReportError):
        report.export_report(
            tmp_path / "unread",
            tmp_path / "output",
            kind="final-engine",
            expected_sha256=digest,
            final_evaluation_request=authorization,
        )


def test_final_repeatable_zero_release_and_language_omissions(
    final_artifacts: tuple[Path, str],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    run, digest = final_artifacts
    original_read = report._Capture.read

    def captured_only(self: report._Capture, name: str) -> bytes:
        assert self.root == run and self.root.name == "final-captured"
        return original_read(self, name)

    monkeypatch.setattr(report._Capture, "read", captured_only)
    a, b = tmp_path / "report-a", tmp_path / "report-b"
    assert _export_final(run, a, digest) == _export_final(run, b, digest)
    assert {p.name: p.read_bytes() for p in a.iterdir()} == {
        p.name: p.read_bytes() for p in b.iterdir()
    }
    summary = json.loads((a / "summary.json").read_text())
    assert summary["room_budget_slots"] == summary["engine_error_slots"] == 3
    assert summary["k1_engine_validity_of_released"] is None
    assert summary["k2_engine_plan_found_all_slots"] == 0
    assert summary["unevaluated_language_cases"] == 1
    page = (a / "report.html").read_text()
    assert "RoomCraft final engine evaluation report" in page
    assert "Recorded development observations" not in page
    assert "Wish/edit cases remain unevaluated" in page and "undefined rate" in page


@pytest.mark.parametrize(
    "change",
    [
        "wrong_digest",
        "run_digest",
        "frozen_bytes",
        "sealed_bytes",
        "count",
        "summary",
        "missing",
        "duplicate",
        "source",
        "raw",
        "input",
        "language",
    ],
)
def test_final_invalid_or_tampered_artifacts_refused(
    final_artifacts: tuple[Path, str],
    tmp_path: Path,
    change: str,
) -> None:
    run, digest = final_artifacts
    metadata = json.loads((run / "run.json").read_text())
    rows = [json.loads(line) for line in (run / "requests.jsonl").read_text().splitlines()]
    if change == "wrong_digest":
        digest = OTHER_HASH
    elif change == "run_digest":
        metadata["manifest_sha256"] = OTHER_HASH
    elif change == "frozen_bytes":
        (run / "frozen-manifest.json").write_bytes(
            (run / "frozen-manifest.json").read_bytes() + b" "
        )
    elif change == "sealed_bytes":
        path = run / "sealed-artifacts" / metadata["source_cases"][0]["expected_path"]
        path.write_bytes(path.read_bytes() + b" ")
    elif change == "count":
        metadata["requested_room_budget_slots"] = 2
    elif change == "language":
        metadata["unevaluated_language_cases"] = []
    elif change == "missing":
        rows.pop()
    elif change == "duplicate":
        rows[-1] = rows[0]
    elif change == "source":
        rows[0]["source_group"] = "altered-source"
    elif change == "raw":
        path = run / "raw-results" / (rows[0]["request_id"] + ".json")
        raw = json.loads(path.read_text())
        raw["elapsed_s"] += 1
        _write(path, raw)
    elif change == "input":
        path = run / "engine-inputs" / (rows[0]["request_id"] + ".json")
        raw = json.loads(path.read_text())
        raw["context"]["budget_cents"] += 1
        _write(path, raw)
    else:
        summary = json.loads((run / "summary.json").read_text())
        summary["released_plans"] += 1
        _write(run / "summary.json", summary)
    _write(run / "run.json", metadata)
    (run / "requests.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    output = tmp_path / "report"
    with pytest.raises(report.ReportError):
        _export_final(run, output, digest)
    assert not output.exists()


def test_final_invalid_frozen_slots_are_retained(tmp_path: Path) -> None:
    run, digest = _authored_final_fixture(tmp_path, invalid_contract=True)
    output = tmp_path / "report"
    _export_final(run, output, digest)
    summary = json.loads((output / "summary.json").read_text())
    assert summary["not_evaluated_or_error_slots"] == 3
    assert summary["evaluated_slots"] == 0
    assert summary["outcomes_all_slots"] == {"invalid_frozen_case": 3}


def test_final_changed_runtime_suppresses_rates_and_bars(
    final_artifacts: tuple[Path, str],
    tmp_path: Path,
) -> None:
    run, digest = final_artifacts
    identity = json.loads((run / "code-identity-after.json").read_text())
    identity["source_hashes"]["authored.py"] = OTHER_HASH
    _write(run / "code-identity-after.json", identity)
    _save_final_summary(run)
    output = tmp_path / "report"
    _export_final(run, output, digest)
    summary = json.loads((output / "summary.json").read_text())
    assert (
        summary["k1_engine_validity_of_released"]
        is summary["k2_engine_plan_found_all_slots"]
        is None
    )
    page = (output / "report.html").read_text()
    assert "POSITIVE RESULTS UNUSABLE" in page and "<meter" not in page


@pytest.mark.parametrize("change", ["context", "total", "outer_error"])
def test_final_passes_bind_recorded_room_context_and_recheck_totals(
    final_artifacts: tuple[Path, str],
    tmp_path: Path,
    change: str,
) -> None:
    from evaluation.final import FinalRequestResult

    run, digest = final_artifacts
    rows = [
        FinalRequestResult.model_validate_json(line)
        for line in (run / "requests.jsonl").read_bytes().splitlines()
    ]
    row = rows[0]
    data = json.loads((run / "engine-inputs" / (row.request_id + ".json")).read_text())
    case = BenchmarkCase(
        row.request_id,
        row.source_group,
        "frozen_unmodified",
        Room.model_validate(data["room"]),
        Plan.model_validate(data["selection"]),
        VerificationContext.model_validate(data["context"]),
        LIMITS,
    )
    row.engine = _recorded_success(case)
    row.expectation_matches = True

    def save() -> None:
        (run / "requests.jsonl").write_text("".join(r.model_dump_json() + "\n" for r in rows))
        _write(run / "raw-results" / (row.request_id + ".json"), row.engine.model_dump(mode="json"))
        _save_final_summary(run)

    save()
    before = tmp_path / "valid-recorded-success"
    _export_final(run, before, digest)
    assert (
        json.loads((before / "summary.json").read_text())["k2_engine_plan_found_all_slots"] == 1 / 3
    )
    if change == "total":
        row.engine.independent_recheck.total_cents += 1
    else:
        row.engine.recovery.attempts[-1].result.report.context_hash = OTHER_HASH
        row.engine.independent_recheck.context_hash = OTHER_HASH
    if change == "outer_error":
        row.state = "evaluation_error"
        row.error_type = "RuntimeError"
        row.expectation_matches = None
    save()
    output = tmp_path / "after-change"
    if change == "outer_error":
        _export_final(run, output, digest)
        summary = json.loads((output / "summary.json").read_text())
        assert summary["not_evaluated_or_error_slots"] == 1
        assert summary["release_gate_or_evidence_failures"] == 1
        assert summary["independently_valid_released_plans"] == 0
    else:
        with pytest.raises(report.ReportError):
            _export_final(run, output, digest)
        assert not output.exists()
