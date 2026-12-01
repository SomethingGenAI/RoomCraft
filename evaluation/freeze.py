"""Offline test-set sealing; never used by the application or development runner."""

from __future__ import annotations

import argparse
import json
import os
import stat
import sys
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from types import MappingProxyType
from typing import Annotated, Literal

from pydantic import Field, StrictInt, field_validator, model_validator

from roomcraft_schema import Room
from roomcraft_schema.common import StrictModel

from .dataset import Digest, SourceSplit, sha256
from .prepare_data import write_immutable

MAX_BYTES = 2_000_000
MANIFEST_NAME = "freeze-manifest.json"
MAX_CAPTURE_BYTES = 128_000_000
RelativePath = Annotated[str, Field(min_length=1, max_length=240)]


class EvaluationCase(StrictModel):
    id: str = Field(pattern=r"^[a-zA-Z0-9_-]{1,100}$")
    partition: Literal["dev", "held_out"]
    kind: Literal["room", "wish", "edit"]
    source_group: str = Field(min_length=1, max_length=100)
    origin: Literal["dataset_derived_synthetic", "tape_measured", "authored_language"]
    input_path: RelativePath
    expected_path: RelativePath
    provenance_path: RelativePath
    budgets_cents: list[Annotated[StrictInt, Field(gt=0)]] = Field(default_factory=list)

    @field_validator("input_path", "expected_path", "provenance_path")
    @classmethod
    def _relative_json(cls, value: str) -> str:
        path = PurePosixPath(value)
        if (
            path.is_absolute()
            or ".." in path.parts
            or str(path) != value
            or "\\" in value
            or path.suffix != ".json"
        ):
            raise ValueError("artifacts require normalized relative JSON paths")
        return value

    @model_validator(mode="after")
    def _kind_contract(self) -> EvaluationCase:
        if (self.kind == "room") == (self.origin == "authored_language"):
            raise ValueError("case kind and origin disagree")
        if self.kind == "room":
            if len(self.budgets_cents) != 3:
                raise ValueError("each room needs exactly three budgets")
            low, middle, high = sorted(self.budgets_cents)
            if not (low < 30000 <= middle <= 70000 < high):
                raise ValueError("room budgets must cover the three proposal bands")
        elif self.budgets_cents:
            raise ValueError("language cases do not declare room budgets")
        return self


class FreezeIndex(StrictModel):
    version: Literal["evaluation-index-1"] = "evaluation-index-1"
    scope: Literal["partial", "proposal"]
    source_split: SourceSplit
    cases: list[EvaluationCase] = Field(min_length=2, max_length=2000)

    @model_validator(mode="after")
    def _isolation_and_coverage(self) -> FreezeIndex:
        if len({case.id for case in self.cases}) != len(self.cases):
            raise ValueError("case IDs must be unique")
        groups: dict[str, tuple[str, str, str]] = {}
        paths: dict[str, str] = {}
        for case in self.cases:
            identity = (case.partition, case.kind, case.origin)
            if groups.setdefault(case.source_group, identity) != identity:
                raise ValueError("source groups cannot cross partitions, kinds or origins")
            for path in (case.input_path, case.expected_path, case.provenance_path):
                if paths.setdefault(path, case.partition) != case.partition:
                    raise ValueError("artifact paths cannot cross partitions")
            if case.origin == "dataset_derived_synthetic":
                allocated = getattr(self.source_split, case.partition)
                if case.source_group not in allocated:
                    raise ValueError("synthetic source does not match the pinned allocation")
        if {case.partition for case in self.cases} != {"dev", "held_out"}:
            raise ValueError("both partitions must be declared")
        if self.scope == "proposal":
            counts = Counter(groups.values())
            for identity, minimum in (
                (("dev", "room", "dataset_derived_synthetic"), 20),
                (("held_out", "room", "dataset_derived_synthetic"), 20),
                (("held_out", "room", "tape_measured"), 10),
                (("dev", "wish", "authored_language"), 20),
                (("dev", "edit", "authored_language"), 20),
                (("held_out", "wish", "authored_language"), 40),
                (("held_out", "edit", "authored_language"), 40),
            ):
                if counts[identity] < minimum:
                    raise ValueError(f"proposal freeze needs {minimum} distinct {identity} groups")
        return self


