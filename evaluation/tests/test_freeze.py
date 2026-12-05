"""Authored temporary fixtures only: never open or seal actual held-out data."""

import json
import os
from pathlib import Path

import pytest

from evaluation import freeze
from evaluation.dataset import allocate_sources, sha256
from evaluation.freeze import EvaluationCase, FreezeIndex, seal, verify_frozen


def _case(partition: str, name: str, kind: str = "wish", **fields: object) -> dict:
    return {
        "id": name,
        "partition": partition,
        "kind": kind,
        "source_group": name,
        "origin": "authored_language",
        "input_path": f"{partition}/{name}/input.json",
        "expected_path": f"{partition}/{name}/expected.json",
        "provenance_path": f"{partition}/{name}/provenance.json",
        **fields,
    }


def _index() -> FreezeIndex:
    return FreezeIndex.model_validate(
        {
            "scope": "partial",
            "source_split": allocate_sources("freeze-tests-only"),
            "cases": [_case("dev", "dev_wish"), _case("held_out", "test_wish")],
        }
    )


def _write(root: Path, index: FreezeIndex) -> None:
    for case in index.cases:
        for path, value in (
            (case.input_path, {"text": "Authored test-only wish " + case.id}),
            (case.expected_path, {"style_tags": ["test_tag"]}),
            (case.provenance_path, {"source": "unit test, not a human study"}),
        ):
            target = root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(value))


@pytest.fixture
def data(tmp_path: Path) -> tuple[Path, FreezeIndex, Path]:
    root = tmp_path.resolve()
    index = _index()
    _write(root, index)
    return root, index, root / freeze.MANIFEST_NAME


def _verify(root: Path, output: Path, digest: str) -> freeze.FreezeManifest:
    return verify_frozen(
        root, output, expected_sha256=digest, final_evaluation_request="unit-test-only"
    )


def test_partial_freeze_preserves_bytes_and_does_not_claim_proposal_completion(data: tuple) -> None:
    root, index, output = data
    original = {p: (root / p).read_bytes() for c in index.cases for p in (c.input_path,)}
    digest = seal(root, index)
    manifest = _verify(root, output, digest)
    assert digest == sha256(output.read_bytes())
    assert manifest.index.scope == "partial"
    assert len(manifest.files) == 6
    assert original == {p: (root / p).read_bytes() for p in original}
    assert manifest.frozen_at.tzinfo is not None
    with pytest.raises(ValueError, match="already exists"):
        seal(root, index)


