"""Authored temporary fixtures only; never read real allocated held-out inputs."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from evaluation import final, freeze
from evaluation.dataset import allocate_sources, sha256
from evaluation.final import EngineRequest, RoomEngineExpectations, run_final
from roomcraft_schema import (
    CatalogueItem,
    CheckPolicy,
    Plan,
    Point,
    ProductSnapshot,
    Room,
    SolveLimits,
    VerificationContext,
)


@pytest.fixture
def prepared(tmp_path: Path) -> tuple[Path, freeze.FreezeIndex, RoomEngineExpectations]:
    root = tmp_path.resolve() / "private"
    split = allocate_sources("authored-final-runner-tests-only")
    case = {
        "id": "fixture_room",
        "kind": "room",
        "partition": "held_out",
        "source_group": split.held_out[0],
        "origin": "dataset_derived_synthetic",
        "input_path": "test/room.json",
        "expected_path": "test/expected.json",
        "provenance_path": "test/provenance.json",
        "budgets_cents": [25000, 50000, 90000],
    }
    dev = {
        "id": "authored_dev",
        "kind": "wish",
        "partition": "dev",
        "source_group": "authored_dev",
        "origin": "authored_language",
        "input_path": "dev/wish.json",
        "expected_path": "dev/expected.json",
        "provenance_path": "dev/provenance.json",
    }
    wish = {
        **dev,
        "id": "authored_test",
        "partition": "held_out",
        "source_group": "authored_test",
        "input_path": "language/wish.json",
        "expected_path": "language/expected.json",
        "provenance_path": "language/provenance.json",
    }
    index = freeze.FreezeIndex(scope="partial", source_split=split, cases=[dev, case, wish])
    room = Room(
        schema_version="1.0",
        id="fixture_room",
        revision=1,
        ceiling_height_cm=250,
        outline=[Point(x_cm=x, y_cm=y) for x, y in [(0, 0), (300, 0), (300, 300), (0, 300)]],
        openings=[
            {
                "id": "entry",
                "kind": "door",
                "wall": 3,
                "offset_cm": 20,
                "width_cm": 80,
                "hinge": "start",
                "swing": "outward",
            }
        ],
    )
    product = ProductSnapshot(
        w_cm=50,
        d_cm=50,
        height_cm=75,
        front_clearance_cm=0,
        price_cents=10000,
        delivery_fee_cents=0,
        price_checked_at="2026-11-28",
    )
    requests = []
    for budget in case["budgets_cents"]:
        context = VerificationContext(
            policy=CheckPolicy(
                id="test_policy",
                walkway_width_cm=60,
                window_clearance_cm=60,
                radiator_clearance_cm=10,
                allowed_rotations=[0, 90, 180, 270],
            ),
            budget_cents=budget,
            catalogue_snapshot="authored-test-only",
            products={"fixture": product},
            required_item_ids=["item"],
            access_sides={"item": ["front"]},
            entrance_id="entry",
        )
        selection = Plan(
            schema_version="1.0",
            id="fixture_plan",
            room_id=room.id,
            room_revision=room.revision,
            catalogue_snapshot=context.catalogue_snapshot,
            budget_cents=budget,
            items=[
                CatalogueItem(
                    id="item",
                    source="catalogue",
                    product_id="fixture",
                    snapshot=product,
                    role="must_have",
                    priority=1,
                )
            ],
        )
        requests.append(
            EngineRequest(
                budget_cents=budget,
                selection=selection,
                context=context,
                acceptable_outcomes=["verified"],
            )
        )
    expected = RoomEngineExpectations(requests=requests)
    for row in index.cases:
        values = {
            row.input_path: {"room": room.model_dump(mode="json")}
            if row.kind == "room"
            else {"text": "Authored test-only wish " + row.id},
            row.expected_path: expected.model_dump(mode="json")
            if row.kind == "room"
            else {"labels": "not graded by engine runner"},
            row.provenance_path: {
                "source": "Authored temporary unit fixture; no dataset was read."
            },
        }
        for relative, value in values.items():
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(value))
    return root, index, expected


def _run(prepared: tuple, output: Path, *, digest: str | None = None, **options: object) -> dict:
    root, index, _ = prepared
    if digest is None:
        digest = freeze.seal(root, index)
    return run_final(
        root,
        root / freeze.MANIFEST_NAME,
        expected_sha256=digest,
        final_evaluation_request="authored temporary test request only",
        limits=SolveLimits(time_limit_s=2, max_candidates=20),
        output=output,
        **options,
    )


def _rows(output: Path) -> list[dict]:
    return [json.loads(line) for line in (output / "requests.jsonl").read_text().splitlines()]


def test_request_guard_precedes_all_file_reads(monkeypatch: pytest.MonkeyPatch) -> None:
    def forbidden(*args: object, **kwargs: object) -> None:
        pytest.fail("No file access before the final team request assertion")

    monkeypatch.setattr(final, "_code_identity", forbidden)
    monkeypatch.setattr(freeze, "_read", forbidden)
    with pytest.raises(PermissionError, match="explicit team"):
        run_final(
            Path("missing"),
            Path("missing.json"),
            expected_sha256="unread",
            final_evaluation_request="  ",
            limits=SolveLimits(time_limit_s=1, max_candidates=1),
            output=Path("also-unread"),
        )


def test_complete_authored_run_preserves_scope_bytes_labels_and_denominators(
    prepared: tuple, tmp_path: Path
) -> None:
    root, index, _ = prepared
    output = tmp_path / "evidence"
    summary = _run(prepared, output)
    assert summary["room_budget_slots"] == summary["evaluated_slots"] == 3
    assert (
        summary["k1_engine_validity_of_released"] == summary["k2_engine_plan_found_all_slots"] == 1
    )
    assert summary["inventory_scope"] == "partial"
    assert summary["unevaluated_language_cases"] == 1
    assert summary["full_proposal_kpi_claim"] is None
    assert summary["production_k6_time_or_cost"] is None
    assert summary["outcome_label_mismatches"] == 0
    assert summary["evidence_valid"]
    run = json.loads((output / "run.json").read_text())
    assert run["manifest_sha256"] == sha256((output / "frozen-manifest.json").read_bytes())
    assert run["final_evaluation_request"] == "authored temporary test request only"
    assert run["limits"]["max_candidates"] == 20
    assert run["code_identity_before"]["source_hashes"]["evaluation/final.py"]
    for case in index.cases:
        if case.partition == "held_out":
            for path in (case.input_path, case.expected_path, case.provenance_path):
                assert (output / "sealed-artifacts" / path).read_bytes() == (
                    root / path
                ).read_bytes()
    assert all(row["expectation_matches"] for row in _rows(output))


@pytest.mark.parametrize("artifact", ["input_path", "expected_path", "provenance_path"])
def test_tampering_fails_before_engine_or_output(
    prepared: tuple, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, artifact: str
) -> None:
    root, index, _ = prepared
    digest = freeze.seal(root, index)
    (root / getattr(index.cases[1], artifact)).write_text('{"tampered":true}')

    def forbidden(*args: object, **kwargs: object) -> None:
        pytest.fail("No engine execution after integrity failure")

    monkeypatch.setattr(final, "evaluate_case", forbidden)
    with pytest.raises(ValueError, match="frozen artifact changed"):
        _run(prepared, tmp_path / "evidence", digest=digest)
    assert not (tmp_path / "evidence").exists()


def test_manifest_digest_refuses_before_payloads(
    prepared: tuple, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, index, _ = prepared
    freeze.seal(root, index)
    original = freeze._read
    opened = []

    def watched(root: Path, relative: str) -> tuple:
        opened.append(relative)
        return original(root, relative)

    monkeypatch.setattr(freeze, "_read", watched)
    with pytest.raises(ValueError, match="independently recorded digest"):
        _run(prepared, tmp_path / "evidence", digest="sha256:" + "0" * 64)
    assert opened == [freeze.MANIFEST_NAME]


def test_runner_consumes_verified_bytes_without_reopening_after_mutation(
    prepared: tuple, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, index, _ = prepared
    digest = freeze.seal(root, index)
    original = final.load_verified_frozen
    path = index.cases[1].input_path
    before = (root / path).read_bytes()

    def replace_after_capture(*args: object, **kwargs: object) -> freeze.VerifiedFrozenBytes:
        snapshot = original(*args, **kwargs)
        (root / path).write_text('{"changed_after_verification":true}')
        return snapshot

    monkeypatch.setattr(final, "load_verified_frozen", replace_after_capture)
    summary = _run(prepared, tmp_path / "evidence", digest=digest)
    assert summary["independently_valid_released_plans"] == 3
    assert (tmp_path / "evidence" / "sealed-artifacts" / path).read_bytes() == before
    assert (root / path).read_bytes() != before


def test_no_current_dev_file_is_opened(prepared: tuple, tmp_path: Path) -> None:
    root, index, _ = prepared
    digest = freeze.seal(root, index)
    for path in (
        index.cases[0].input_path,
        index.cases[0].expected_path,
        index.cases[0].provenance_path,
    ):
        (root / path).unlink()
    assert _run(prepared, tmp_path / "evidence", digest=digest)["evaluated_slots"] == 3


@pytest.mark.parametrize("problem", ["unknown_contract", "wrong_budgets", "bad_room_reference"])
def test_invalid_frozen_cases_keep_every_budget_slot(
    prepared: tuple, tmp_path: Path, problem: str
) -> None:
    root, index, expected = prepared
    data = expected.model_dump(mode="json")
    if problem == "unknown_contract":
        data = {"old_labels": "needs human review before a new freeze"}
    elif problem == "wrong_budgets":
        data["requests"][0]["budget_cents"] = 24999
    else:
        for request in data["requests"]:
            request["selection"]["room_revision"] = 2
    (root / index.cases[1].expected_path).write_text(json.dumps(data))
    summary = _run(prepared, tmp_path / "evidence")
    assert summary["room_budget_slots"] == summary["not_evaluated_or_error_slots"] == 3
    assert summary["k2_engine_plan_found_all_slots"] == 0
    assert summary["k1_engine_validity_of_released"] is None
    assert len(_rows(tmp_path / "evidence")) == 3


def test_engine_failures_and_missing_substitutions_remain_in_denominator(
    prepared: tuple, tmp_path: Path
) -> None:
    root, index, expected = prepared
    for request in expected.requests:
        product = request.context.products["fixture"].model_copy(update={"w_cm": 400, "d_cm": 400})
        request.context.products["fixture"] = product
        request.selection.items[0].snapshot = product
    (root / index.cases[1].expected_path).write_text(expected.model_dump_json())
    summary = _run(prepared, tmp_path / "evidence")
    assert summary["room_budget_slots"] == summary["evaluated_slots"] == 3
    assert summary["outcomes_all_slots"] == {"needs_substitution": 3}
    assert summary["k2_engine_plan_found_all_slots"] == 0
    assert summary["outcome_label_mismatches"] == 3
    assert summary["model_calls"] == summary["api_cost_eur_engine_only"] == 0


def test_stale_independent_recheck_cannot_count_success(
    prepared: tuple, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    original = final.evaluate_case

    def stale(case: final.BenchmarkCase) -> final.CaseResult:
        result = original(case)
        result.independent_recheck.context_hash = "sha256:" + "0" * 64
        return result

    monkeypatch.setattr(final, "evaluate_case", stale)
    summary = _run(prepared, tmp_path / "evidence")
    assert summary["released_plans"] == summary["release_gate_or_evidence_failures"] == 3
    assert summary["independently_valid_released_plans"] == 0
    assert all(row["state"] == "evaluation_error" for row in _rows(tmp_path / "evidence"))
    assert len(list((tmp_path / "evidence" / "raw-results").glob("*.json"))) == 3


def test_runtime_input_mutation_cannot_count_success(
    prepared: tuple, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    original = final.evaluate_case

    def mutate(case: final.BenchmarkCase) -> final.CaseResult:
        result = original(case)
        case.context.budget_cents += 1
        return result

    monkeypatch.setattr(final, "evaluate_case", mutate)
    summary = _run(prepared, tmp_path / "evidence")
    assert summary["independently_valid_released_plans"] == 0
    assert summary["not_evaluated_or_error_slots"] == 3


def test_code_changes_mark_evidence_invalid(
    prepared: tuple, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    identities = iter([{"runtime": "before"}, {"runtime": "after"}])
    monkeypatch.setattr(final, "_code_identity", lambda: next(identities))
    summary = _run(prepared, tmp_path / "evidence")
    assert not summary["code_unchanged_during_run"]
    assert not summary["evidence_valid"]
    assert summary["k1_engine_validity_of_released"] is None
    assert summary["k2_engine_plan_found_all_slots"] is None


def test_evidence_directory_cannot_be_overwritten(
    prepared: tuple, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    output = tmp_path / "evidence"
    _run(prepared, output)

    def forbidden(*args: object, **kwargs: object) -> None:
        pytest.fail("Reject existing output before reopening sealed inputs")

    monkeypatch.setattr(final, "load_verified_frozen", forbidden)
    with pytest.raises(ValueError, match="must be new"):
        _run(prepared, output, digest="not-opened")


def test_verified_snapshot_mapping_is_immutable_and_capture_limit_is_enforced(
    prepared: tuple, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, index, _ = prepared
    digest = freeze.seal(root, index)
    snapshot = freeze.load_verified_frozen(
        root,
        root / freeze.MANIFEST_NAME,
        expected_sha256=digest,
        final_evaluation_request="authored temporary test only",
    )
    with pytest.raises(TypeError):
        snapshot.held_out_bytes[index.cases[1].input_path] = b"replacement"
    monkeypatch.setattr(freeze, "MAX_CAPTURE_BYTES", 1)
    with pytest.raises(ValueError, match="memory limit"):
        freeze.load_verified_frozen(
            root,
            root / freeze.MANIFEST_NAME,
            expected_sha256=digest,
            final_evaluation_request="authored temporary test only",
        )
    assert freeze.verify_frozen(
        root,
        root / freeze.MANIFEST_NAME,
        expected_sha256=digest,
        final_evaluation_request="authored temporary test only",
    )


def test_cli_requires_request_and_writes_authored_evidence(
    prepared: tuple, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, index, _ = prepared
    digest = freeze.seal(root, index)
    args = [
        "final",
        "--root",
        str(root),
        "--manifest",
        str(root / freeze.MANIFEST_NAME),
        "--expected-sha256",
        digest,
        "--output",
        str(tmp_path / "evidence"),
        "--final-evaluation-request",
        "",
    ]
    monkeypatch.setattr("sys.argv", args)
    assert final.main() == 1
    args[-1] = "authored temporary test only"
    assert final.main() == 0


def test_unexpected_engine_error_preserves_all_slots(
    prepared: tuple, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken(case: final.BenchmarkCase) -> final.CaseResult:
        raise RuntimeError("authored test-only engine fault")

    monkeypatch.setattr(final, "evaluate_case", broken)
    summary = _run(prepared, tmp_path / "evidence")
    assert summary["room_budget_slots"] == summary["not_evaluated_or_error_slots"] == 3
    assert summary["independently_valid_released_plans"] == 0
    assert all(row["error_type"] == "RuntimeError" for row in _rows(tmp_path / "evidence"))


def test_invalid_trusted_input_is_not_engine_success(prepared: tuple, tmp_path: Path) -> None:
    root, index, expected = prepared
    for request in expected.requests:
        request.context.access_sides = {}
    (root / index.cases[1].expected_path).write_text(expected.model_dump_json())
    summary = _run(prepared, tmp_path / "evidence")
    assert summary["engine_invalid_input_slots"] == 3
    assert summary["k2_engine_plan_found_all_slots"] == 0
    assert summary["released_plans"] == 0


def test_unlabelled_outcomes_remain_ungraded(prepared: tuple, tmp_path: Path) -> None:
    root, index, expected = prepared
    for request in expected.requests:
        request.acceptable_outcomes = None
    (root / index.cases[1].expected_path).write_text(expected.model_dump_json())
    summary = _run(prepared, tmp_path / "evidence")
    assert summary["adjudicated_outcome_slots"] == 0
    assert summary["independently_valid_released_plans"] == 3
    assert all(row["expectation_matches"] is None for row in _rows(tmp_path / "evidence"))


def test_cli_failure_counts_always_produce_exit_one(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "sys.argv",
        [
            "final",
            "--root",
            "unused",
            "--manifest",
            "unused.json",
            "--expected-sha256",
            "unused",
            "--final-evaluation-request",
            "authored test only",
            "--output",
            "unused-output",
        ],
    )
    # Large failure counts must not become an OS exit code that wraps back to zero.
    monkeypatch.setattr(
        final,
        "run_final",
        lambda *args, **kwargs: {
            "evidence_valid": True,
            "not_evaluated_or_error_slots": 256,
            "release_gate_or_evidence_failures": 0,
            "engine_error_slots": 0,
            "engine_invalid_input_slots": 0,
            "outcome_label_mismatches": 0,
        },
    )
    assert final.main() == 1