class FrozenFile(StrictModel):
    path: RelativePath
    byte_count: Annotated[StrictInt, Field(gt=0, le=MAX_BYTES)]
    sha256: Digest
    canonical_sha256: Digest


class FreezeManifest(StrictModel):
    version: Literal["evaluation-freeze-1"] = "evaluation-freeze-1"
    frozen_at: datetime
    index: FreezeIndex
    files: list[FrozenFile]

    @model_validator(mode="after")
    def _complete_inventory(self) -> FreezeManifest:
        if self.frozen_at.tzinfo is None:
            raise ValueError("freeze time needs a timezone")
        expected = {
            path
            for case in self.index.cases
            for path in (case.input_path, case.expected_path, case.provenance_path)
        }
        if len({file.path for file in self.files}) != len(self.files):
            raise ValueError("duplicate frozen files")
        if {file.path for file in self.files} != expected:
            raise ValueError("manifest must bind every declared artifact exactly once")
        by_path = {file.path: file for file in self.files}
        partitions: dict[str, str] = {}
        for case in self.index.cases:
            digest = by_path[case.input_path].canonical_sha256
            if partitions.setdefault(digest, case.partition) != case.partition:
                raise ValueError("identical JSON inputs cannot cross partitions")
        return self


class RoomInput(StrictModel):
    room: Room


class LanguageInput(StrictModel):
    text: str = Field(min_length=1, max_length=20000)
    context: dict = Field(default_factory=dict)


def _object(pairs: list[tuple[str, object]]):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _invalid_constant(value: str):
    raise ValueError(f"nonfinite JSON number: {value}")


def _json_object(content: bytes) -> dict:
    value = json.loads(content, object_pairs_hook=_object, parse_constant=_invalid_constant)
    if not isinstance(value, dict) or not value:
        raise ValueError("evaluation artifacts must be nonempty JSON objects")
    # Also rejects numeric overflow such as 1e999 parsed as infinity.
    json.dumps(value, allow_nan=False)
    return value


def _read(root: Path, relative: str) -> tuple[bytes, dict]:
    EvaluationCase._relative_json(relative)
    root = root.absolute()
    path = root / relative
    if any(parent.is_symlink() for parent in (path, *path.parents)):
        raise ValueError("symlink artifacts or directories are not allowed")
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, "rb") as handle:
        info = os.fstat(handle.fileno())
        if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= MAX_BYTES:
            raise ValueError("artifact must be a bounded regular file")
        content = handle.read(MAX_BYTES + 1)
    if len(content) > MAX_BYTES:
        raise ValueError("artifact exceeds size limit")
    return content, _json_object(content)


def _fingerprint(path: str, content: bytes, value: dict) -> FrozenFile:
    canonical = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return FrozenFile(
        path=path,
        byte_count=len(content),
        sha256=sha256(content),
        canonical_sha256=sha256(canonical.encode()),
    )


def _unsealed(root: Path) -> Path:
    output = root / MANIFEST_NAME
    if output.exists() or output.is_symlink():
        raise ValueError("freeze output already exists; never reopen a sealed inventory")
    return output


def seal(root: Path, index: FreezeIndex) -> str:
    """Seal curated pre-freeze inputs. Return the manifest digest to record independently."""
    output = _unsealed(root)
    index = FreezeIndex.model_validate(index.model_dump())
    files: dict[str, FrozenFile] = {}
    for case in index.cases:
        for path in (case.input_path, case.expected_path, case.provenance_path):
            content, value = _read(root, path)
            fingerprint = _fingerprint(path, content, value)
            if path in files and files[path] != fingerprint:
                raise ValueError("artifact changed during freeze")
            files[path] = fingerprint
            if path == case.input_path:
                if case.kind == "room":
                    RoomInput.model_validate(value)
                else:
                    language = LanguageInput.model_validate(value)
                    if case.kind == "edit" and not language.context:
                        raise ValueError("edit inputs require their initial context")
    manifest = FreezeManifest(
        frozen_at=datetime.now(UTC),
        index=index,
        files=sorted(files.values(), key=lambda file: file.path),
    )
    content = manifest.model_dump_json(indent=2) + "\n"
    if len(content.encode()) > MAX_BYTES:
        raise ValueError("freeze manifest exceeds size limit")
    write_immutable(output, content)
    return sha256(content.encode())


