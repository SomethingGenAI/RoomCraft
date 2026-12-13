"""Authored catalogue/provider/CLIP fixtures; actual quote, solver and independent checker."""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import Literal

import pytest

from api.tests.catalogue_fixtures import NOW, approve_record
from evaluation import baseline
from evaluation import k4_pairing as k4
from evaluation.baseline_contract import BaselineCase, render_prompt
from evaluation.baseline_provider import GenerationCall, GenerationFailure
from evaluation.style_clip import ClipSpace, ClipVector
from evaluation.tests.test_alternatives_evaluation import _catalogue, _target
from roomcraft_api.catalogue import validate_catalogue
from roomcraft_schema import OwnedItem, OwnedRef, Placement, SolveLimits, SolveResult
from roomcraft_solver.checker import verify_plan
from roomcraft_solver.placement import solve_layout


class AuthoredFinalCase(BaselineCase):
    partition: Literal["held_out"]


class AuthoredFinalRegistry(k4.K4DevelopmentRegistry):
    version: Literal["authored-final-fixture-1"] = "authored-final-fixture-1"
    partition: Literal["held_out"]


class AuthoredFinalResult(baseline.BaselineResult):
    case: AuthoredFinalCase


class AuthoredFinalStylePair(k4.StylePair):
    partition: Literal["held_out"]


@dataclass
class Study:
    directory: Path
    registry_path: Path
    case: BaselineCase
    registry: k4.K4DevelopmentRegistry
    calls: list[str]
    response: dict

    def save(self) -> None:
        (self.directory / "case.json").write_text(self.case.model_dump_json(indent=2))
        self.registry_path.write_text(self.registry.model_dump_json(indent=2))

    def generate(self, name: str = "baseline") -> tuple[Path, dict]:
        self.save()
        output = self.directory / name
        result = baseline.run_registered(self.registry_path, output)
        return output, result

    def join(self, run: Path, digest: str) -> Path:
        captured = k4.capture_study(self.registry_path)
        solved = solve_layout(
            self.case.room,
            self.case.initial_selection,
            self.case.context,
            self.registry.presentation_limits,
        )
        code_plan = solved.plan or self.case.initial_selection
        entries = []
        for entry in self.registry.entries:
            if entry.id not in captured.cases:
                continue
            evidence = k4.RoomcraftEvidence(
                input_sha256=captured.input_hash(entry.id),
                purpose="authored_smoke",
                provenance="Authored selection, no B agent or actual human review.",
                plan=code_plan,
                context=self.case.context,
                report=verify_plan(self.case.room, code_plan, self.case.context),
                model="synthetic-test",
                model_revision="fixture",
            )
            filename = f"roomcraft-{entry.id}.json"
            raw = evidence.model_dump_json(indent=2).encode()
            (self.directory / filename).write_bytes(raw)
            entries.append(
                k4.JoinedPair(
                    id=entry.id,
                    baseline_manifest=k4.EvidenceFile(
                        path=(run / "manifest.json").relative_to(self.directory).as_posix(),
                        sha256=digest,
                    ),
                    roomcraft=k4.EvidenceFile(path=filename, sha256=k4.sha256(raw)),
                )
            )
        join = k4.EvidenceJoin(
            registry_sha256=k4.sha256(self.registry_path.read_bytes()), entries=entries
        )
        path = self.directory / "join.json"
        path.write_text(join.model_dump_json(indent=2))
        return path

    def pair(self, join: Path, name: str = "pairs") -> tuple[Path, dict, dict]:
        output = self.directory / name
        result = k4.run_pairing(self.registry_path, join, output, self.directory / "model")
        row = json.loads((output / "grades/first.json").read_text())
        return output, result, row


