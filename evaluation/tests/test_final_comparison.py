"""Temporary authored seals/provider/vector doubles; never the real held-out set or network."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import pytest
from pydantic import ValidationError

from api.tests.catalogue_fixtures import NOW
from evaluation import final_comparison as final
from evaluation import freeze
from evaluation import k4_pairing as k4
from evaluation.baseline import BaselineResult
from evaluation.baseline_contract import PROMPT_PATH, BaselineCase
from evaluation.baseline_provider import BaselineSettings, GenerationCall
from evaluation.dataset import allocate_sources, sha256
from evaluation.final import EngineRequest, RoomEngineExpectations, run_final
from evaluation.style import StylePair
from evaluation.style_clip import ClipSpace, ClipVector
from evaluation.tests.test_alternatives_evaluation import _catalogue, _target
from roomcraft_api.config import Settings
from roomcraft_solver.checker import verify_plan

REQUEST = "Authored temporary fixture authorization; no real held-out request."


@dataclass
class Fixture:
    base: Path
    root: Path
    index: freeze.FreezeIndex
    expected: final.FrozenRoomComparisons
    response: dict
    calls: list[str] = field(default_factory=list)
    behaviour: str = "invalid_geometry"
    setups: int = 0
    digest: str | None = None

    def seal(self) -> str:
        if self.digest is None:
            self.digest = freeze.seal(self.root, self.index)
        return self.digest

    def arguments(self) -> dict:
        return dict(
            root=self.root,
            manifest=self.root / freeze.MANIFEST_NAME,
            expected_sha256=self.seal(),
            final_evaluation_request=REQUEST,
        )

    def capture(self) -> k4.CapturedStudy:
        return final.capture_final_study(**self.arguments())

    def save_expected(self) -> None:
        path = self.root / "room/provenance.json"
        raw = json.loads(path.read_text())
        raw["comparisons"] = self.expected.model_dump(mode="json")
        path.write_text(json.dumps(raw))

    def generate(self) -> tuple[Path, dict]:
        output = self.base / "baseline"
        return output, final.generate_final(**self.arguments(), output=output)

    def join(self, run: Path | None, digest: str | None) -> Path:
        study = self.capture()
        entries = []
        for entry in study.registry.entries:
            if entry.id not in study.cases:
                continue
            case = study.cases[entry.id]
            plan = case.initial_selection.model_copy(deep=True)
            plan.placements = [
                {"item": "target", "x_cm": 100, "y_cm": 100, "rotation": 0},
                case.context.pinned_placements[0].model_dump(),
            ]
            plan = type(plan).model_validate(plan.model_dump(warnings="none"))
            # Quote and check are code-owned; no invented geometry acceptance.
            from roomcraft_solver.costing import quote_delivery

            plan.delivery = quote_delivery(plan, case.context)
            report = verify_plan(case.room, plan, case.context)
            assert report.passed
            envelope = k4.RoomcraftEvidence(
                input_sha256=study.input_hash(entry.id),
                purpose=study.registry.purpose,
                provenance="Authored source, no B agent/human/model claim.",
                plan=plan,
                context=case.context,
                report=report,
                model="fixture-model",
                model_revision="fixture-revision",
            )
            raw = envelope.model_dump_json().encode()
            filename = f"source-{entry.id}.json"
            (self.base / filename).write_bytes(raw)
            entries.append(
                k4.JoinedPair(
                    id=entry.id,
                    roomcraft=k4.EvidenceFile(path=filename, sha256=sha256(raw)),
                    baseline_manifest=k4.EvidenceFile(
                        path=str((run / "manifest.json").relative_to(self.base)), sha256=digest
                    )
                    if run
                    else None,
                )
            )
        path = self.base / "join.json"
        path.write_text(
            k4.EvidenceJoin(
                registry_sha256=sha256(study.files["inputs/registry.json"]), entries=entries
            ).model_dump_json()
        )
        return path

    def pair(self, join: Path, *, model: bool = True) -> tuple[Path, dict]:
        output = self.base / "pairs"
        return output, final.pair_final(
            **self.arguments(),
            evidence=join,
            output=output,
            model_dir=self.base / "fake-model" if model else None,
        )


@pytest.fixture
def fixture(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Fixture:
    cat = _catalogue(1)
    target, vectors = _target(cat)
    split = allocate_sources("authored-frozen-comparison-tests-only")
    context = target.context.model_copy(deep=True)
    context.required_item_ids.append("kept")
    source = target.source.model_copy(deep=True)
    source.placements, source.verification, source.delivery = [], None, None
    requests = []
    for budget in [25000, 50000, 90000]:
        chosen, trusted = source.model_copy(deep=True), context.model_copy(deep=True)
        chosen.budget_cents = trusted.budget_cents = budget
        requests.append(
            final.FrozenRequest(
                case=final.FrozenBaselineCase(
                    id=f"authored_room_{budget}",
                    source_group=split.held_out[0],
                    partition="held_out",
                    room=target.room,
                    initial_selection=chosen,
                    context=trusted,
                    allowed_products={
                        "target": ["test_product", "cheap_0"],
                        "kept": ["test_product"],
                    },
                    wish_text="An authored cozy white room.",
                    catalogue_text={p.id: p.title for p in cat.products},
                ),
                style_text="An authored cozy white room.",
                language="en",
                style_provenance="Authored fixture.",
            )
        )
    expected = final.FrozenRoomComparisons(
        configuration=final.ComparisonConfiguration(
            purpose="authored_smoke",
            provenance="Invented products and approvals; test only.",
            catalogue=cat,
            as_of=NOW,
            ranking_space=vectors.space,
            presentation_limits=target.limits.solve,
            baseline_model="fixture-model",
            baseline_settings=BaselineSettings(model_revision="fixture-revision", max_requests=3),
            prompt_template_sha256=sha256(PROMPT_PATH.read_bytes()),
        ),
        requests=requests,
    )
    index = freeze.FreezeIndex(
        scope="partial",
        source_split=split,
        cases=[
            freeze.EvaluationCase(
                id="dev_wish",
                partition="dev",
                kind="wish",
                source_group="dev_wish",
                origin="authored_language",
                input_path="dev/input.json",
                expected_path="dev/expected.json",
                provenance_path="dev/provenance.json",
            ),
            freeze.EvaluationCase(
                id="test_room",
                partition="held_out",
                kind="room",
                source_group=split.held_out[0],
                origin="dataset_derived_synthetic",
                input_path="room/input.json",
                expected_path="room/expected.json",
                provenance_path="room/provenance.json",
                budgets_cents=[25000, 50000, 90000],
            ),
        ],
    )
    engine_expected = RoomEngineExpectations(
        requests=[
            EngineRequest(
                budget_cents=r.case.context.budget_cents,
                selection=r.case.initial_selection,
                context=r.case.context,
            )
            for r in requests
        ]
    )
    root = tmp_path / "private"
    for row in index.cases:
        payload = (
            {"room": target.room.model_dump(mode="json")}
            if row.kind == "room"
            else {"text": "Distinct authored dev wish."}
        )
        for path, value in (
            (row.input_path, payload),
            (
                row.expected_path,
                engine_expected.model_dump(mode="json")
                if row.kind == "room"
                else {"expected": "authored"},
            ),
            (
                row.provenance_path,
                {
                    "source": "Authored temporary fixture; no dataset accessed.",
                    **(
                        {"comparisons": expected.model_dump(mode="json")}
                        if row.kind == "room"
                        else {}
                    ),
                },
            ),
        ):
            destination = root / path
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(json.dumps(value))
    response = {
        "status": "plan",
        "items": [
            {"id": "target", "product_id": "cheap_0"},
            {"id": "kept", "product_id": "test_product"},
        ],
        "placements": [
            {"item": "target", "x_cm": 400, "y_cm": 100, "rotation": 0},
            context.pinned_placements[0].model_dump(mode="json"),
        ],
    }
    result = Fixture(tmp_path, root, index, expected, response)

    class Provider:
        def __init__(self, application: Settings, config: BaselineSettings) -> None:
            result.setups += 1
            self.model = application.llm_model.removeprefix("models/")
            assert config == result.expected.configuration.baseline_settings
            if result.behaviour == "setup_error":
                raise RuntimeError("untrusted provider exception 999")

        def __enter__(self) -> Provider:
            return self

        def __exit__(self, *_: object) -> None:
            pass

        def generate(self, prompt: str) -> GenerationCall:
            result.calls.append(prompt)
            if result.behaviour == "unexpected_error":
                raise RuntimeError("untrusted provider text 999")
            if result.behaviour == "provider_error":
                return GenerationCall(
                    outcome="provider_error",
                    prompt_sha256=sha256(prompt.encode()),
                    elapsed_s=0.1,
                    generation_attempted=True,
                    error_code="PROVIDER_UNAVAILABLE",
                    http_status=503,
                )
            raw = json.dumps(result.response)
            return GenerationCall(
                outcome="ok",
                prompt_sha256=sha256(prompt.encode()),
                elapsed_s=0.01,
                generation_attempted=True,
                raw_text=raw,
                finish_reason="STOP",
                raw_candidates=[{"finish_reason": "STOP", "parts": [{"text": raw}]}],
                response_model_version="fixture-model",
            )

    class Clip:
        space = ClipSpace(
            repository="fixture/clip",
            revision="a" * 40,
            bundle_hash=sha256(b"authored weights"),
            runtime={"scope": "invented vectors"},
        )

        def __init__(self, *_: object) -> None:
            pass

        def text(self, value: str) -> ClipVector:
            return ClipVector(
                space=self.space,
                kind="text",
                source_hash=sha256(value.encode()),
                values=[1.0] + [0.0] * 511,
            )

        def image(self, path: Path, expected: str) -> ClipVector:
            raw = path.read_bytes()
            if sha256(raw) != expected:
                raise ValueError("authored image differs")
            return ClipVector(
                space=self.space,
                kind="image",
                source_hash=expected,
                values=[-1.0 if raw == b"cheap_0" else 1.0] + [0.0] * 511,
            )

    monkeypatch.setattr(final, "GeminiBaseline", Provider)
    monkeypatch.setattr(
        final, "get_settings", lambda: Settings.model_construct(llm_model="not-the-sealed-model")
    )
    monkeypatch.setattr(k4, "LocalClip", Clip)
    monkeypatch.setattr(k4, "image_path", lambda pid, _: tmp_path / f"{pid}.image")
    for product in cat.products:
        (tmp_path / f"{product.id}.image").write_bytes(product.id.encode())
    return result


def _read(path: Path) -> dict:
    return json.loads(path.read_text())


@pytest.mark.parametrize("operation", ["generate", "pair"])
def test_empty_request_precedes_all_reads_and_provider_setup(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, operation: str
) -> None:
    def forbidden(*args: object, **kwargs: object) -> None:
        pytest.fail("access before final evaluation guard")

    monkeypatch.setattr(freeze, "_read", forbidden)
    monkeypatch.setattr(final, "GeminiBaseline", forbidden)
    options = dict(
        root=tmp_path,
        manifest=tmp_path / "missing",
        expected_sha256="sha256:" + "0" * 64,
        final_evaluation_request="   ",
        output=tmp_path / "output",
    )
    with pytest.raises(PermissionError):
        if operation == "generate":
            final.generate_final(**options)
        else:
            final.pair_final(**options, evidence=tmp_path / "missing-join")
    assert not (tmp_path / "output").exists()


@pytest.mark.parametrize("tamper", ["manifest_digest", "input_bytes", "symlink"])
def test_freeze_integrity_precedes_calls(fixture: Fixture, tamper: str) -> None:
    kwargs = fixture.arguments()
    if tamper == "manifest_digest":
        kwargs["expected_sha256"] = "sha256:" + "0" * 64
    elif tamper == "input_bytes":
        (fixture.root / "room/input.json").write_text('{"changed":true}')
    else:
        path = fixture.root / "room/input.json"
        original = path.with_name("original.json")
        path.rename(original)
        path.symlink_to(original)
    with pytest.raises(ValueError):
        final.generate_final(**kwargs, output=fixture.base / "denied")
    assert not fixture.calls and not fixture.setups


def test_final_generation_keeps_partition_raw_failure_and_every_budget(fixture: Fixture) -> None:
    output, evidence = fixture.generate()
    summary = evidence["summary"]
    assert summary["evidence_valid"] and summary["partition"] == "held_out"
    assert summary["registered_trials"] == 3 and summary["valid_plans"] == 0
    assert summary["registered_outcomes"] == {"invalid": 3}
    assert summary["failure_or_missing_rate_all_requests"] == 1
    assert len(fixture.calls) == 3
    assert all('"partition": "held_out"' in text for text in fixture.calls)
    assert all('"partition": "dev"' not in text for text in fixture.calls)
    assert _read(output / "run.json")["provider"]["model"] == "fixture-model"
    for index in range(3):
        raw = _read(output / f"raw/room-000-budget-{index}.json")
        record = _read(output / f"results/room-000-budget-{index}.json")
        assert json.loads(raw["raw_text"])["placements"][0]["x_cm"] == 400
        assert record["grade"]["outcome"] == "invalid"
        assert record["grade"]["candidate"]["placements"][0]["x_cm"] == 400
        assert record["case"]["partition"] == "held_out"
        with pytest.raises(ValidationError):
            BaselineResult.model_validate(record)


def test_offline_final_pairing_reuses_real_grading_and_exact_presentation(fixture: Fixture) -> None:
    run, generated = fixture.generate()
    raw_before = (run / "raw/room-000-budget-0.json").read_bytes()
    join = fixture.join(run, generated["run_sha256"])
    calls_before = list(fixture.calls)
    output, evidence = fixture.pair(join)
    summary = evidence["summary"]
    assert summary["evidence_valid"] and summary["partition"] == "held_out"
    assert summary["registered_trials"] == 3 and summary["baseline_raw_valid"] == 0
    assert summary["presentation_ready_pairs"] == 3 and summary["style"]["scored_pairs"] == 3
    assert summary["model_calls"] == 0 and summary["k4_satisfied"] is None
    assert not summary["same_model_actual_agent_comparison_certified"]
    assert fixture.calls == calls_before
    assert (run / "raw/room-000-budget-0.json").read_bytes() == raw_before
    for path in (output / "pairs").glob("*.json"):
        data = _read(path)
        assert data["partition"] == "held_out"
        with pytest.raises(ValidationError):
            StylePair.model_validate(data)
    row = _read(output / "grades/room-000-budget-0.json")
    assert row["arms"]["llm_only"]["raw_regrade"]["outcome"] == "invalid"
    assert row["arms"]["llm_only"]["presentation"]["state"] == "verified"
    export = _read(output / "presentations/room-000-budget-0.json")
    assert export["partition"] == "held_out"
    assert all(report["passed"] for report in export["reports"].values())
    assert _read(output / "manifest.json")["version"] == "k4-final-pairing-evidence-1"


def test_development_readers_still_reject_final_partitions(fixture: Fixture) -> None:
    study = fixture.capture()
    for case in study.cases.values():
        with pytest.raises(ValidationError):
            BaselineCase.model_validate(case.model_dump())
    path = fixture.base / "final-registry.json"
    path.write_bytes(study.files["inputs/registry.json"])
    with pytest.raises(ValidationError):
        k4.capture_study(path)


def test_generation_uses_captured_bytes_after_source_changes(
    fixture: Fixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    original = final.load_verified_frozen
    before = (fixture.root / "room/expected.json").read_bytes()

    def captured_then_changed(*args: object, **kwargs: object) -> freeze.VerifiedFrozenBytes:
        result = original(*args, **kwargs)
        (fixture.root / "room/expected.json").write_text('{"changed":true}')
        return result

    monkeypatch.setattr(final, "load_verified_frozen", captured_then_changed)
    output, evidence = fixture.generate()
    assert evidence["summary"]["registered_trials"] == 3
    assert (output / "frozen/room/expected.json").read_bytes() == before
    assert len(fixture.calls) == 3


@pytest.mark.parametrize("mode", ["provider_error", "setup_error", "unexpected_error"])
def test_provider_failure_preserves_unknown_and_unattempted_slots(
    fixture: Fixture, mode: str
) -> None:
    fixture.behaviour = mode
    output, evidence = fixture.generate()
    summary = evidence["summary"]
    assert summary["registered_trials"] == summary["requests_including_not_attempted"] == 3
    assert (
        summary["valid_rate_all_requests"] == 0
        and summary["failure_or_missing_rate_all_requests"] == 1
    )
    if mode == "provider_error":
        assert summary["registered_outcomes"] == {"provider_error": 3}
        assert _read(output / "raw/room-000-budget-0.json")["http_status"] == 503
    elif mode == "setup_error":
        assert summary["registered_outcomes"] == {"not_attempted": 3} and not fixture.calls
    else:
        assert summary["registered_outcomes"] == {"provider_execution_error": 1, "not_attempted": 2}
        assert summary["unknown_provider_call_outcomes"] == 1 and len(fixture.calls) == 1
        assert not (output / "raw/room-000-budget-0.json").exists()
    # Hashes may legitimately contain any hexadecimal digits, including 999.
    # Check the actual untrusted exception markers across all retained records.
    for path in output.rglob("*.json"):
        saved = path.read_text()
        assert "untrusted provider exception 999" not in saved
        assert "untrusted provider text 999" not in saved


def test_missing_arms_keep_all_slots_and_do_not_create_presentations(fixture: Fixture) -> None:
    study = fixture.capture()
    join = fixture.base / "join.json"
    join.write_text(
        k4.EvidenceJoin(
            registry_sha256=sha256(study.files["inputs/registry.json"]), entries=[]
        ).model_dump_json()
    )
    output, evidence = fixture.pair(join, model=False)
    summary = evidence["summary"]
    assert summary["registered_trials"] == 3
    assert summary["baseline_states"] == {"missing_evidence": 3}
    assert summary["roomcraft_states"] == {"missing_evidence": 3}
    assert summary["presentation_ready_pairs"] == 0
    assert summary["style"]["higher_mean_all_requested"] is None
    assert not list((output / "presentations").glob("*.json"))


def test_unknown_baseline_choice_is_not_repaired_for_style(fixture: Fixture) -> None:
    fixture.response["items"][0]["product_id"] = "invented"
    run, generated = fixture.generate()
    output, evidence = fixture.pair(fixture.join(run, generated["run_sha256"]))
    summary = evidence["summary"]
    assert summary["baseline_raw_outcomes"] == {"invalid_selection": 3}
    assert summary["presentation_ready_pairs"] == 0
    assert not list((output / "presentations").glob("*.json"))


@pytest.mark.parametrize("tamper", ["input_hash", "model", "context"])
def test_supplied_roomcraft_evidence_cannot_change_frozen_authority(
    fixture: Fixture, tamper: str
) -> None:
    fixture.expected.configuration.purpose = "provided_evidence"
    fixture.save_expected()
    run, generated = fixture.generate()
    join_path = fixture.join(run, generated["run_sha256"])
    join = _read(join_path)
    for entry in join["entries"]:
        path = fixture.base / entry["roomcraft"]["path"]
        record = _read(path)
        if tamper == "input_hash":
            record["input_sha256"] = "sha256:" + "0" * 64
        elif tamper == "model":
            record["model"] = "different-model"
        else:
            record["context"]["budget_cents"] += 1
        raw = json.dumps(record).encode()
        path.write_bytes(raw)
        entry["roomcraft"]["sha256"] = sha256(raw)
    join_path.write_text(json.dumps(join))
    _, evidence = fixture.pair(join_path)
    assert evidence["summary"]["presentation_ready_pairs"] == 0
    assert evidence["summary"]["style"]["higher_mean_all_requested"] is None


def test_prompt_identity_mismatch_blocks_provider(fixture: Fixture) -> None:
    fixture.expected.configuration.prompt_template_sha256 = "sha256:" + "0" * 64
    fixture.save_expected()
    with pytest.raises(ValueError, match="prompt"):
        fixture.generate()
    assert not fixture.calls and not fixture.setups


def test_existing_output_cannot_be_overwritten(fixture: Fixture) -> None:
    (fixture.base / "baseline").mkdir()
    with pytest.raises(ValueError, match="new"):
        fixture.generate()
    assert not fixture.calls and not fixture.setups


@pytest.mark.parametrize(
    "bad", ["malformed_case", "budgets", "source_group", "placed_input", "wrong_version"]
)
def test_bad_frozen_requests_retain_all_registered_budget_slots(fixture: Fixture, bad: str) -> None:
    path = fixture.root / "room/provenance.json"
    provenance = _read(path)
    raw = provenance["comparisons"]
    if bad == "malformed_case":
        raw["requests"][0]["case"]["context"]["budget_cents"] = True
    elif bad == "budgets":
        raw["requests"][2]["case"]["context"]["budget_cents"] = 50000
        raw["requests"][2]["case"]["initial_selection"]["budget_cents"] = 50000
    elif bad == "source_group":
        raw["requests"][0]["case"]["source_group"] = "unregistered"
    elif bad == "placed_input":
        raw["requests"][0]["case"]["initial_selection"]["placements"] = [
            {"item": "target", "x_cm": 100, "y_cm": 100, "rotation": 0}
        ]
    else:
        raw["version"] = "unrecognised"
    path.write_text(json.dumps(provenance))
    output, evidence = fixture.generate()
    summary = evidence["summary"]
    assert summary["registered_trials"] == summary["invalid_registered_inputs"] == 3
    assert summary["registered_outcomes"] == {"invalid_frozen_input": 3}
    assert summary["valid_rate_all_requests"] == 0
    assert not fixture.calls and not fixture.setups
    assert len(list((output / "outcomes").glob("*.json"))) == 3


def test_mixed_valid_and_malformed_rooms_keep_every_budget(fixture: Fixture) -> None:
    original = fixture.index.cases[1]
    extra = original.model_copy(
        update={
            "id": "second_room",
            "source_group": fixture.index.source_split.held_out[1],
            "input_path": "other/input.json",
            "expected_path": "other/expected.json",
            "provenance_path": "other/provenance.json",
        }
    )
    fixture.index.cases.append(extra)
    (fixture.root / "other").mkdir()
    (fixture.root / extra.input_path).write_bytes((fixture.root / original.input_path).read_bytes())
    (fixture.root / extra.expected_path).write_text('{"not_the_expected_contract":true}')
    (fixture.root / extra.provenance_path).write_text('{"source":"Authored only"}')
    _, evidence = fixture.generate()
    summary = evidence["summary"]
    assert summary["registered_trials"] == 6 and summary["source_rooms"] == 2
    assert summary["invalid_registered_inputs"] == 3
    assert summary["registered_outcomes"] == {"invalid": 3, "invalid_frozen_input": 3}
    assert len(fixture.calls) == 3


def _rehash_baseline_and_join(run: Path, join: Path) -> None:
    manifest = _read(run / "manifest.json")
    manifest["files"] = {name: sha256((run / name).read_bytes()) for name in manifest["files"]}
    raw = json.dumps(manifest).encode()
    (run / "manifest.json").write_bytes(raw)
    evidence = _read(join)
    for entry in evidence["entries"]:
        entry["baseline_manifest"]["sha256"] = sha256(raw)
    join.write_text(json.dumps(evidence))


@pytest.mark.parametrize(
    "bad", ["prompt", "response_parts", "generation_flag", "freeze", "model", "manifest_kind"]
)
def test_rehashed_sources_still_require_exact_final_bindings(fixture: Fixture, bad: str) -> None:
    run, generated = fixture.generate()
    join = fixture.join(run, generated["run_sha256"])
    if bad in {"freeze", "model"}:
        path = run / "run.json"
        raw = _read(path)
        if bad == "freeze":
            raw["freeze_sha256"] = "sha256:" + "0" * 64
        else:
            raw["provider"]["model"] = "different-model"
        path.write_text(json.dumps(raw))
    elif bad == "manifest_kind":
        raw = _read(run / "manifest.json")
        raw["version"] = "baseline-registered-evidence-1"
        (run / "manifest.json").write_text(json.dumps(raw))
    else:
        for index in range(3):
            identity = f"room-000-budget-{index}"
            if bad == "prompt":
                (run / f"prompts/{identity}.txt").write_text("Invented prompt")
            else:
                path = run / f"raw/{identity}.json"
                raw = _read(path)
                if bad == "response_parts":
                    raw["raw_candidates"][0]["parts"][0]["text"] = "Different text"
                else:
                    raw["generation_attempted"] = False
                path.write_text(json.dumps(raw))
                record_path = run / f"results/{identity}.json"
                record = _read(record_path)
                record["call"] = raw
                record_path.write_text(json.dumps(record))
    _rehash_baseline_and_join(run, join)
    output, evidence = fixture.pair(join)
    summary = evidence["summary"]
    assert summary["registered_trials"] == 3 and summary["baseline_raw_valid"] == 0
    assert summary["presentation_ready_pairs"] == 0
    assert sum(summary["baseline_states"].values()) == 3
    assert not list((output / "presentations").glob("*.json"))


def test_no_clip_does_not_erase_valid_presentations(fixture: Fixture) -> None:
    run, generated = fixture.generate()
    output, evidence = fixture.pair(fixture.join(run, generated["run_sha256"]), model=False)
    summary = evidence["summary"]
    assert summary["presentation_ready_pairs"] == 3
    assert summary["style"]["scored_pairs"] == 0
    assert summary["style"]["higher_mean_all_requested"] is None
    assert len(list((output / "presentations").glob("*.json"))) == 3


def test_code_change_invalidates_generation_credit(
    fixture: Fixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    original = k4.code_identity

    def identity() -> dict:
        value = original()
        if fixture.calls:
            value["source_hashes"]["simulated-source.py"] = "changed-after-generation"
        return value

    monkeypatch.setattr(k4, "code_identity", identity)
    _, evidence = fixture.generate()
    summary = evidence["summary"]
    assert not summary["evidence_valid"] and not summary["positive_results_usable"]
    assert summary["valid_plans"] is None and summary["valid_rate_all_requests"] is None
    assert summary["registered_trials"] == 3 and summary["registered_outcomes"] == {"invalid": 3}


@pytest.mark.parametrize(
    "outcome,exit_code",
    [
        ("valid", 0),
        ("invalid", 0),
        ("no_plan", 0),
        ("malformed", 0),
        ("invalid_selection", 0),
        ("not_attempted", 1),
        ("provider_error", 1),
        ("request_limit", 1),
        ("checker_error", 1),
        ("invalid_frozen_input", 1),
        ("provider_execution_error", 1),
    ],
)
def test_generation_cli_distinguishes_measured_replies_from_execution_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, outcome: str, exit_code: int
) -> None:
    summary = {
        "evidence_valid": True,
        "invalid_registered_inputs": int(outcome == "invalid_frozen_input"),
        "unknown_provider_call_outcomes": int(outcome == "provider_execution_error"),
        "registered_outcomes": {outcome: 3},
    }
    monkeypatch.setattr(final, "generate_final", lambda *args, **kwargs: {"summary": summary})
    monkeypatch.setattr(
        "sys.argv",
        [
            "final-comparison",
            "generate",
            "--root",
            str(tmp_path),
            "--manifest",
            str(tmp_path / "manifest.json"),
            "--expected-sha256",
            "sha256:" + "0" * 64,
            "--final-evaluation-request",
            REQUEST,
            "--output",
            str(tmp_path / "output"),
        ],
    )
    assert final.main() == exit_code


@pytest.mark.parametrize(
    "ready,clip,complete,exit_code",
    [
        (0, False, False, 1),
        (2, False, False, 1),
        (3, False, False, 0),
        (3, True, False, 1),
        (3, True, True, 0),
    ],
)
def test_pair_cli_requires_every_presentation_and_requested_clip(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    ready: int,
    clip: bool,
    complete: bool,
    exit_code: int,
) -> None:
    summary = {
        "evidence_valid": True,
        "registered_trials": 3,
        "presentation_ready_pairs": ready,
        "style": {"comparison_complete": complete},
    }
    monkeypatch.setattr(final, "pair_final", lambda *args, **kwargs: {"summary": summary})
    argv = [
        "final-comparison",
        "pair",
        "--root",
        str(tmp_path),
        "--manifest",
        str(tmp_path / "manifest.json"),
        "--expected-sha256",
        "sha256:" + "0" * 64,
        "--final-evaluation-request",
        REQUEST,
        "--output",
        str(tmp_path / "output"),
        "--evidence",
        str(tmp_path / "join.json"),
    ]
    if clip:
        argv += ["--model-dir", str(tmp_path / "model")]
    monkeypatch.setattr("sys.argv", argv)
    assert final.main() == exit_code


def test_memory_failure_is_sanitized_at_cli(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def failure(*args: object, **kwargs: object) -> None:
        raise MemoryError("untrusted contents do not belong in stderr")

    monkeypatch.setattr(final, "generate_final", failure)
    monkeypatch.setattr(
        "sys.argv",
        [
            "final-comparison",
            "generate",
            "--root",
            str(tmp_path),
            "--manifest",
            str(tmp_path / "manifest.json"),
            "--expected-sha256",
            "sha256:" + "0" * 64,
            "--final-evaluation-request",
            REQUEST,
            "--output",
            str(tmp_path / "output"),
        ],
    )
    assert final.main() == 1
    assert (
        capsys.readouterr().err
        == "Final comparison failed (MemoryError); no completed result claimed.\n"
    )


def test_capture_refuses_excess_before_retaining_bytes(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(k4, "MAX_CAPTURE_BYTES", 4)
    files = {"first": b"123"}
    with pytest.raises(MemoryError):
        final._retain(files, "second", b"45")
    assert files == {"first": b"123"}


def test_oversized_baseline_source_is_an_arm_failure_not_an_omitted_slot(
    fixture: Fixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    run, generated = fixture.generate()
    join = fixture.join(run, generated["run_sha256"])

    def too_large(*args: object, **kwargs: object) -> None:
        raise MemoryError("authored source cap exceeded")

    monkeypatch.setattr(final, "_read_final_run", too_large)
    _, evidence = fixture.pair(join)
    summary = evidence["summary"]
    assert summary["registered_trials"] == 3
    assert summary["baseline_states"] == {"evidence_error": 3}
    assert summary["presentation_ready_pairs"] == 0


@pytest.mark.parametrize("field_name", ["seed", "max_requests", "spend_cap_usd", "unexpected"])
def test_frozen_settings_must_be_complete_before_environment_defaults(
    fixture: Fixture, monkeypatch: pytest.MonkeyPatch, field_name: str
) -> None:
    path = fixture.root / "room/provenance.json"
    provenance = _read(path)
    raw = provenance["comparisons"]
    settings = raw["configuration"]["baseline_settings"]
    if field_name == "unexpected":
        settings["unexpected"] = "not an accepted setting"
    else:
        settings.pop(field_name)
    path.write_text(json.dumps(provenance))
    fixture.seal()
    for limit in (7, 19):
        monkeypatch.setenv("BASELINE_MAX_REQUESTS", str(limit))
        monkeypatch.setenv("BASELINE_SEED", str(limit))
        monkeypatch.setenv("BASELINE_SPEND_CAP_USD", str(limit / 10))
        with pytest.raises(ValueError, match="no valid sealed"):
            fixture.capture()
    assert not fixture.calls and not fixture.setups


def test_complete_frozen_settings_do_not_follow_ambient_environment(
    fixture: Fixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    first = fixture.capture()
    monkeypatch.setenv("BASELINE_MAX_REQUESTS", "19")
    monkeypatch.setenv("BASELINE_SEED", "77")
    monkeypatch.setenv("BASELINE_SPEND_CAP_USD", "9")
    second = fixture.capture()
    assert first.registry.baseline_settings == second.registry.baseline_settings
    assert first.files["inputs/registry.json"] == second.files["inputs/registry.json"]
    assert second.registry.baseline_settings.max_requests == 3
    assert (
        second.registry.baseline_settings.seed
        == fixture.expected.configuration.baseline_settings.seed
    )


@pytest.mark.parametrize("provider", [None, [], "malformed", 4])
def test_malformed_provider_metadata_retains_source_error_denominators(
    fixture: Fixture, provider: object
) -> None:
    run, generated = fixture.generate()
    join = fixture.join(run, generated["run_sha256"])
    value = _read(run / "run.json")
    value["provider"] = provider
    (run / "run.json").write_text(json.dumps(value))
    _rehash_baseline_and_join(run, join)
    _, paired = fixture.pair(join)
    summary = paired["summary"]
    assert summary["registered_trials"] == 3
    assert summary["baseline_states"] == {"evidence_error": 3}
    assert summary["presentation_ready_pairs"] == 0


def test_same_seal_supports_existing_engine_and_final_comparisons(fixture: Fixture) -> None:
    original = (fixture.root / "room/expected.json").read_bytes()
    kwargs = fixture.arguments()
    summary = run_final(
        fixture.root,
        fixture.root / freeze.MANIFEST_NAME,
        expected_sha256=kwargs["expected_sha256"],
        final_evaluation_request=REQUEST,
        limits=fixture.expected.configuration.presentation_limits,
        output=fixture.base / "engine",
    )
    assert summary["evidence_valid"]
    output, comparison = fixture.generate()
    assert comparison["summary"]["registered_trials"] == 3
    assert (output / "frozen/room/expected.json").read_bytes() == original
    assert (fixture.root / "room/expected.json").read_bytes() == original


def test_comparison_cannot_diverge_from_sealed_engine_authority(fixture: Fixture) -> None:
    fixture.expected.requests[0].case.context.policy.window_clearance_cm = 61
    fixture.save_expected()
    _, evidence = fixture.generate()
    assert evidence["summary"]["registered_outcomes"] == {"invalid_frozen_input": 3}
    assert not fixture.calls


def test_code_identity_covers_frozen_engine_contract() -> None:
    identity = k4.code_identity()
    assert identity["source_hashes"]["evaluation/final.py"] == sha256(
        (k4.ROOT / "evaluation/final.py").read_bytes()
    )


def test_historical_complete_settings_bind_read_only_pairing_without_new_defaults(
    fixture: Fixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    legacy = fixture.expected.configuration.baseline_settings.model_dump(mode="json")
    legacy.pop("api_version")
    legacy.pop("thinking_level")
    legacy.update(thinking_budget=1024, temperature=0)
    fixture.expected.configuration.baseline_settings = BaselineSettings.from_record(legacy)
    fixture.save_expected()
    original = (fixture.root / "room/provenance.json").read_bytes()
    monkeypatch.setenv("BASELINE_API_VERSION", "v1beta")
    monkeypatch.setenv("BASELINE_THINKING_LEVEL", "high")
    study = fixture.capture()
    assert study.registry.baseline_settings.model_dump(mode="json") == legacy
    assert study.registry.baseline_settings.api_version is None
    # The fixture provider is a synthetic double; this creates authored historical bytes,
    # never a live execution of the obsolete controls. Pairing itself is read-only.
    run, generated = fixture.generate()
    assert _read(run / "run.json")["provider"]["settings"] == legacy
    join = fixture.join(run, generated["run_sha256"])
    source_bytes = {str(p): p.read_bytes() for p in run.rglob("*") if p.is_file()}
    _, result = fixture.pair(join)
    assert result["summary"]["registered_trials"] == 3
    assert result["summary"]["baseline_states"] == {"invalid": 3}
    assert source_bytes == {str(p): p.read_bytes() for p in run.rglob("*") if p.is_file()}
    assert (fixture.root / "room/provenance.json").read_bytes() == original


def test_historical_controls_cannot_execute_and_explain_required_migration(
    fixture: Fixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    from evaluation import baseline_provider

    fixture.expected.configuration.baseline_settings.thinking_budget = 0
    fixture.save_expected()
    monkeypatch.setattr(final, "GeminiBaseline", baseline_provider.GeminiBaseline)
    monkeypatch.setattr(
        baseline_provider.genai, "Client", lambda **kwargs: pytest.fail("live client")
    )
    output, evidence = fixture.generate()
    assert evidence["summary"]["registered_outcomes"] == {"not_attempted": 3}
    assert (
        _read(output / "run.json")["provider"]["setup_error"]
        == "LEGACY_GENERATION_SETTINGS_REQUIRE_MIGRATION"
    )
    assert not fixture.calls


@pytest.mark.parametrize("tamper", [None, "quote_fee", "quote_membership"])
def test_authored_final_capture_reconstructs_each_basket_from_sealed_catalogue(
    fixture: Fixture, tamper: str | None
) -> None:
    from evaluation.tests.test_alternatives_evaluation import _multi_quote_catalogue
    from roomcraft_api.catalogue import validate_catalogue

    catalogue = _multi_quote_catalogue()
    target, vectors = _target(catalogue)
    target.context.required_item_ids.append("kept")
    checked = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    fixture.expected.configuration.catalogue = catalogue
    fixture.expected.configuration.ranking_space = vectors.space
    for request in fixture.expected.requests:
        budget = request.case.context.budget_cents
        request.case.context = target.context.model_copy(deep=True)
        request.case.context.budget_cents = budget
        request.case.initial_selection = target.source.model_copy(deep=True)
        request.case.initial_selection.budget_cents = budget
        request.case.initial_selection.placements = []
        request.case.initial_selection.verification = None
        request.case.initial_selection.delivery = None
        request.case.catalogue_validation = checked.model_copy(deep=True)
        if tamper == "quote_fee":
            request.case.catalogue_validation.quote_options.rules["quote_cheap_0"].fee_cents = 0
        elif tamper == "quote_membership":
            request.case.catalogue_validation.quote_options.product_rule_ids["test_product"].remove(
                "quote_cheap_0"
            )
    engine = RoomEngineExpectations(
        requests=[
            EngineRequest(
                budget_cents=r.case.context.budget_cents,
                selection=r.case.initial_selection,
                context=r.case.context,
            )
            for r in fixture.expected.requests
        ]
    )
    (fixture.root / "room/expected.json").write_text(engine.model_dump_json())
    fixture.save_expected()
    for product in catalogue.products:
        (fixture.base / f"{product.id}.image").write_bytes(product.id.encode())
    run, generated = fixture.generate()
    assert generated["summary"]["registered_trials"] == 3
    if tamper is not None:
        assert generated["summary"]["registered_outcomes"] == {"invalid_frozen_input": 3}
        assert not fixture.calls
        return
    original = {str(p): p.read_bytes() for p in run.rglob("*") if p.is_file()}
    assert generated["summary"]["registered_outcomes"] == {"invalid": 3}
    join = fixture.join(run, generated["run_sha256"])
    output, result = fixture.pair(join)
    assert result["summary"]["presentation_ready_pairs"] == 3
    assert result["summary"]["baseline_states"] == {"invalid": 3}
    for path in (output / "presentations").glob("*.json"):
        export = _read(path)
        assert set(export["contexts"]) == {"A", "B"} and "context" not in export
        assert {r["total_cents"] for r in export["reports"].values()} == {10998, 10198}
    assert original == {str(p): p.read_bytes() for p in run.rglob("*") if p.is_file()}
    assert len(fixture.calls) == 3