def test_request_required_before_any_manifest_or_held_out_read(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def unexpected(*args: object, **kwargs: object) -> None:
        pytest.fail("must refuse before opening data")

    monkeypatch.setattr(freeze, "_read", unexpected)
    with pytest.raises(PermissionError, match="explicit team"):
        verify_frozen(
            Path("missing"),
            Path("missing.json"),
            expected_sha256="anything",
            final_evaluation_request="  ",
        )


@pytest.mark.parametrize("field", ["input_path", "expected_path", "provenance_path"])
def test_frozen_artifact_changes_are_rejected(data: tuple, field: str) -> None:
    root, index, output = data
    digest = seal(root, index)
    (root / getattr(index.cases[1], field)).write_text('{"changed": true}')
    with pytest.raises(ValueError, match="frozen artifact changed"):
        _verify(root, output, digest)


def test_recorded_digest_rejects_self_consistent_manifest_rewrite(data: tuple) -> None:
    root, index, output = data
    digest = seal(root, index)
    content = json.loads(output.read_text())
    content["index"]["cases"][1]["source_group"] = "renamed"
    output.write_text(json.dumps(content))
    with pytest.raises(ValueError, match="independently recorded digest"):
        _verify(root, output, digest)


def test_verification_does_not_require_reading_current_development_inputs(data: tuple) -> None:
    root, index, output = data
    digest = seal(root, index)
    for path in (
        index.cases[0].input_path,
        index.cases[0].expected_path,
        index.cases[0].provenance_path,
    ):
        (root / path).unlink()
    assert _verify(root, output, digest).index == index


@pytest.mark.parametrize(
    "path", ["../a.json", "/a.json", "a/../b.json", "a//b.json", "./a.json", "a\\b.json", "a.txt"]
)
def test_paths_cannot_escape_or_alias(path: str) -> None:
    with pytest.raises(ValueError, match="relative JSON"):
        EvaluationCase.model_validate(_case("dev", "case", input_path=path))


@pytest.mark.parametrize("directory_link", [False, True])
def test_symlink_files_and_parents_rejected(data: tuple, directory_link: bool) -> None:
    root, index, output = data
    path = root / index.cases[1].input_path
    target = path.parent if directory_link else path
    moved = root / ("moved" if directory_link else "moved.json")
    target.rename(moved)
    target.symlink_to(moved, target_is_directory=directory_link)
    with pytest.raises(ValueError, match="symlink"):
        seal(root, index)
    assert not output.exists()


def test_fifo_rejected_without_blocking(data: tuple) -> None:
    root, index, output = data
    path = root / index.cases[1].input_path
    path.unlink()
    os.mkfifo(path)
    with pytest.raises(ValueError, match="regular file"):
        seal(root, index)


@pytest.mark.parametrize(
    "content",
    [
        b"",
        b"[]",
        b"{}",
        b"not JSON",
        b'{"x":1,"x":2}',
        b'{"x":NaN}',
        b'{"x":1e999}',
        b" " * 2_000_001,
    ],
)
def test_bad_or_oversized_artifacts_fail_before_publication(data: tuple, content: bytes) -> None:
    root, index, output = data
    (root / index.cases[1].expected_path).write_bytes(content)
    with pytest.raises(ValueError):
        seal(root, index)
    assert not output.exists()


def test_canonical_input_duplicates_cannot_be_hidden_by_json_formatting(data: tuple) -> None:
    root, index, output = data
    value = json.loads((root / index.cases[0].input_path).read_text())
    (root / index.cases[1].input_path).write_text(json.dumps(value, indent=4))
    with pytest.raises(ValueError, match="identical JSON inputs"):
        seal(root, index)


@pytest.mark.parametrize("mutation", ["source_group", "input_path", "id"])
def test_partition_overlap_fails_before_file_access(mutation: str) -> None:
    raw = _index().model_dump()
    raw["cases"][1][mutation] = raw["cases"][0][mutation]
    with pytest.raises(ValueError):
        FreezeIndex.model_validate(raw)


def test_source_allocation_cannot_be_relabelled_as_development() -> None:
    raw = _index().model_dump()
    raw["cases"][0].update(
        kind="room",
        origin="dataset_derived_synthetic",
        budgets_cents=[25000, 50000, 90000],
        source_group=raw["source_split"]["held_out"][0],
    )
    with pytest.raises(ValueError, match="pinned allocation"):
        FreezeIndex.model_validate(raw)


def _complete_index() -> dict:
    raw = _index().model_dump()
    raw.update(scope="proposal", cases=[])
    for partition in ("dev", "held_out"):
        for source in raw["source_split"][partition]:
            raw["cases"].append(
                _case(
                    partition,
                    source,
                    "room",
                    source_group=source,
                    origin="dataset_derived_synthetic",
                    budgets_cents=[25000, 50000, 90000],
                )
            )
        for kind in ("wish", "edit"):
            for number in range(20 if partition == "dev" else 40):
                raw["cases"].append(_case(partition, f"{partition}_{kind}_{number}", kind))
    for number in range(10):
        raw["cases"].append(
            _case(
                "held_out",
                f"test_only_room_{number}",
                "room",
                origin="tape_measured",
                budgets_cents=[25000, 50000, 90000],
            )
        )
    return raw


def test_proposal_inventory_counts_unique_sources_and_binds_budget_bands() -> None:
    raw = _complete_index()
    assert len(FreezeIndex.model_validate(raw).cases) == 170
    raw["cases"][-1]["source_group"] = raw["cases"][-2]["source_group"]
    with pytest.raises(ValueError, match="10 distinct"):
        FreezeIndex.model_validate(raw)


@pytest.mark.parametrize(
    "partition,kind,origin",
    [
        ("dev", "room", "dataset_derived_synthetic"),
        ("held_out", "room", "dataset_derived_synthetic"),
        ("held_out", "room", "tape_measured"),
        ("dev", "wish", "authored_language"),
        ("dev", "edit", "authored_language"),
        ("held_out", "wish", "authored_language"),
        ("held_out", "edit", "authored_language"),
    ],
)
def test_full_freeze_rejects_each_missing_required_group(
    partition: str, kind: str, origin: str
) -> None:
    raw = _complete_index()
    entry = next(
        c
        for c in raw["cases"]
        if (c["partition"], c["kind"], c["origin"]) == (partition, kind, origin)
    )
    raw["cases"].remove(entry)
    with pytest.raises(ValueError, match="proposal freeze needs"):
        FreezeIndex.model_validate(raw)


@pytest.mark.parametrize(
    "budgets",
    [
        [25000, 50000],
        [30000, 50000, 90000],
        [25000, 70001, 90000],
        [25000, 50000, 70000],
        [True, 50000, 90000],
    ],
)
def test_bad_room_budget_bands_rejected(budgets: list) -> None:
    with pytest.raises(ValueError):
        EvaluationCase.model_validate(
            _case(
                "held_out",
                "room",
                "room",
                origin="tape_measured",
                budgets_cents=budgets,
            )
        )


def test_edit_without_initial_context_cannot_be_sealed(data: tuple) -> None:
    root, index, output = data
    index.cases[1].kind = "edit"
    with pytest.raises(ValueError, match="initial context"):
        seal(root, index)
    path = root / index.cases[1].input_path
    path.write_text(json.dumps({"text": "Pin the desk", "context": {"plan_id": "test"}}))
    assert _verify(root, output, seal(root, index))


def test_room_inputs_use_actual_shared_room_validation(data: tuple) -> None:
    root, index, output = data
    raw = index.model_dump()
    raw["cases"][1].update(kind="room", origin="tape_measured", budgets_cents=[29999, 70000, 70001])
    index = FreezeIndex.model_validate(raw)
    with pytest.raises(ValueError):
        seal(root, index)
    room = {
        "schema_version": "1.0",
        "id": "test_room",
        "revision": 1,
        "ceiling_height_cm": 250,
        "outline": [{"x_cm": x, "y_cm": y} for x, y in [(0, 0), (300, 0), (300, 300), (0, 300)]],
    }
    (root / index.cases[1].input_path).write_text(json.dumps({"room": room}))
    assert _verify(root, output, seal(root, index))


def test_resealing_refuses_before_any_data_read(
    data: tuple, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, index, _ = data
    seal(root, index)

    def unexpected(*args: object, **kwargs: object) -> None:
        pytest.fail("must not reopen frozen data through the preparation command")

    monkeypatch.setattr(freeze, "_read", unexpected)
    with pytest.raises(ValueError, match="already exists"):
        seal(root, index)


def test_cli_seal_and_authorized_integrity_check(
    data: tuple, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    root, index, output = data
    index_path = root / "index.json"
    index_path.write_text(index.model_dump_json())
    monkeypatch.setattr(
        "sys.argv", ["freeze", "seal", "--root", str(root), "--index", str(index_path)]
    )
    assert freeze.main() == 0
    digest = sha256(output.read_bytes())
    assert digest in capsys.readouterr().out
    args = [
        "freeze",
        "verify",
        "--root",
        str(root),
        "--manifest",
        str(output),
        "--expected-sha256",
        digest,
        "--final-evaluation-request",
        "",
    ]
    monkeypatch.setattr("sys.argv", args)
    assert freeze.main() == 1
    assert "explicit team" in capsys.readouterr().err
    args[-1] = "unit-test-only"
    assert freeze.main() == 0
    assert "no evaluation was run" in capsys.readouterr().out


@pytest.mark.parametrize("mutation", ["missing", "duplicate", "unexpected"])
def test_inventory_requires_exact_file_coverage(data: tuple, mutation: str) -> None:
    root, index, output = data
    seal(root, index)
    raw = json.loads(output.read_text())
    if mutation == "missing":
        raw["files"].pop()
    elif mutation == "duplicate":
        raw["files"].append(raw["files"][0])
    else:
        raw["files"][0]["path"] = "unexpected.json"
    with pytest.raises(ValueError):
        freeze.FreezeManifest.model_validate(raw)