@dataclass(frozen=True)
class VerifiedFrozenBytes:
    """Exact bytes checked against the independently recorded manifest digest."""

    manifest_bytes: bytes
    held_out_bytes: Mapping[str, bytes]


def _verify_frozen(
    root: Path,
    manifest_path: Path,
    *,
    expected_sha256: str,
    final_evaluation_request: str,
    capture: bool,
) -> tuple[FreezeManifest, VerifiedFrozenBytes]:
    """Shared gate; capture and validate the same read, never reopen for consumption."""
    if not final_evaluation_request.strip():
        raise PermissionError("an explicit team final-evaluation request is required")
    content, _ = _read(manifest_path.parent, manifest_path.name)
    if sha256(content) != expected_sha256:
        raise ValueError("freeze manifest differs from the independently recorded digest")
    manifest = FreezeManifest.model_validate_json(content)
    held_out_paths = {
        path
        for case in manifest.index.cases
        if case.partition == "held_out"
        for path in (case.input_path, case.expected_path, case.provenance_path)
    }
    captured = {}
    byte_count = 0
    for file in manifest.files:
        if file.path in held_out_paths:
            if capture and byte_count + file.byte_count > MAX_CAPTURE_BYTES:
                raise ValueError("frozen snapshot exceeds the capture memory limit")
            raw, value = _read(root, file.path)
            if _fingerprint(file.path, raw, value) != file:
                raise ValueError(f"frozen artifact changed: {file.path}")
            if capture:
                captured[file.path] = raw
                byte_count += len(raw)
    return manifest, VerifiedFrozenBytes(content, MappingProxyType(captured))


def load_verified_frozen(
    root: Path, manifest_path: Path, *, expected_sha256: str, final_evaluation_request: str
) -> VerifiedFrozenBytes:
    """Return immutable captured held-out bytes only after the complete freeze gate passes."""
    _, snapshot = _verify_frozen(
        root,
        manifest_path,
        expected_sha256=expected_sha256,
        final_evaluation_request=final_evaluation_request,
        capture=True,
    )
    return snapshot


def verify_frozen(
    root: Path, manifest_path: Path, *, expected_sha256: str, final_evaluation_request: str
) -> FreezeManifest:
    """Read held-out bytes only for a team-requested evaluation; verify before consumption."""
    manifest, _ = _verify_frozen(
        root,
        manifest_path,
        expected_sha256=expected_sha256,
        final_evaluation_request=final_evaluation_request,
        capture=False,
    )
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    freeze = commands.add_parser("seal")
    freeze.add_argument("--root", type=Path, required=True)
    freeze.add_argument("--index", type=Path, required=True)
    verify = commands.add_parser("verify")
    verify.add_argument("--root", type=Path, required=True)
    verify.add_argument("--manifest", type=Path, required=True)
    verify.add_argument("--expected-sha256", required=True)
    verify.add_argument("--final-evaluation-request", required=True)
    args = parser.parse_args()
    try:
        if args.command == "seal":
            _unsealed(args.root)
            _, value = _read(args.index.parent, args.index.name)
            index = FreezeIndex.model_validate(value)
            digest = seal(args.root, index)
            print(f"Sealed {index.scope} inventory; record this digest independently: {digest}")
        else:
            manifest = verify_frozen(
                args.root,
                args.manifest,
                expected_sha256=args.expected_sha256,
                final_evaluation_request=args.final_evaluation_request,
            )
            print(f"Verified {manifest.index.scope} freeze; no evaluation was run.")
        return 0
    except (OSError, ValueError, RecursionError) as exc:
        print(f"Freeze operation failed ({type(exc).__name__}): {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