@pytest.fixture
def study(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Study:
    cat = _catalogue(1)
    target, vectors = _target(cat)
    target.context.required_item_ids.append("kept")
    case = BaselineCase(
        id="multi_option",
        source_group="authored-k4-dev",
        room=target.room,
        initial_selection=target.source.model_copy(
            deep=True, update={"placements": [], "verification": None}
        ),
        context=target.context,
        allowed_products={"target": ["test_product", "cheap_0"], "kept": ["test_product"]},
        wish_text="An authored cozy white room with an affordable cabinet.",
        catalogue_text={p.id: p.title for p in cat.products},
    )
    registry = k4.K4DevelopmentRegistry(
        partition="dev",
        purpose="authored_smoke",
        provenance="Invented products, approvals and provider/vector doubles.",
        catalogue_path="catalogue.json",
        as_of=NOW,
        ranking_space=vectors.space,
        presentation_limits=target.limits.solve,
        entries=[
            k4.RegisteredPair(
                id="first",
                case_path="case.json",
                case_id=case.id,
                source_group=case.source_group,
                trial=1,
                style_text="A cozy white room.",
                language="en",
                style_provenance="Authored before output, not a translation or human label.",
            )
        ],
    )
    calls = []
    response = {
        "status": "plan",
        "items": [
            {"id": "target", "product_id": "cheap_0"},
            {"id": "kept", "product_id": "test_product"},
        ],
        # Deliberate RAW geometry failure; the presentation solver may place this exact choice.
        "placements": [
            {"item": "target", "x_cm": 400, "y_cm": 100, "rotation": 0},
            target.context.pinned_placements[0].model_dump(mode="json"),
        ],
    }

    class Provider:
        model = "synthetic-test"

        def __init__(self, *_: object) -> None:
            pass

        def __enter__(self) -> Provider:
            return self

        def __exit__(self, *_: object) -> None:
            pass

        def generate(self, prompt: str) -> GenerationCall:
            calls.append(prompt)
            raw = json.dumps(response)
            return GenerationCall(
                outcome="ok",
                prompt_sha256=k4.sha256(prompt.encode()),
                generation_attempted=True,
                elapsed_s=0.01,
                raw_text=raw,
                raw_candidates=[{"finish_reason": "STOP", "parts": [{"text": raw}]}],
                finish_reason="STOP",
                response_model_version="synthetic-test",
            )

    class Clip:
        space = ClipSpace(
            repository="fixture/clip",
            revision="a" * 40,
            bundle_hash=k4.sha256(b"authored-weights"),
            runtime={"scope": "authored vectors, not model inference"},
        )

        def __init__(self, *_: object) -> None:
            pass

        def text(self, value: str) -> ClipVector:
            return ClipVector(
                space=self.space,
                kind="text",
                source_hash=k4.sha256(value.encode()),
                values=[1.0] + [0.0] * 511,
            )

        def image(self, path: Path, expected: str) -> ClipVector:
            raw = path.read_bytes()
            if k4.sha256(raw) != expected:
                raise ValueError("changed authored image")
            return ClipVector(
                space=self.space,
                kind="image",
                source_hash=expected,
                values=[-1.0 if raw == b"cheap_0" else 1.0] + [0.0] * 511,
            )

    monkeypatch.setattr(baseline, "GeminiBaseline", Provider)
    monkeypatch.setattr(baseline, "get_settings", lambda: SimpleNamespace())
    monkeypatch.setattr(k4, "LocalClip", Clip)
    monkeypatch.setattr(k4, "image_path", lambda pid, _: tmp_path / f"{pid}.image")
    for p in cat.products:
        (tmp_path / f"{p.id}.image").write_bytes(p.id.encode())
    (tmp_path / "catalogue.json").write_text(cat.model_dump_json(indent=2))
    result = Study(tmp_path, tmp_path / "registry.json", case, registry, calls, response)
    result.save()
    return result


def test_registered_solved_input_is_rejected_before_provider_construction(
    study: Study, monkeypatch: pytest.MonkeyPatch
) -> None:
    solved = solve_layout(
        study.case.room,
        study.case.initial_selection,
        study.case.context,
        SolveLimits(time_limit_s=5, max_candidates=40),
    )
    assert solved.status == "verified"
    study.case.initial_selection = solved.plan

    def forbidden(*_: object) -> None:
        pytest.fail("the baseline must reject the solved input before constructing a provider")

    monkeypatch.setattr(baseline, "GeminiBaseline", forbidden)
    with pytest.raises(ValueError, match="unsolved initial"):
        study.generate()
    assert not study.calls and not (study.directory / "baseline").exists()


def test_registered_cli_keeps_a_valid_reply_but_flags_unconfirmed_usage(
    study: Study, monkeypatch: pytest.MonkeyPatch
) -> None:
    provider = baseline.GeminiBaseline

    class UnconfirmedUsage(provider):
        def generate(self, prompt: str) -> GenerationCall:
            call = super().generate(prompt)
            call.error_code = "USAGE_UNCONFIRMED"
            return call

    study.response["placements"][0]["x_cm"] = 100
    study.save()
    monkeypatch.setattr(baseline, "GeminiBaseline", UnconfirmedUsage)
    output = study.directory / "unconfirmed"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "baseline",
            "run-registered-dev",
            "--registry",
            str(study.registry_path),
            "--output",
            str(output),
        ],
    )
    assert baseline.main() == 1
    record = json.loads((output / "results/first.json").read_bytes())
    assert record["grade"]["outcome"] == "valid"
    assert record["call"]["error_code"] == "USAGE_UNCONFIRMED"


def test_registered_inputs_bind_raw_failure_to_valid_exact_presentations_and_clip(
    study: Study,
) -> None:
    run, baseline_result = study.generate()
    raw_bytes = (run / "raw/first.json").read_bytes()
    assert study.calls == [render_prompt(study.case)]
    assert baseline_result["summary"]["valid_plans"] == 0
    record = json.loads((run / "results/first.json").read_text())
    assert record["grade"]["outcome"] == "invalid"
    assert record["grade"]["candidate"]["placements"][0]["x_cm"] == 400
    join = study.join(run, baseline_result["run_sha256"])
    output, result, row = study.pair(join)
    assert result["summary"]["evidence_valid"]
    assert result["summary"]["baseline_raw_valid"] == 0
    assert row["arms"]["llm_only"]["raw_regrade"]["outcome"] == "invalid"
    assert row["presentation_ready"] and result["summary"]["presentation_ready_pairs"] == 1
    assert row["arms"]["llm_only"]["bound_selection"]["items"][0]["product_id"] == "cheap_0"
    assert row["arms"]["roomcraft"]["bound_selection"]["items"][0]["product_id"] == "test_product"
    assert result["summary"]["style"]["scored_pairs"] == 1
    assert result["summary"]["style"]["mean_paired_delta_scored_pairs"] == 1
    assert result["summary"]["human_ratings"] is None
    assert (run / "raw/first.json").read_bytes() == raw_bytes
    exported = json.loads((output / "presentations/first.json").read_text())
    assert set(exported["layouts"]) == {"A", "B"}
    assert "llm_only" not in json.dumps(exported) and "roomcraft" not in json.dumps(exported)
    for arm in row["arms"].values():
        assert arm["presentation"]["independent_report"]["passed"]
        assert arm["presentation"]["result"]["plan"]["items"] == arm["bound_selection"]["items"]
        assert (
            arm["presentation"]["result"]["plan"]["preferences"]
            == arm["bound_selection"]["preferences"]
        )
    pair = json.loads((output / "pairs/first.json").read_text())
    bindings = json.loads((output / "bindings/first.json").read_text())
    assert pair["llm_only_evidence"] == k4.sha256(k4._encoded(bindings["llm_only"]))
    assert len(study.calls) == 1  # Offline pairing never invoked provider.


