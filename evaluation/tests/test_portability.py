"""Authored round trips and local Git checkouts; no Windows or live evaluation claim."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

from evaluation import alternatives, dataset, freeze
from evaluation.dataset import allocate_sources, read_regular_bytes, sha256
from evaluation.prepare_data import write_immutable
from evaluation.tests.test_alternatives_evaluation import _catalogue, _target

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(params=[False, True], ids=["native-flags", "without-posix-flags"])
def optional_flags(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> None:
    if request.param:
        for flag in ("O_NOFOLLOW", "O_NONBLOCK"):
            monkeypatch.delattr(os, flag, raising=False)


def test_immutable_writer_preserves_utf8_lf_and_refuses_newline_replacement(tmp_path: Path) -> None:
    path = tmp_path / "unicode.json"
    content = '{"text": "München — 木"}\n'
    write_immutable(path, content)
    write_immutable(path, content)
    assert path.read_bytes() == content.encode("utf-8")
    path.write_bytes(content.replace("\n", "\r\n").encode("utf-8"))
    with pytest.raises(ValueError, match="differs"):
        write_immutable(path, content)
    assert b"\r\n" in path.read_bytes()


def test_binary_reader_keeps_all_bytes_at_bound(tmp_path: Path, optional_flags: None) -> None:
    path = tmp_path / "raw.bin"
    raw = b"line\r\nnext\x1a\xff"
    path.write_bytes(raw)
    assert read_regular_bytes(path, max_bytes=len(raw)) == raw
    with pytest.raises(ValueError, match="bounded regular"):
        read_regular_bytes(path, max_bytes=len(raw) - 1)


@pytest.mark.parametrize("kind", ["directory", "fifo", "symlink", "parent-symlink"])
def test_special_files_rejected_before_open(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, optional_flags: None, kind: str
) -> None:
    path = tmp_path / "input"
    if kind == "directory":
        path.mkdir()
    elif kind == "fifo":
        if not hasattr(os, "mkfifo"):
            pytest.skip("FIFO creation is unavailable on this platform")
        os.mkfifo(path)
    else:
        target = tmp_path / "real"
        target.mkdir()
        (target / "file").write_bytes(b"authored")
        try:
            path.symlink_to(
                target if kind == "parent-symlink" else target / "file",
                target_is_directory=kind == "parent-symlink",
            )
        except (OSError, NotImplementedError) as exc:
            pytest.skip(f"Symlink creation is unavailable: {exc}")
        if kind == "parent-symlink":
            path /= "file"

    def unexpected(*args: object, **kwargs: object) -> int:
        pytest.fail("special file must be rejected before opening")

    monkeypatch.setattr(dataset.os, "open", unexpected)
    with pytest.raises(ValueError, match="symlink|bounded regular"):
        read_regular_bytes(path, max_bytes=100)


def test_reader_rejects_regular_file_replacement_during_open(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, optional_flags: None
) -> None:
    path = tmp_path / "original"
    replacement = tmp_path / "replacement"
    path.write_bytes(b"original")
    replacement.write_bytes(b"different")
    original_open = os.open

    def replace_and_open(name: Path, flags: int) -> int:
        replacement.replace(path)
        return original_open(name, flags)

    monkeypatch.setattr(dataset.os, "open", replace_and_open)
    with pytest.raises(ValueError, match="changed"):
        read_regular_bytes(path, max_bytes=100)


def test_reader_bounds_growth_after_stat(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, optional_flags: None
) -> None:
    path = tmp_path / "growing"
    path.write_bytes(b"one")
    original_fstat = os.fstat

    def grow_after_stat(descriptor: int) -> os.stat_result:
        result = original_fstat(descriptor)
        with path.open("ab") as stream:
            stream.write(b"too much")
        return result

    monkeypatch.setattr(dataset.os, "fstat", grow_after_stat)
    with pytest.raises(ValueError, match="size limit"):
        read_regular_bytes(path, max_bytes=3)


def test_authored_freeze_writer_reader_round_trip(tmp_path: Path, optional_flags: None) -> None:
    cases = [
        freeze.EvaluationCase(
            id=partition,
            partition=partition,
            kind="wish",
            source_group=partition,
            origin="authored_language",
            input_path=f"{partition}/input.json",
            expected_path=f"{partition}/expected.json",
            provenance_path=f"{partition}/provenance.json",
        )
        for partition in ("dev", "held_out")
    ]
    index = freeze.FreezeIndex(
        scope="partial", source_split=allocate_sources("authored-portability"), cases=cases
    )
    for case in cases:
        for name, value in (
            (case.input_path, {"text": "München — authored " + case.id}),
            (case.expected_path, {"style_tags": ["wood"]}),
            (case.provenance_path, {"source": "Authored test only; no human study"}),
        ):
            write_immutable(tmp_path / name, json.dumps(value, ensure_ascii=False) + "\n")
    digest = freeze.seal(tmp_path, index)
    manifest_path = tmp_path / freeze.MANIFEST_NAME
    assert sha256(manifest_path.read_bytes()) == digest
    verified = freeze.verify_frozen(
        tmp_path,
        manifest_path,
        expected_sha256=digest,
        final_evaluation_request="Authored portability unit test only",
    )
    assert verified.index == index
    assert len(verified.files) == 6


def test_authored_alternatives_writer_reader_round_trip(
    tmp_path: Path, optional_flags: None
) -> None:
    catalogue = _catalogue()
    target, vectors = _target(catalogue)
    for name, model in (("catalogue", catalogue), ("target", target), ("vectors", vectors)):
        write_immutable(tmp_path / f"{name}.json", model.model_dump_json(indent=2) + "\n")
    registry = alternatives.DevelopmentRegistry(
        partition="dev",
        purpose="authored_smoke",
        provenance="Authored test fixtures only",
        catalogue_path="catalogue.json",
        vectors_path="vectors.json",
        as_of=vectors.vectors[next(iter(vectors.vectors))].created_at,
        targets=[alternatives.RegisteredTarget(id="first", input_path="target.json")],
    )
    registry_path = tmp_path / "registry.json"
    write_immutable(registry_path, registry.model_dump_json(indent=2) + "\n")
    output = tmp_path / "run"
    run = alternatives.run_development(registry_path, output)
    manifest = json.loads((output / "manifest.json").read_bytes())
    assert all("\\" not in name for name in manifest["files"])
    assert "grades/first.json" in manifest["files"]
    assert all("\\" not in name for name in manifest["code_after"]["source_hashes"])
    for name, digest in manifest["files"].items():
        assert sha256(alternatives._bytes(output / name)) == digest
    ratings = tmp_path / "ratings.json"
    batch = alternatives.RatingBatch(
        version="alternative-style-ratings-1",
        run_sha256=run["run_sha256"],
        purpose="authored_smoke",
        rater_ids=["authored_rater"],
        ratings=[],
    )
    write_immutable(ratings, batch.model_dump_json(indent=2) + "\n")
    score = alternatives.score_ratings(output, run["run_sha256"], ratings)
    assert score["registered_targets"] == 1
    assert score["received_ratings"] == 0
    assert score["purpose"] == "authored_smoke"


def test_published_bytes_survive_git_autocrlf_checkout(tmp_path: Path) -> None:
    paths = (
        subprocess.check_output(
            [
                "git",
                "ls-files",
                "-z",
                "evaluation/evidence",
                "evaluation/data",
                ":(glob)evaluation/*.py",
                "evaluation/prompts",
                "pyproject.toml",
                "uv.lock",
            ],
            cwd=ROOT,
        )
        .decode()
        .split("\0")
    )
    originals = {name: (ROOT / name).read_bytes() for name in paths if name}
    originals[".gitattributes"] = (ROOT / ".gitattributes").read_bytes()
    originals["control.txt"] = b"control\nline\n"
    for name, raw in originals.items():
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)

    def git(*args: str) -> bytes:
        return subprocess.check_output(["git", *args], cwd=tmp_path, stderr=subprocess.PIPE)

    git("init", "--quiet")
    git("config", "core.autocrlf", "true")
    git("config", "core.safecrlf", "false")
    git("add", ".")
    for name in originals:
        (tmp_path / name).unlink()
    git("checkout-index", "--all", "--force")
    # The unprotected control proves this checkout actually performed CRLF conversion.
    assert (tmp_path / "control.txt").read_bytes() == b"control\r\nline\r\n"
    for name, raw in originals.items():
        if name not in {".gitattributes", "control.txt"}:
            assert (tmp_path / name).read_bytes() == raw, name
    publication = json.loads((tmp_path / "evaluation/evidence/publication.json").read_bytes())
    for export in publication["exports"]:
        for name, identity in export["files"].items():
            raw = (tmp_path / "evaluation/evidence" / export["directory"] / name).read_bytes()
            assert sha256(raw) == identity["published_sha256"]
