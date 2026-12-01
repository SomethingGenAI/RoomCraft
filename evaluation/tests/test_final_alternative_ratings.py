"""Authored temporary final outputs and invented ratings only; no human/frozen records."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from evaluation import alternatives, final_internal
from evaluation import final_alternative_ratings as ratings
from evaluation.dataset import sha256
from evaluation.tests.test_final_internal import prepared as prepare_internal
from evaluation.tests.test_final_internal import run as run_internal


@pytest.fixture(scope="module")
def recorded(tmp_path_factory: pytest.TempPathFactory) -> Path:
    root = tmp_path_factory.mktemp("authored-final-rating-run").resolve()
    prepared = prepare_internal.__wrapped__(root)
    _, output = run_internal(prepared, root)
    return output


@pytest.fixture
def run_directory(recorded: Path, tmp_path: Path) -> Path:
    destination = tmp_path / "captured-run"
    shutil.copytree(recorded, destination)
    return destination


def _json(path: Path) -> dict:
    return json.loads(path.read_bytes())


def _write(path: Path, value: object) -> None:
    path.write_bytes(alternatives._encoded(value))


def _batch(run_directory: Path, path: Path) -> Path:
    rows = _json(run_directory / "alternatives.json")
    batch = {
        "version": "alternative-style-ratings-1",
        "run_sha256": sha256((run_directory / "manifest.json").read_bytes()),
        "purpose": "authored_smoke",
        "rater_ids": ["invented_a", "invented_b"],
        "ratings": [
            {
                "target_id": row["target_id"],
                "rank": offer["rank"],
                "offer_sha256": offer["offer_sha256"],
                "rater_id": rater,
                "score": score,
            }
            for row in rows
            for offer in row["offers"]
            if offer["valid_cheaper_offer"]
            for rater, score in [("invented_a", 4), ("invented_b", 5)]
        ],
    }
    _write(path, batch)
    return path


def _score(run_directory: Path, batch: Path) -> dict:
    return ratings.score_final_ratings(
        run_directory,
        sha256((run_directory / "manifest.json").read_bytes()),
        batch,
        final_evaluation_request="Authored software tests only; no real final evaluation",
    )


def _reseal_authored_run(run_directory: Path) -> None:
    """Construct a new invented invalid-input fixture, never modify real evidence."""
    path = run_directory / "manifest.json"
    manifest = _json(path)
    manifest["files"] = {
        str(p.relative_to(run_directory)): sha256(p.read_bytes())
        for p in sorted(run_directory.rglob("*"))
        if p.is_file() and p != path
    }
    _write(path, manifest)


def test_actual_final_offers_keep_final_identity_and_distinct_product_denominator(
    run_directory: Path, tmp_path: Path
) -> None:
    batch = _batch(run_directory, tmp_path / "invented-ratings.json")
    report = _score(run_directory, batch)
    assert report["partition"] == "held_out"
    assert report["scope"] == "held_out_engine_alternative_style_ratings_only"
    assert report["inventory_scope"] == "partial"
    assert report["run_purposes"] == ["authored_smoke"]
    assert report["registered_targets"] == 3
    assert report["distinct_products_fully_rated_top_three"] == 1
    assert report["verified_offers"] == 9 and report["rating_slots"] == 18
    assert report["received_ratings"] == 18 and report["missing_rating_slots"] == 0
    assert report["mean_style_fully_rated_offers"] == 4.5
    assert report["mean_style_fully_rated_top_three_targets"] == 4.5
    assert report["rating_disagreement_offers"] == 9
    assert report["registered_top_three_coverage_complete"]
    assert not report["twenty_product_study_completed"] and not report["kpi_completion_certified"]
    assert report["source_files_sha256"] == _json(run_directory / "manifest.json")["files"]
    with pytest.raises(ValueError, match="manifest"):
        alternatives.score_ratings(run_directory, report["run_sha256"], batch)


def test_missing_rater_does_not_complete_an_offer_or_target(
    run_directory: Path, tmp_path: Path
) -> None:
    path = _batch(run_directory, tmp_path / "ratings.json")
    batch = _json(path)
    batch["ratings"].pop()
    _write(path, batch)
    report = _score(run_directory, path)
    assert report["registered_targets"] == 3 and report["rating_slots"] == 18
    assert report["fully_rated_offers"] == 8 and report["partly_rated_offers"] == 1
    assert report["missing_rating_slots"] == 1
    assert report["fully_rated_top_three_targets"] == 2
    assert not report["rating_coverage_complete"]
    assert not report["registered_top_three_coverage_complete"]


def test_no_ratings_keeps_all_slots_undefined_scores(run_directory: Path, tmp_path: Path) -> None:
    path = _batch(run_directory, tmp_path / "ratings.json")
    batch = _json(path)
    batch["ratings"] = []
    _write(path, batch)
    report = _score(run_directory, path)
    assert report["missing_rating_slots"] == 18 and report["fully_rated_offers"] == 0
    assert report["mean_style_fully_rated_offers"] is None
    assert report["mean_style_fully_rated_top_three_targets"] is None
    assert not report["registered_top_three_coverage_complete"]


def test_gate_precedes_every_run_rating_or_identity_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def forbidden(*args: object, **kwargs: object) -> None:
        pytest.fail("read occurred before authorization")

    monkeypatch.setattr(alternatives, "_bytes", forbidden)
    monkeypatch.setattr(ratings, "_identity", forbidden)
    with pytest.raises(PermissionError):
        ratings.score_final_ratings(
            tmp_path, "bad", tmp_path / "ratings.json", final_evaluation_request=" "
        )


def test_wrong_manifest_digest_precedes_other_evidence_or_ratings(
    run_directory: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    original = alternatives._bytes

    def only_manifest(path: Path) -> bytes:
        assert path == run_directory / "manifest.json"
        return original(path)

    monkeypatch.setattr(alternatives, "_bytes", only_manifest)
    with pytest.raises(ValueError, match="digest"):
        ratings.score_final_ratings(
            run_directory,
            "sha256:" + "a" * 64,
            Path("never-read.json"),
            final_evaluation_request="Authored test only",
        )


@pytest.mark.parametrize(
    "relative",
    [
        "summary.json",
        "alternatives.json",
        "slots.jsonl",
        "slots/room_0_budget_0.json",
        "alternatives/room_0_budget_0_target_0/grade.json",
        "alternatives/room_0_budget_0_target_0/raw.json",
        "frozen/room.json",
    ],
)
def test_any_changed_captured_file_is_rejected_before_rating_read(
    run_directory: Path, relative: str
) -> None:
    path = run_directory / relative
    path.write_bytes(path.read_bytes() + b" ")
    with pytest.raises(ValueError, match="changed"):
        _score(run_directory, Path("not-opened.json"))


@pytest.mark.parametrize(
    "mutation",
    [
        "duplicate_rating",
        "duplicate_rater",
        "unknown_rater",
        "unknown_target",
        "changed_offer",
        "wrong_run",
        "provided_purpose",
    ],
)
def test_bad_rating_identity_or_purpose_refused(
    run_directory: Path, tmp_path: Path, mutation: str
) -> None:
    path = _batch(run_directory, tmp_path / "ratings.json")
    batch = _json(path)
    if mutation == "duplicate_rating":
        batch["ratings"].append(batch["ratings"][0])
    if mutation == "duplicate_rater":
        batch["rater_ids"].append("invented_a")
    if mutation == "unknown_rater":
        batch["ratings"][0]["rater_id"] = "outsider"
    if mutation == "unknown_target":
        batch["ratings"][0]["target_id"] = "unknown"
    if mutation == "changed_offer":
        batch["ratings"][0]["offer_sha256"] = "sha256:" + "a" * 64
    if mutation == "wrong_run":
        batch["run_sha256"] = "sha256:" + "a" * 64
    if mutation == "provided_purpose":
        batch["purpose"] = "provided_ratings"
    _write(path, batch)
    with pytest.raises(ValueError):
        _score(run_directory, path)


@pytest.mark.parametrize(
    "mutation", ["summary", "grade", "offer", "missing_grade", "original_code"]
)
def test_rebound_but_internally_inconsistent_authored_run_refused(
    run_directory: Path, mutation: str
) -> None:
    if mutation == "summary":
        path = run_directory / "summary.json"
        data = _json(path)
        data["alternatives"]["registered_targets"] += 1
        _write(path, data)
    elif mutation == "grade":
        path = run_directory / "alternatives/room_0_budget_0_target_0/grade.json"
        data = _json(path)
        data["source_product_id"] = "different"
        _write(path, data)
    elif mutation == "offer":
        path = run_directory / "alternatives.json"
        rows = _json(path)
        rows[0]["offers"][0]["offer_sha256"] = "sha256:" + "a" * 64
        _write(path, rows)
        _write(run_directory / "alternatives/room_0_budget_0_target_0/grade.json", rows[0])
    elif mutation == "missing_grade":
        (run_directory / "alternatives/room_0_budget_0_target_0/grade.json").unlink()
    else:
        path = run_directory / "run.json"
        data = _json(path)
        data["code_before"] = {}
        _write(path, data)
    _reseal_authored_run(run_directory)
    with pytest.raises((ValueError, KeyError)):
        _score(run_directory, Path("never-read.json"))


@pytest.mark.parametrize("mutation", ["purpose", "provenance", "registration", "unknown"])
def test_rebound_slot_and_summary_cannot_contradict_frozen_settings(
    run_directory: Path, tmp_path: Path, mutation: str
) -> None:
    slots = [json.loads(line) for line in (run_directory / "slots.jsonl").read_bytes().splitlines()]
    rows = _json(run_directory / "alternatives.json")
    if mutation == "purpose":
        for slot in slots:
            slot["purpose"] = "provided_evidence"
    elif mutation == "provenance":
        slots[0]["provenance"] = "Contradictory authored test statement"
    else:
        slots[0]["registered_alternative_targets"] = []
        rows = rows[1:]
        if mutation == "unknown":
            slots[0]["alternative_registration"] = "unknown"
    for slot in slots:
        _write(run_directory / f"slots/{slot['slot_id']}.json", slot)
    (run_directory / "slots.jsonl").write_text("".join(json.dumps(slot) + "\n" for slot in slots))
    _write(run_directory / "alternatives.json", rows)
    summary = final_internal.summarize(slots, rows, evidence_valid=True)
    summary["purposes"] = sorted({slot["purpose"] for slot in slots if "purpose" in slot})
    _write(run_directory / "summary.json", summary)
    _reseal_authored_run(run_directory)
    path = _batch(run_directory, tmp_path / "invented-ratings.json")
    if mutation == "purpose":
        batch = _json(path)
        batch["purpose"] = "provided_ratings"
        _write(path, batch)
    with pytest.raises(ValueError, match="differs from frozen settings"):
        _score(run_directory, path)


@pytest.mark.parametrize(
    "mutation",
    ["configuration", "limits", "room", "context", "source", "engine_input", "engine_output"],
)
def test_target_cannot_contradict_frozen_facts_or_captured_engine_source(
    run_directory: Path, mutation: str
) -> None:
    path = run_directory / "alternatives/room_0_budget_0_target_0/input.json"
    envelope = _json(path)
    target = envelope["target"]
    if mutation == "configuration":
        envelope["configuration_sha256"] = "sha256:" + "0" * 64
    elif mutation == "limits":
        target["limits"]["max_products"] += 1
    elif mutation == "room":
        target["room"]["revision"] += 1
    elif mutation == "context":
        target["context"]["budget_cents"] += 1
    elif mutation == "source":
        target["source"]["id"] = "changed_source"
    elif mutation == "engine_input":
        source_path = run_directory / "source/engine-inputs/fixture__25000.json"
        source = _json(source_path)
        source["limits"]["random_seed"] += 1
        _write(source_path, source)
    else:
        source_path = run_directory / "source/raw-results/fixture__25000.json"
        source = _json(source_path)
        source["recovery"]["attempts"][-1]["result"]["plan"]["id"] = "changed_source"
        _write(source_path, source)
    _write(path, envelope)
    _reseal_authored_run(run_directory)
    with pytest.raises(ValueError, match="differs from"):
        _score(run_directory, Path("never-read.json"))


@pytest.mark.parametrize("mutation", ["settings", "duplicate_budget", "invalid_expected"])
def test_invalid_frozen_settings_preserve_known_and_unknown_denominators(
    tmp_path: Path, mutation: str
) -> None:
    prepared = prepare_internal.__wrapped__(tmp_path)
    root, _, provenance = prepared
    if mutation == "settings":
        del provenance["internal_checks"]["alternatives"]["catalogue"]
    elif mutation == "duplicate_budget":
        requests = provenance["internal_checks"]["requests"]
        requests[1]["budget_cents"] = requests[0]["budget_cents"]
    else:
        _write(root / "expected.json", {"authored_invalid": True})
    _write(root / "provenance.json", provenance)
    _, run = run_internal(prepared, tmp_path)
    report = _score(run, _batch(run, tmp_path / "invented-ratings.json"))
    expected_targets = 1 if mutation == "duplicate_budget" else 3
    assert report["registered_targets"] == expected_targets
    assert report["slots_with_unknown_target_registration"] == 3 - expected_targets
    assert report["run_alternative_summary"]["target_states"] == {
        "invalid_registration": expected_targets
    }
    assert not report["registered_top_three_coverage_complete"]


@pytest.mark.parametrize("mutation", ["rank", "product", "digest", "target"])
def test_shared_arithmetic_rejects_duplicate_offer_or_target_identities(
    run_directory: Path, tmp_path: Path, mutation: str
) -> None:
    batch = alternatives.RatingBatch.model_validate(
        _json(_batch(run_directory, tmp_path / "ratings.json"))
    )
    rows = _json(run_directory / "alternatives.json")
    if mutation == "target":
        rows.append(rows[0])
    else:
        key = {"rank": "rank", "product": "product_id", "digest": "offer_sha256"}[mutation]
        rows[0]["offers"][1][key] = rows[0]["offers"][0][key]
    with pytest.raises(ValueError, match="duplicate"):
        alternatives._score_rating_rows(rows, batch)


def test_actual_failed_targets_remain_registered_without_invented_ratings(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    prepared = prepare_internal.__wrapped__(tmp_path)

    def fail(*args: object, **kwargs: object) -> None:
        raise RuntimeError("Authored test failure")

    monkeypatch.setattr(final_internal, "find_similar_for_less", fail)
    _, run = run_internal(prepared, tmp_path)
    report = _score(run, _batch(run, tmp_path / "ratings.json"))
    assert report["registered_targets"] == 3 and report["verified_offers"] == 0
    assert report["run_alternative_summary"]["target_states"] == {"evaluation_error": 3}
    assert not report["rating_coverage_complete"]
    assert not report["registered_top_three_coverage_complete"]


@pytest.mark.parametrize("failure", ["source_unavailable", "audit_failed"])
def test_failed_source_or_audit_cannot_receive_rating_credit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, failure: str
) -> None:
    prepared = prepare_internal.__wrapped__(tmp_path)
    if failure == "source_unavailable":
        monkeypatch.setattr(final_internal, "_evaluate_room", lambda *a, **kw: [])
    else:
        original = final_internal.find_similar_for_less

        def changed(*args: object, **kwargs: object) -> object:
            result = original(*args, **kwargs)
            args[1].budget_cents += 1
            return result

        monkeypatch.setattr(final_internal, "find_similar_for_less", changed)
    _, run = run_internal(prepared, tmp_path)
    path = _batch(run, tmp_path / "invented-ratings.json")
    batch = _json(path)
    batch["ratings"] = []
    _write(path, batch)
    report = _score(run, path)
    assert report["registered_targets"] == 3 and report["verified_offers"] == 0
    assert report["run_alternative_summary"]["target_states"] == {failure: 3}
    assert report["run_alternative_summary"]["distinct_source_products"] == 1
    assert not report["registered_top_three_coverage_complete"]
    if failure == "audit_failed":
        offer = _json(run / "alternatives.json")[0]["offers"][0]
        batch["ratings"] = [
            {
                "target_id": "room_0_budget_0_target_0",
                "rank": offer["rank"],
                "offer_sha256": offer["offer_sha256"],
                "rater_id": "invented_a",
                "score": 5,
            }
        ]
        _write(path, batch)
        with pytest.raises(ValueError, match="unverified offer"):
            _score(run, path)


def test_provided_purpose_is_retained_but_cannot_authenticate_human_work(tmp_path: Path) -> None:
    prepared = prepare_internal.__wrapped__(tmp_path)
    root, _, provenance = prepared
    # Exercise a caller assertion using invented data, not actual human evidence.
    provenance["internal_checks"]["purpose"] = "provided_evidence"
    _write(root / "provenance.json", provenance)
    _, run = run_internal(prepared, tmp_path)
    path = _batch(run, tmp_path / "invented-ratings.json")
    batch = _json(path)
    batch["purpose"] = "provided_ratings"
    _write(path, batch)
    report = _score(run, path)
    assert report["run_purposes"] == ["provided_evidence"]
    assert report["purpose"] == "provided_ratings"
    assert report["registered_top_three_coverage_complete"]
    assert not report["twenty_product_study_completed"]
    assert not report["kpi_completion_certified"]
    assert report["human_review"] == "pending"


def test_unknown_registration_not_silently_omitted_or_upgraded_to_human(tmp_path: Path) -> None:
    prepared = prepare_internal.__wrapped__(tmp_path)
    root, _, provenance = prepared
    provenance["internal_checks"]["requests"][0]["alternative_targets"] = "invalid-test-value"
    _write(root / "provenance.json", provenance)
    _, run = run_internal(prepared, tmp_path)
    path = _batch(run, tmp_path / "ratings.json")
    report = _score(run, path)
    assert report["registered_targets"] == 2
    assert report["registered_room_budget_slots"] == 3
    assert report["slots_with_unknown_target_registration"] == 1
    assert report["run_alternative_summary"]["target_states"] == {"invalid_registration": 2}
    assert not report["registered_top_three_coverage_complete"]
    batch = _json(path)
    batch["purpose"] = "provided_ratings"
    _write(path, batch)
    with pytest.raises(ValueError, match="unknown-purpose"):
        _score(run, path)


def test_captured_bytes_used_once_despite_later_disk_changes(
    run_directory: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = _batch(run_directory, tmp_path / "ratings.json")
    before = path.read_bytes()
    original = alternatives._bytes
    reads = []

    def read_then_change(path: Path) -> bytes:
        content = original(path)
        reads.append(path)
        path.write_bytes(content + b" ")
        return content

    expected = sha256((run_directory / "manifest.json").read_bytes())
    monkeypatch.setattr(alternatives, "_bytes", read_then_change)
    report = ratings.score_final_ratings(
        run_directory, expected, path, final_evaluation_request="Authored race test"
    )
    assert report["rating_file_sha256"] == sha256(before)
    assert len(reads) == len(set(reads))
    assert report["registered_top_three_coverage_complete"]


@pytest.mark.parametrize("mutation", ["code", "objects"])
def test_scoring_drift_refuses_credit(
    run_directory: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, mutation: str
) -> None:
    path = _batch(run_directory, tmp_path / "ratings.json")
    if mutation == "code":
        identities = iter([{"code": "before"}, {"code": "after"}])
        monkeypatch.setattr(ratings, "_identity", lambda: next(identities))
    else:
        original = alternatives._score_rating_rows

        def mutate(rows: list[dict], batch: alternatives.RatingBatch) -> dict:
            report = original(rows, batch)
            rows[0]["source_product_id"] = "changed"
            return report

        monkeypatch.setattr(alternatives, "_score_rating_rows", mutate)
    with pytest.raises(ValueError, match="changed during scoring"):
        _score(run_directory, path)


def test_cli_missing_ratings_reports_nonzero(
    run_directory: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture,
) -> None:
    path = _batch(run_directory, tmp_path / "ratings.json")
    data = _json(path)
    data["ratings"] = []
    _write(path, data)
    monkeypatch.setattr(
        "sys.argv",
        [
            "final_alternative_ratings",
            "--run",
            str(run_directory),
            "--expected-sha256",
            data["run_sha256"],
            "--ratings",
            str(path),
            "--final-evaluation-request",
            "Authored CLI test",
        ],
    )
    assert ratings.main() == 1
    assert json.loads(capsys.readouterr().out)["missing_rating_slots"] == 18


def test_authored_quote_options_survive_final_audit_and_rating_replay(tmp_path: Path) -> None:
    from evaluation.tests.test_alternatives_evaluation import _multi_quote_catalogue
    from evaluation.tests.test_final_internal import _prepare

    prepared = _prepare(tmp_path, _multi_quote_catalogue())
    result, output = run_internal(prepared, tmp_path)
    assert result["summary"]["alternatives"]["independently_valid_cheaper_offers"] == 9
    batch = _batch(output, tmp_path / "authored-ratings.json")
    report = _score(output, batch)
    assert report["verified_offers"] == 9 and report["fully_rated_offers"] == 9
    assert report["mean_style_fully_rated_offers"] == 4.5
    assert report["registered_top_three_coverage_complete"]
    assert not report["kpi_completion_certified"]