@pytest.mark.parametrize(
    "mutation", ["context", "wish", "pool", "trial", "manifest", "raw", "roomcraft_bytes"]
)
def test_wrong_or_tampered_source_evidence_cannot_join(study: Study, mutation: str) -> None:
    run, result = study.generate()
    join = study.join(run, result["run_sha256"])
    if mutation in {"context", "wish", "pool", "trial"}:
        data = json.loads((run / "results/first.json").read_text())
        if mutation == "context":
            data["case"]["context"]["budget_cents"] += 100
        elif mutation == "wish":
            data["case"]["wish_text"] = "different wish"
        elif mutation == "pool":
            data["case"]["allowed_products"]["target"] = ["test_product"]
        else:
            data["trial"] = 2
        (run / "results/first.json").write_text(json.dumps(data))
        # Even a newly accepted byte manifest cannot make unequal experiment inputs match.
        _rehash_run_and_join(run, join)
    elif mutation == "manifest":
        (run / "manifest.json").write_bytes((run / "manifest.json").read_bytes() + b" ")
    elif mutation == "raw":
        (run / "raw/first.json").write_bytes(b"{}")
    else:
        (study.directory / "roomcraft-first.json").write_bytes(b"{}")
    _, result, row = study.pair(join)
    assert not row["presentation_ready"]
    assert result["summary"]["style"]["failed_pairs"] == 1
    assert result["summary"]["style"]["higher_mean_all_requested"] is None


def _rehash_run_and_join(run: Path, join: Path) -> None:
    manifest = json.loads((run / "manifest.json").read_text())
    manifest["files"] = {p: k4.sha256((run / p).read_bytes()) for p in manifest["files"]}
    (run / "manifest.json").write_bytes(k4._encoded(manifest))
    data = json.loads(join.read_text())
    for entry in data["entries"]:
        entry["baseline_manifest"]["sha256"] = k4.sha256((run / "manifest.json").read_bytes())
    join.write_text(json.dumps(data))


@pytest.mark.parametrize(
    "kind",
    ["missing", "malformed", "no_plan", "unknown_product", "missing_required", "pinned_swap"],
)
def test_missing_or_invalid_baseline_selection_is_not_rescued(study: Study, kind: str) -> None:
    if kind == "no_plan":
        study.response.update(status="no_plan", items=[], placements=[])
    elif kind == "malformed":
        study.response["unexpected_field"] = True
    elif kind == "unknown_product":
        study.response["items"][0]["product_id"] = "invented"
    elif kind == "missing_required":
        study.response["items"] = study.response["items"][1:]
        study.response["placements"] = study.response["placements"][1:]
    elif kind == "pinned_swap":
        study.case.allowed_products["kept"].append("cheap_0")
        study.response["items"][1]["product_id"] = "cheap_0"
    run, result = study.generate()
    join = study.join(run, result["run_sha256"])
    if kind == "missing":
        data = json.loads(join.read_text())
        data["entries"][0]["baseline_manifest"] = None
        join.write_text(json.dumps(data))
    output, result, row = study.pair(join)
    assert result["summary"]["registered_trials"] == 1
    assert not row["presentation_ready"]
    assert row["arms"]["llm_only"]["presentation"]["state"] == "not_attempted"
    assert result["summary"]["style"]["failed_pairs"] == 1
    assert not (output / "presentations/first.json").exists()


@pytest.mark.parametrize(
    "tamper", ["budget", "context", "price", "input_hash", "report", "purpose"]
)
def test_roomcraft_evidence_cannot_self_authorize_changed_facts(study: Study, tamper: str) -> None:
    run, result = study.generate()
    join = study.join(run, result["run_sha256"])
    path = study.directory / "roomcraft-first.json"
    data = json.loads(path.read_text())
    if tamper == "budget":
        data["plan"]["budget_cents"] += 100
    elif tamper == "context":
        data["context"]["required_item_ids"] = []
    elif tamper == "price":
        data["plan"]["items"][0]["snapshot"]["price_cents"] = 1
    elif tamper == "input_hash":
        data["input_sha256"] = k4.sha256(b"other")
    elif tamper == "purpose":
        data["purpose"] = "provided_evidence"
    else:
        data["report"]["context_hash"] = k4.sha256(b"other")
    path.write_text(json.dumps(data))
    bindings = json.loads(join.read_text())
    bindings["entries"][0]["roomcraft"]["sha256"] = k4.sha256(path.read_bytes())
    join.write_text(json.dumps(bindings))
    _, result, row = study.pair(join)
    assert row["arms"]["roomcraft"]["state"] == "binding_failed"
    assert result["summary"]["presentation_ready_pairs"] == 0


