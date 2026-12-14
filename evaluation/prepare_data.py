"""Offline data preparation: allocate sources, import only dev rooms, validate the dev set."""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

from .dataset import (
    DATASET_URL,
    REVISION,
    DevelopmentRoom,
    SourceSplit,
    adapt_development_room,
    allocate_sources,
    sha256,
)


def write_immutable(path: Path, content: str) -> None:
    """Publish exact UTF-8 bytes without platform newline conversion or changed-byte overwrite."""
    raw = content.encode("utf-8")
    if path.exists():
        if path.read_bytes() != raw:
            raise ValueError(f"existing artifact differs: {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, name = tempfile.mkstemp(dir=path.parent, prefix="data-", suffix=".tmp")
    temporary = Path(name)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(raw)
            handle.flush()
            os.fsync(handle.fileno())
        try:
            os.link(temporary, path)
        except FileExistsError:
            if path.read_bytes() != raw:
                raise ValueError(f"concurrent artifact differs: {path}") from None
    finally:
        temporary.unlink(missing_ok=True)


def fetch_source(source: str, filename: str, cache: Path, split: SourceSplit) -> Path:
    """Fetch an allocated dev NPZ at the exact revision; cache receipts bind URL and bytes."""
    split = SourceSplit.model_validate(split.model_dump())
    if source not in split.dev or filename not in {"boxes.npz", "shell.npz"}:
        raise ValueError("only allocated development source archives may be fetched")
    return _fetch_allocated_source(source, filename, cache)


def _fetch_allocated_source(source: str, filename: str, cache: Path) -> Path:
    """Acquisition after a caller-specific partition gate; never called by evaluation."""
    url = f"{DATASET_URL}/resolve/{REVISION}/layouts/{source}/{filename}"
    path = cache / source / filename
    return _fetch_receipted(url, path)


def _fetch_receipted(url: str, path: Path) -> Path:
    """Bound immutable remote data and retain URL, acquisition time and exact bytes digest."""
    receipt_path = path.with_suffix(".receipt.json")
    if any(candidate.is_symlink() for candidate in (path, receipt_path, *path.parents)):
        raise ValueError("source archive/receipt paths cannot use symlinks")
    receipt = json.loads(receipt_path.read_text()) if receipt_path.exists() else None
    if path.exists() and receipt is not None:
        if (
            receipt["url"] != url
            or path.stat().st_size > 2_000_000
            or (sha256(path.read_bytes()) != receipt["sha256"])
        ):
            raise ValueError("cached source does not match its acquisition receipt")
        return path
    request = urllib.request.Request(url, headers={"User-Agent": "RoomCraft research data adapter"})
    with urllib.request.urlopen(request, timeout=25) as response:
        content = response.read(2_000_001)
    if len(content) > 2_000_000:
        raise ValueError("source download exceeds 2 MB")
    if receipt is not None and (receipt["url"] != url or receipt["sha256"] != sha256(content)):
        raise ValueError("refetched immutable source differs from the acquisition receipt")
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, name = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    temporary = Path(name)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(content)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
    if receipt is None:
        receipt = {
            "url": url,
            "sha256": sha256(content),
            "retrieved_at": datetime.now(UTC).isoformat(),
        }
        write_immutable(receipt_path, json.dumps(receipt, indent=2) + "\n")
    return path


def validate_development(directory: Path, split: SourceSplit) -> list[DevelopmentRoom]:
    """Check allocation before opening records; held-out paths cannot enter the dev reader."""
    split = SourceSplit.model_validate(split.model_dump())
    paths = {path.stem: path for path in directory.glob("*.json")}
    if set(paths) != set(split.dev):
        raise ValueError("development files must match the source allocation exactly")
    records = []
    for source in split.dev:
        path = paths[source]
        if path.is_symlink() or path.stat().st_size > 1_000_000:
            raise ValueError("development records must be bounded regular files")
        record = DevelopmentRoom.model_validate_json(path.read_text())
        if record.source_id != source or record.room.id != "hf_" + source.split("_")[0]:
            raise ValueError("development record identity differs from its allocation")
        if set(record.source_hashes) != {"boxes.npz", "shell.npz"}:
            raise ValueError("both source archives need recorded hashes")
        records.append(record)
    return records


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    allocate = commands.add_parser("allocate")
    allocate.add_argument("--seed", default="roomcraft-development-v1")
    allocate.add_argument("--held-out-count", type=int, default=20)
    allocate.add_argument("--output", type=Path, default=Path("evaluation/data/source-split.json"))
    for command in ("import-dev", "validate-dev"):
        sub = commands.add_parser(command)
        sub.add_argument("--split", type=Path, default=Path("evaluation/data/source-split.json"))
        sub.add_argument("--directory", type=Path, default=Path("evaluation/data/dev"))
        if command == "import-dev":
            sub.add_argument("--cache", type=Path, default=Path(".roomcraft-cache/dataset-npz"))
    args = parser.parse_args()
    try:
        if args.command == "allocate":
            split = allocate_sources(args.seed, held_out_count=args.held_out_count)
            write_immutable(args.output, split.model_dump_json(indent=2) + "\n")
            print(
                f"Allocated {len(split.dev)} dev and {len(split.held_out)} held-out source IDs; "
                "no held-out contents read or frozen."
            )
            return 0
        split = SourceSplit.model_validate_json(args.split.read_text())
        if args.command == "import-dev":

            def acquire(source: str) -> str:
                boxes = fetch_source(source, "boxes.npz", args.cache, split)
                shell = fetch_source(source, "shell.npz", args.cache, split)
                record = adapt_development_room(source, boxes, shell, split)
                write_immutable(
                    args.directory / (source + ".json"), record.model_dump_json(indent=2) + "\n"
                )
                return source

            with ThreadPoolExecutor(max_workers=4) as pool:
                for source in pool.map(acquire, split.dev):
                    print("Imported dev:", source, flush=True)
        records = validate_development(args.directory, split)
        print(f"Validated {len(records)} development rooms; held-out contents untouched.")
        return 0
    except (ValueError, OSError, KeyError) as exc:
        print(f"Data preparation failed ({type(exc).__name__}): {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