def test_missing_case_and_trial_rows_stay_in_all_denominators(study: Study) -> None:
    study.registry.entries.append(
        study.registry.entries[0].model_copy(update={"id": "missing", "case_path": "missing.json"})
    )
    run, result = study.generate()
    assert result["summary"]["registered_trials"] == 2
    assert result["summary"]["invalid_registered_inputs"] == 1
    assert len(study.calls) == 1
    join = study.join(run, result["run_sha256"])
    _, result, _ = study.pair(join)
    assert result["summary"]["registered_trials"] == 2
    assert result["summary"]["presentation_ready_pairs"] == 1
    assert result["summary"]["style"]["scored_pairs"] == 1
    assert result["summary"]["style"]["failed_pairs"] == 1
    assert result["summary"]["style"]["higher_mean_all_requested"] is None


def test_same_case_trials_counterbalance_without_changing_inputs(study: Study) -> None:
    study.registry.entries.append(
        study.registry.entries[0].model_copy(update={"id": "second", "trial": 2})
    )
    run, result = study.generate()
    assert len(study.calls) == 2 and study.calls[0] == study.calls[1]
    join = study.join(run, result["run_sha256"])
    output, result, _ = study.pair(join)
    assert result["summary"]["known_distinct_cases"] == 1
    first = json.loads((output / "private-mapping/first.json").read_text())
    second = json.loads((output / "private-mapping/second.json").read_text())
    assert first == {"A": "roomcraft", "B": "llm_only"}
    assert second == {"A": "llm_only", "B": "roomcraft"}


def test_differing_pool_access_is_rejected_before_provider(study: Study) -> None:
    path = study.directory / "catalogue.json"
    catalogue = k4.CatalogueFile.model_validate_json(path.read_text())
    catalogue.products[1].access_sides = ["back"]
    approve_record(catalogue.products[1])
    validated = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    study.case.context.catalogue_snapshot = validated.snapshot_id
    study.case.initial_selection.catalogue_snapshot = validated.snapshot_id
    study.case.context.products = {
        a.product_id: a.snapshot for a in validated.assessments if a.eligible
    }
    study.case.context.delivery = validated.delivery
    path.write_text(catalogue.model_dump_json(indent=2))
    run, result = study.generate()
    assert not study.calls
    assert result["summary"]["invalid_registered_inputs"] == 1
    row = json.loads((run / "outcomes/first.json").read_text())
    assert row["error_code"] == "UNSUPPORTED_DIFFERING_PRODUCT_ACCESS_SIDES"


@pytest.mark.parametrize("state", ["timeout", "search_limit", "infeasible", "error"])
def test_presentation_failure_does_not_erase_raw_or_style_results(
    study: Study, monkeypatch: pytest.MonkeyPatch, state: str
) -> None:
    run, result = study.generate()
    join = study.join(run, result["run_sha256"])

    def fail(*_: object) -> SolveResult:
        return SolveResult(status=state, attempts=0, elapsed_s=0, reason="Authored failure")

    monkeypatch.setattr(k4, "solve_layout", fail)
    output, result, row = study.pair(join)
    assert row["arms"]["llm_only"]["raw_regrade"]["outcome"] == "invalid"
    assert result["summary"]["presentation_ready_pairs"] == 0
    assert result["summary"]["style"]["scored_pairs"] == 1
    assert not (output / "presentations/first.json").exists()


@pytest.mark.parametrize("change", ["context", "selection", "report", "geometry"])
def test_bad_presentation_cannot_export(
    study: Study, monkeypatch: pytest.MonkeyPatch, change: str
) -> None:
    run, result = study.generate()
    join = study.join(run, result["run_sha256"])
    solve = k4.solve_layout

    def altered(*args: object) -> SolveResult:
        result = solve(*args)
        assert result.status == "verified"
        if change == "context":
            args[2].budget_cents += 100
        elif change == "selection":
            result.plan.items[0].priority = 9
        elif change == "report":
            result.report.context_hash = k4.sha256(b"wrong")
        else:
            result.plan.placements[0].x_cm = 999
        return result

    monkeypatch.setattr(k4, "solve_layout", altered)
    output, _, row = study.pair(join)
    assert not row["presentation_ready"]
    assert all(a["presentation"]["state"] == "audit_failed" for a in row["arms"].values())
    assert not (output / "presentations/first.json").exists()


def test_missing_image_fails_style_but_keeps_verified_presentations(study: Study) -> None:
    run, result = study.generate()
    join = study.join(run, result["run_sha256"])
    (study.directory / "cheap_0.image").unlink()
    output, result, row = study.pair(join)
    assert row["presentation_ready"] and (output / "presentations/first.json").exists()
    assert result["summary"]["style"]["failed_pairs"] == 1
    assert result["summary"]["style"]["higher_mean_all_requested"] is None


def test_provider_setup_failure_keeps_every_registered_slot(
    study: Study, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail(*_: object) -> None:
        raise GenerationFailure("PROVIDER_UNAVAILABLE")

    monkeypatch.setattr(baseline, "GeminiBaseline", fail)
    run, result = study.generate()
    assert not study.calls
    assert result["summary"]["registered_outcomes"] == {"not_attempted": 1}
    join = study.join(run, result["run_sha256"])
    _, result, row = study.pair(join)
    assert row["arms"]["llm_only"]["state"] == "not_attempted"
    assert result["summary"]["baseline_raw_checked"] == 0


def test_registration_paths_and_output_are_strict(study: Study) -> None:
    data = study.registry.model_dump(mode="json")
    data["entries"][0]["case_path"] = "../secret.json"
    with pytest.raises(ValueError):
        k4.K4DevelopmentRegistry.model_validate(data)
    data = study.registry.model_dump(mode="json")
    data["partition"] = "held_out"
    with pytest.raises(ValueError):
        k4.K4DevelopmentRegistry.model_validate(data)
    run, _ = study.generate()
    with pytest.raises(ValueError):
        baseline.run_registered(study.registry_path, run)


def test_optional_omission_keeps_exact_sets_in_both_presentations(study: Study) -> None:
    study.case.initial_selection.verification = None
    optional = study.case.initial_selection.items[0].model_copy(
        deep=True, update={"id": "optional", "role": "optional", "priority": 3}
    )
    study.case.initial_selection.items.append(optional)
    study.case.allowed_products["optional"] = ["test_product", "cheap_0"]
    study.case.context.access_sides["optional"] = ["front"]
    from roomcraft_solver.costing import quote_delivery

    study.case.initial_selection.delivery = quote_delivery(
        study.case.initial_selection, study.case.context
    )
    run, result = study.generate()
    join = study.join(run, result["run_sha256"])
    _, _, row = study.pair(join)
    chosen = row["arms"]["llm_only"]["bound_selection"]["items"]
    assert [i["id"] for i in chosen] == ["target", "kept"]
    assert row["arms"]["llm_only"]["presentation"]["result"]["plan"]["items"] == chosen
    assert len(row["arms"]["roomcraft"]["bound_selection"]["items"]) == 3


def test_omitted_owned_item_is_not_restored_for_presentation(study: Study) -> None:
    study.case.initial_selection.verification = None
    study.case.room.owned_items.append(
        OwnedItem(
            id="owned",
            label="Authored owned block",
            w_cm=20,
            d_cm=20,
            height_cm=30,
            mode="fixed",
            placement=Placement(x_cm=270, y_cm=270, rotation=0),
        )
    )
    study.case.initial_selection.items.append(
        OwnedRef(id="owned", source="owned", owned_item_id="owned")
    )
    study.case.context.access_sides["owned"] = ["front"]
    run, result = study.generate()
    join = study.join(run, result["run_sha256"])
    _, result, row = study.pair(join)
    arm = row["arms"]["llm_only"]
    assert arm["raw_regrade"]["outcome"] == "invalid"
    assert arm["state"] == "binding_failed"
    assert arm["presentation"]["state"] == "not_attempted"
    assert result["summary"]["baseline_raw_outcomes"] == {"invalid": 1}


def test_case_bytes_and_all_prompts_captured_before_generation(
    study: Study, monkeypatch: pytest.MonkeyPatch
) -> None:
    study.registry.entries.append(
        study.registry.entries[0].model_copy(update={"id": "second", "trial": 2})
    )
    study.save()
    original = (study.directory / "case.json").read_bytes()
    provider_class = baseline.GeminiBaseline
    generate = provider_class.generate

    def changed_input(self: object, prompt: str) -> GenerationCall:
        assert (study.directory / "baseline/prompts/second.txt").exists()
        (study.directory / "case.json").write_text("changed after capture")
        return generate(self, prompt)

    checker = baseline.grade_call

    def raw_saved_first(case: BaselineCase, call: GenerationCall) -> object:
        raw_files = list((study.directory / "baseline/raw").glob("*.json"))
        assert raw_files
        assert any(json.loads(p.read_text())["raw_text"] == call.raw_text for p in raw_files)
        return checker(case, call)

    def forbidden(*_: object) -> None:
        pytest.fail("registered baseline must not call solver or recovery")

    monkeypatch.setattr(provider_class, "generate", changed_input)
    monkeypatch.setattr(baseline, "grade_call", raw_saved_first)
    monkeypatch.setattr(baseline, "evaluate_case", forbidden)
    monkeypatch.setattr(k4, "solve_layout", forbidden)
    result = baseline.run_registered(study.registry_path, study.directory / "baseline")
    assert result["summary"]["registered_trials"] == 2
    for key in ("first", "second"):
        assert (study.directory / f"baseline/inputs/cases/{key}.json").read_bytes() == original
    assert len(study.calls) == 2 and study.calls[0] == study.calls[1]


def test_unexpected_provider_error_stops_calls_but_keeps_remaining_slots(
    study: Study, monkeypatch: pytest.MonkeyPatch
) -> None:
    study.registry.entries.append(
        study.registry.entries[0].model_copy(update={"id": "second", "trial": 2})
    )
    attempts = []

    def broken(self: object, prompt: str) -> GenerationCall:
        attempts.append(prompt)
        raise RuntimeError("private failure detail")

    monkeypatch.setattr(baseline.GeminiBaseline, "generate", broken)
    output, result = study.generate()
    assert len(attempts) == 1
    assert result["summary"]["registered_outcomes"] == {
        "provider_execution_error": 1,
        "not_attempted": 1,
    }
    assert result["summary"]["unknown_provider_call_outcomes"] == 1
    assert "private failure detail" not in (output / "outcomes/first.json").read_text()
    assert not (output / "raw/first.json").exists()  # No invented call record.
    assert (output / "raw/second.json").exists()


def test_visible_provider_parts_must_match_claimed_raw_text(study: Study) -> None:
    run, result = study.generate()
    join = study.join(run, result["run_sha256"])
    record = json.loads((run / "results/first.json").read_text())
    record["call"]["raw_candidates"][0]["parts"][0]["text"] = "different visible output"
    (run / "results/first.json").write_text(json.dumps(record))
    (run / "raw/first.json").write_text(json.dumps(record["call"]))
    _rehash_run_and_join(run, join)
    _, _, row = study.pair(join)
    assert row["arms"]["llm_only"]["state"] == "binding_failed"
    assert not row["presentation_ready"]


def test_runtime_change_invalidates_counts_and_removes_exports(
    study: Study, monkeypatch: pytest.MonkeyPatch
) -> None:
    run, result = study.generate()
    join = study.join(run, result["run_sha256"])
    before = k4.code_identity()
    identities = iter([before, before, {**before, "runtime_changed": True}])
    monkeypatch.setattr(k4, "code_identity", lambda: next(identities))
    output, result, _ = study.pair(join)
    assert not result["summary"]["evidence_valid"]
    assert result["summary"]["presentation_ready_pairs"] is None
    assert result["summary"]["style"]["higher_mean_all_requested"] is None
    assert not (output / "presentations/first.json").exists()


def test_invalidated_baseline_manifest_cannot_supply_selection(
    study: Study, monkeypatch: pytest.MonkeyPatch
) -> None:
    before = k4.code_identity()
    identities = iter([before, {**before, "runtime_changed": True}])
    with monkeypatch.context() as patch:
        patch.setattr(k4, "code_identity", lambda: next(identities))
        run, result = study.generate()
    assert not result["summary"]["evidence_valid"]
    assert result["summary"]["valid_plans"] is None
    join = study.join(run, result["run_sha256"])
    _, _, row = study.pair(join)
    assert row["arms"]["llm_only"]["state"] == "evidence_error"


def test_wrong_clip_brief_or_model_identity_cannot_score(
    study: Study, monkeypatch: pytest.MonkeyPatch
) -> None:
    run, result = study.generate()
    join = study.join(run, result["run_sha256"])
    original = k4.LocalClip.text

    def wrong_text(self: object, value: str) -> ClipVector:
        return original(self, value + " changed")

    monkeypatch.setattr(k4.LocalClip, "text", wrong_text)
    _, result, row = study.pair(join)
    assert row["presentation_ready"]
    assert result["summary"]["style"]["failed_pairs"] == 1


@pytest.mark.parametrize("kind", ["duplicate_key", "symlink"])
def test_bad_case_file_is_retained_in_denominator_without_generation(
    study: Study, kind: str
) -> None:
    study.save()
    path = study.directory / "case.json"
    if kind == "duplicate_key":
        path.write_bytes(b'{"id":"one","id":"two"}')
    else:
        path.unlink()
        path.symlink_to(study.registry_path)
    output = study.directory / "bad-input"
    result = baseline.run_registered(study.registry_path, output)
    assert not study.calls
    assert result["summary"]["registered_trials"] == 1
    assert result["summary"]["invalid_registered_inputs"] == 1
    if kind == "duplicate_key":
        assert (output / "inputs/cases/first.json").read_bytes() == path.read_bytes()


@pytest.mark.parametrize("kind", ["held_out", "missing_case_id", "missing_source_group"])
def test_registered_identity_rejected_before_reading_case_or_arm_evidence(
    study: Study, monkeypatch: pytest.MonkeyPatch, kind: str
) -> None:
    entry = study.registry.entries[0]
    if kind == "held_out":
        split = k4.SourceSplit.model_validate_json(
            (k4.ROOT / "evaluation/data/source-split.json").read_bytes()
        )
        entry.source_group = split.held_out[0]  # Metadata only; no frozen case is opened.
        expected = "HELD_OUT_SOURCE_GROUP"
    else:
        setattr(entry, kind.removeprefix("missing_"), None)
        expected = "MISSING_REGISTERED_CASE_IDENTITY"
    study.save()
    original = k4._bytes

    def guard(path: Path) -> bytes:
        assert path.name not in {"case.json", "forbidden-arm.json"}
        return original(path)

    monkeypatch.setattr(k4, "_bytes", guard)
    output = study.directory / "rejected-baseline"
    result = baseline.run_registered(study.registry_path, output)
    assert not study.calls
    assert result["summary"]["registered_trials"] == 1
    assert result["summary"]["invalid_registered_inputs"] == 1
    assert not (output / "inputs/cases/first.json").exists()
    row = json.loads((output / "outcomes/first.json").read_text())
    assert row["error_code"] == expected
    join = k4.EvidenceJoin(
        registry_sha256=k4.sha256(study.registry_path.read_bytes()),
        entries=[
            k4.JoinedPair(
                id="first",
                roomcraft=k4.EvidenceFile(path="forbidden-arm.json", sha256=k4.sha256(b"unopened")),
            )
        ],
    )
    join_path = study.directory / "join.json"
    join_path.write_text(join.model_dump_json())
    _, result, row = study.pair(join_path)
    assert row["input_error"] == expected
    assert result["summary"]["style"]["failed_pairs"] == 1


@pytest.mark.parametrize("field", ["case_id", "source_group"])
def test_parsed_case_must_match_registered_identity(study: Study, field: str) -> None:
    setattr(study.registry.entries[0], field, "different")
    output, result = study.generate()
    assert not study.calls
    assert result["summary"]["invalid_registered_inputs"] == 1
    assert json.loads((output / "outcomes/first.json").read_text())["error_code"] == (
        "REGISTERED_CASE_IDENTITY_MISMATCH"
    )


@pytest.mark.parametrize("kind", ["list_files", "empty_files", "truthy_valid"])
def test_malformed_run_manifest_is_an_explicit_arm_failure(study: Study, kind: str) -> None:
    run, result = study.generate()
    join = study.join(run, result["run_sha256"])
    if kind == "truthy_valid":
        path = run / "summary.json"
        summary = json.loads(path.read_text())
        summary["evidence_valid"] = "false"
        path.write_text(json.dumps(summary))
        _rehash_run_and_join(run, join)
    else:
        path = run / "manifest.json"
        manifest = json.loads(path.read_text())
        manifest["files"] = [] if kind == "list_files" else {}
        path.write_text(json.dumps(manifest))
        data = json.loads(join.read_text())
        data["entries"][0]["baseline_manifest"]["sha256"] = k4.sha256(path.read_bytes())
        join.write_text(json.dumps(data))
    _, result, row = study.pair(join)
    assert row["arms"]["llm_only"]["state"] == "evidence_error"
    assert result["summary"]["registered_trials"] == 1
    assert result["summary"]["style"]["failed_pairs"] == 1


@pytest.mark.parametrize(
    "kind",
    [
        "parts_dict",
        "parts_nonobject",
        "parts_empty",
        "thought",
        "tool",
        "not_attempted",
        "truncated",
    ],
)
def test_invalid_complete_call_metadata_cannot_supply_a_selection(study: Study, kind: str) -> None:
    run, result = study.generate()
    join = study.join(run, result["run_sha256"])
    record = json.loads((run / "results/first.json").read_text())
    call = record["call"]
    if kind == "not_attempted":
        call["generation_attempted"] = False
    elif kind == "truncated":
        call["finish_reason"] = "MAX_TOKENS"
    else:
        parts = {
            "parts_dict": {"text": call["raw_text"]},
            "parts_nonobject": [None],
            "parts_empty": [],
            "thought": [{"text": call["raw_text"], "thought": True}],
            "tool": [{"function_call": {"name": "invented"}}],
        }
        call["raw_candidates"][0]["parts"] = parts[kind]
    (run / "results/first.json").write_text(json.dumps(record))
    (run / "raw/first.json").write_text(json.dumps(call))
    _rehash_run_and_join(run, join)
    _, _, row = study.pair(join)
    assert row["arms"]["llm_only"]["state"] == "binding_failed"
    assert not row["presentation_ready"]


@pytest.mark.parametrize("tamper", ["complete", "input_issues", "violations", "checked_at"])
def test_saved_failed_report_must_match_fresh_findings(study: Study, tamper: str) -> None:
    run, result = study.generate()
    join = study.join(run, result["run_sha256"])
    path = study.directory / "roomcraft-first.json"
    evidence = k4.RoomcraftEvidence.model_validate_json(path.read_bytes())
    evidence.plan.verification = None
    evidence.plan.placements[0].x_cm = 400
    evidence.report = verify_plan(study.case.room, evidence.plan, study.case.context)
    assert not evidence.report.passed and evidence.report.violations
    data = evidence.model_dump(mode="json")
    report = data["report"]
    if tamper == "complete":
        report["complete"] = False
    elif tamper == "input_issues":
        report["input_issues"].append({"code": "PRODUCT_CHANGED", "detail": "forged finding"})
    elif tamper == "violations":
        report["violations"][0]["amount_cm"] = 123
    else:
        report["checked_at"] = "2020-01-01T00:00:00Z"
    # All mutations retain the old same-hash/passed/total checks and valid schema.
    k4.RoomcraftEvidence.model_validate(data)
    path.write_text(json.dumps(data))
    bindings = json.loads(join.read_text())
    bindings["entries"][0]["roomcraft"]["sha256"] = k4.sha256(path.read_bytes())
    join.write_text(json.dumps(bindings))
    _, _, row = study.pair(join)
    arm = row["arms"]["roomcraft"]
    if tamper == "checked_at":
        assert arm["state"] == "bound_selection"
        assert not arm["original_recheck"]["passed"]
        assert row["presentation_ready"]
    else:
        assert arm["state"] == "binding_failed"
        assert not row["presentation_ready"]


def _authored_captured_final(study: Study) -> tuple[k4.CapturedStudy, dict, dict, dict]:
    """Construct synthetic in-memory final models; never load an actual held-out file."""
    original = k4.capture_study(study.registry_path)
    case = AuthoredFinalCase.model_validate(
        {**study.case.model_dump(), "partition": "held_out", "source_group": "authored-final"}
    )
    registry_data = study.registry.model_dump()
    registry_data.update(version="authored-final-fixture-1", partition="held_out")
    registry_data["entries"][0]["source_group"] = "authored-final"
    registry = AuthoredFinalRegistry.model_validate(registry_data)
    files = {
        **original.files,
        "inputs/registry.json": k4._encoded(registry.model_dump(mode="json")),
        "inputs/cases/first.json": k4._encoded(case.model_dump(mode="json")),
    }
    captured_study = k4.CapturedStudy(
        registry=registry,
        catalogue=original.catalogue,
        files=files,
        cases={"first": case},
        errors={},
        metadata={"first": {"case_id": case.id, "source_group": case.source_group}},
    )
    prompt = render_prompt(case)
    call = baseline.GeminiBaseline().generate(prompt)  # Fixture provider only.
    record = AuthoredFinalResult(
        case=case, trial=1, call=call, grade=baseline.grade_call(case, call)
    )
    source = {
        **files,
        "run.json": k4._encoded(
            {"version": "baseline-final-run-1", "purpose": "authored_smoke", "provider": {}}
        ),
        "prompts/first.txt": prompt.encode(),
        "requests/first.json": k4._encoded({"input_sha256": captured_study.input_hash("first")}),
        "raw/first.json": k4._encoded(call.model_dump(mode="json")),
        "results/first.json": k4._encoded(record.model_dump(mode="json")),
    }
    # Hash-bound authored evidence, not a claim that the real final adapter was run.
    source["manifest.json"] = k4._encoded(
        {"purpose": "authored_fixture", "files": {p: k4.sha256(b) for p, b in source.items()}}
    )
    evidence = k4.RoomcraftEvidence(
        input_sha256=captured_study.input_hash("first"),
        purpose="authored_smoke",
        provenance="Authored in-memory fixture; no actual final input or B output.",
        plan=case.initial_selection,
        context=case.context,
        report=verify_plan(case.room, case.initial_selection, case.context),
    )
    roomcraft = {"first": k4._encoded(evidence.model_dump(mode="json"))}
    captured = {
        **files,
        **{f"sources/baseline/{p}": b for p, b in source.items()},
        "sources/roomcraft/first.json": roomcraft["first"],
    }
    return captured_study, {"first": source}, roomcraft, captured


def test_captured_pairing_preserves_internal_final_types_and_raw_failure(
    study: Study, monkeypatch: pytest.MonkeyPatch
) -> None:
    captured_study, baselines, roomcraft, captured = _authored_captured_final(study)
    source_before = dict(baselines["first"])

    def forbidden(*_: object) -> None:
        pytest.fail("captured execution cannot open or recapture source evidence")

    monkeypatch.setattr(k4, "capture_study", forbidden)
    monkeypatch.setattr(k4, "read_run", forbidden)
    output = study.directory / "final-fixture"
    result = k4.run_captured_pairing(
        captured_study,
        baselines,
        roomcraft,
        {},
        captured,
        output,
        study.directory / "model",
        baseline_result_type=AuthoredFinalResult,
        style_pair_type=AuthoredFinalStylePair,
        baseline_run_version="baseline-final-run-1",
    )
    assert result["summary"]["evidence_valid"]
    assert result["summary"]["partition"] == "held_out"
    assert result["summary"]["scope"] == "registered_final_selection_pairing"
    assert result["summary"]["presentation_ready_pairs"] == 1
    assert result["summary"]["style"]["scored_pairs"] == 1
    assert result["summary"]["baseline_raw_valid"] == 0
    assert result["summary"]["k4_satisfied"] is None
    assert baselines["first"] == source_before
    for relative in ("pairs/first.json", "presentations/first.json", "run.json", "summary.json"):
        assert json.loads((output / relative).read_text())["partition"] == "held_out"
    assert json.loads((output / "manifest.json").read_text())["version"] == (
        "k4-final-pairing-evidence-1"
    )
    row = json.loads((output / "grades/first.json").read_text())
    assert row["arms"]["llm_only"]["original_grade"]["outcome"] == "invalid"
    assert row["arms"]["llm_only"]["raw_regrade"]["candidate"]["placements"][0]["x_cm"] == 400
    for model, raw in (
        (BaselineCase, captured_study.files["inputs/cases/first.json"]),
        (k4.K4DevelopmentRegistry, captured_study.files["inputs/registry.json"]),
        (baseline.BaselineResult, source_before["results/first.json"]),
        (k4.StylePair, (output / "pairs/first.json").read_bytes()),
    ):
        with pytest.raises(ValueError):
            model.model_validate_json(raw)


@pytest.mark.parametrize("change", ["case_bytes", "registry_bytes", "output_capture", "partition"])
def test_captured_pairing_rejects_changes_to_validated_inputs(study: Study, change: str) -> None:
    captured_study, baselines, roomcraft, captured = _authored_captured_final(study)
    if change == "case_bytes":
        captured_study.cases["first"].wish_text += " changed"
    elif change == "registry_bytes":
        captured_study.registry.entries[0].style_text += " changed"
    elif change == "output_capture":
        captured["inputs/registry.json"] += b" "
    else:
        captured_study.cases["first"] = study.case
    output = study.directory / "rejected-final-fixture"
    with pytest.raises(ValueError):
        k4.run_captured_pairing(
            captured_study,
            baselines,
            roomcraft,
            {},
            captured,
            output,
            None,
            baseline_result_type=AuthoredFinalResult,
            style_pair_type=AuthoredFinalStylePair,
            baseline_run_version="baseline-final-run-1",
        )
    assert not output.exists()


def test_captured_final_baseline_does_not_accept_development_run_version(study: Study) -> None:
    captured_study, baselines, roomcraft, captured = _authored_captured_final(study)
    output = study.directory / "wrong-source-version"
    result = k4.run_captured_pairing(
        captured_study,
        baselines,
        roomcraft,
        {},
        captured,
        output,
        None,
        baseline_result_type=AuthoredFinalResult,
        style_pair_type=AuthoredFinalStylePair,
        # Intentionally leave the dev default source version; do not silently accept final.
    )
    assert result["summary"]["baseline_states"] == {"binding_failed": 1}
    assert result["summary"]["presentation_ready_pairs"] == 0
    assert result["summary"]["style"]["failed_pairs"] == 1
