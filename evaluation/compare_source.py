"""Audit original dev layouts and retain a separate quantized product-checker diagnostic."""

from __future__ import annotations

import argparse
import json
import math
import platform
import subprocess
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

from pydantic import Field, ValidationError

from roomcraft_schema import (
    CheckPolicy,
    CheckReport,
    ItemPlacement,
    OwnedItem,
    OwnedRef,
    Placement,
    Plan,
    Room,
    VerificationContext,
)
from roomcraft_schema.common import StrictModel
from roomcraft_solver.checker import verify_plan

from .dataset import (
    DATASET_URL,
    REVISION,
    DevelopmentRoom,
    SourceSplit,
    _read_npz_bytes,
    adapt_development_room,
    sha256,
)
from .prepare_data import validate_development, write_immutable
from .source_audit import (
    SPECIFICATION_HASHES,
    OriginalLayout,
    SourceAudit,
    SourceWindow,
    audit_source,
    source_bounds,
)

ROOT = Path(__file__).resolve().parents[1]


class Comparison(StrictModel):
    source_id: str
    source_audit: SourceAudit | None = None
    source_error: str | None = None
    quantized_report: CheckReport | None = None
    quantized_room: Room | None = None
    quantized_plan: Plan | None = None
    quantized_context: VerificationContext | None = None
    quantized_error: str | None = None
    quantized_unrepresentable: str | None = None
    excluded_elevated_items: list[int] = Field(default_factory=list)


class UnrepresentableLayout(ValueError):
    """An explicitly rounded source layout cannot enter the current product schema."""


def load_original(record: DevelopmentRoom, cache: Path, split: SourceSplit) -> OriginalLayout:
    """Refuse held-out IDs before reading; bind raw archives to the committed dev derivative."""
    split = SourceSplit.model_validate(split.model_dump())
    record = DevelopmentRoom.model_validate(record.model_dump())
    if record.source_id not in split.dev or record.source_id in split.held_out:
        raise ValueError("only allocated development layouts may be compared")
    paths = [cache / record.source_id / name for name in ("boxes.npz", "shell.npz")]
    for path in paths:
        if any(part.is_symlink() for part in (path, *path.parents)):
            raise ValueError("source cache cannot contain symlink paths")
        if not path.is_file() or path.stat().st_size > 2_000_000:
            raise ValueError("source cache requires bounded regular files")
    if adapt_development_room(record.source_id, *paths, split) != record:
        raise ValueError("development derivative differs from its pinned raw sources")
    archives = []
    for path in paths:
        with path.open("rb") as handle:
            content = handle.read(2_000_001)
        if sha256(content) != record.source_hashes[path.name]:
            raise ValueError("source bytes differ from the recorded digest")
        archives.append(_read_npz_bytes(content))
    boxes, shell = archives
    vertices = boxes["floor_plan_vertices"]
    return OriginalLayout(
        source_id=record.source_id,
        bounds_m=(
            float(vertices[:, 0].min()),
            float(vertices[:, 2].min()),
            float(vertices[:, 0].max()),
            float(vertices[:, 2].max()),
        ),
        ceiling_m=float(boxes["ceiling_height"]),
        door_centre_m=tuple(boxes["door_centre"].tolist()),
        door_width_m=float(boxes["door_width"]),
        window_sill_m=float(shell["window_sill"]),
        windows=[
            SourceWindow(wall=int(wall), centre_m=centre, width_m=width)
            for wall, centre, width in shell["windows"]
        ],
        items=record.source_items,
    )


def quantized_fixture(
    layout: OriginalLayout, record: DevelopmentRoom
) -> tuple[Room, Plan, VerificationContext]:
    """Explicit geometry-only test fixture, never catalogue/ownership facts or solver input.

    Floor-standing source items become fixed test-owned inputs to exercise the real checker
    without inventing product prices. The original records remain unchanged. Elevations cannot
    be represented by the product schema, so their IDs are retained separately in the result.
    """
    if layout.source_id != record.source_id:
        raise ValueError("source layout and derivative IDs differ")
    floor_items = [item for item in layout.items if item.support == "floor"]
    if not floor_items:
        raise UnrepresentableLayout("no floor-standing items to compare")
    if any(item.domain_rotation is None for item in floor_items):
        raise UnrepresentableLayout(
            "non-cardinal floor orientation cannot enter the product schema"
        )
    owned = []
    for item in floor_items:
        a, b, c, d = source_bounds(item)
        x, z = (
            math.floor((a - layout.bounds_m[0]) * 100),
            math.floor((b - layout.bounds_m[1]) * 100),
        )
        w = math.ceil((c - layout.bounds_m[0]) * 100) - x
        depth = math.ceil((d - layout.bounds_m[1]) * 100) - z
        if item.domain_rotation in (90, 270):
            w, depth = depth, w
        owned.append(
            OwnedItem(
                id=f"source_{item.index}",
                label=f"SOURCE TEST FIXTURE: {item.category}",
                w_cm=w,
                d_cm=depth,
                height_cm=math.ceil((item.centre_m[1] + item.half_extents_m[1]) * 100),
                front_clearance_cm=0,
                mode="fixed",
                placement=Placement(x_cm=x, y_cm=z, rotation=item.domain_rotation),
            )
        )
    room = Room.model_validate({**record.room.model_dump(), "owned_items": owned})
    context = VerificationContext(
        policy=CheckPolicy(
            id="source_diagnostic_v1",
            walkway_width_cm=50,
            window_clearance_cm=60,
            radiator_clearance_cm=0,
            allowed_rotations=[0, 90, 180, 270],
        ),
        budget_cents=0,
        catalogue_snapshot="offline_source_geometry_no_commerce",
        products={},
        required_item_ids=[item.id for item in owned],
        entrance_id="entry",
        access_sides={item.id: ["front"] for item in owned},
    )
    plan = Plan(
        schema_version="1.0",
        id="original_layout_diagnostic",
        room_id=room.id,
        room_revision=room.revision,
        catalogue_snapshot=context.catalogue_snapshot,
        budget_cents=0,
        items=[OwnedRef(id=item.id, source="owned", owned_item_id=item.id) for item in owned],
        placements=[ItemPlacement(item=item.id, **item.placement.model_dump()) for item in owned],
    )
    return room, plan, context


def compare(record: DevelopmentRoom, cache: Path, split: SourceSplit) -> Comparison:
    """Preserve source failures, unrepresentable inputs and stricter-checker findings separately."""
    result = Comparison(source_id=record.source_id)
    try:
        layout = load_original(record, cache, split)
        result.source_audit = audit_source(layout)
    except Exception as exc:
        # Offline evidence boundary: retain unexpected failures and continue the denominator.
        result.source_error = type(exc).__name__ + ": " + str(exc)
        return result
    result.excluded_elevated_items = [
        item.index for item in layout.items if item.support != "floor"
    ]
    try:
        room, plan, context = quantized_fixture(layout, record)
    except (ValidationError, UnrepresentableLayout) as exc:
        result.quantized_unrepresentable = type(exc).__name__ + ": " + str(exc)
        return result
    except Exception as exc:
        result.quantized_error = type(exc).__name__ + ": " + str(exc)
        return result
    try:
        result.quantized_room, result.quantized_plan, result.quantized_context = room, plan, context
        result.quantized_report = verify_plan(room, plan, context)
    except Exception as exc:
        result.quantized_error = type(exc).__name__ + ": " + str(exc)
    return result


def summarize(results: list[Comparison]) -> dict:
    """Every room remains in the denominator; missing/error checks cannot count as passing."""
    findings = Counter(f.code for r in results if r.source_audit for f in r.source_audit.findings)
    quantized = Counter(
        v.code for r in results if r.quantized_report for v in r.quantized_report.violations
    )
    return {
        "scope": "original_source_development_comparison",
        "rooms": len(results),
        "source_rule_passes": sum(bool(r.source_audit and r.source_audit.passed) for r in results),
        "source_errors": sum(r.source_error is not None for r in results),
        "source_findings": dict(findings),
        "items": sum(r.source_audit.item_count for r in results if r.source_audit),
        "windows": sum(r.source_audit.window_count for r in results if r.source_audit),
        "quantized_checks": sum(r.quantized_report is not None for r in results),
        "quantized_passes": sum(
            bool(r.quantized_report and r.quantized_report.passed) for r in results
        ),
        "quantized_errors": sum(r.quantized_error is not None for r in results),
        "quantized_unrepresentable": sum(r.quantized_unrepresentable is not None for r in results),
        "quantized_violations": dict(quantized),
        "quantized_input_issues": dict(
            Counter(
                i.code
                for r in results
                if r.quantized_report
                for i in r.quantized_report.input_issues
            )
        ),
        "elevated_items_excluded_from_quantized_check": sum(
            len(r.excluded_elevated_items) for r in results
        ),
        "limitations": [
            "Development source boxes only, not held-out or physical K1 and not mesh validation.",
            "Source access samples vertices/nearest entry with any-side targets and exemptions.",
            "Source door audit samples 13 angles and 3 radii, without a continuous guarantee.",
            "Product diagnostic rounds footprints outward and rooms inward; excludes elevations; "
            "requires front access for every included item.",
            "Product diagnostic excludes operational clearances, purchases and commercial checks.",
            "No source rules or tolerances are used by the production release checker.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", type=Path, default=ROOT / "evaluation/data/source-split.json")
    parser.add_argument("--rooms", type=Path, default=ROOT / "evaluation/data/dev")
    parser.add_argument("--cache", type=Path, default=ROOT / ".roomcraft-cache/dataset-npz")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    split = SourceSplit.model_validate_json(args.split.read_text(encoding="utf-8"))
    records = validate_development(args.rooms, split)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    directory = args.output or ROOT / "artifacts/evaluation" / ("source-" + stamp)
    directory.mkdir(parents=True, exist_ok=False)
    manifest = {
        "scope": "original_source_development_comparison",
        "started_at": stamp,
        "python": platform.python_version(),
        "git_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT)
        .decode()
        .strip(),
        "git_dirty": bool(subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT)),
        "allocation": split.model_dump(),
        "specification_sources": {
            f"{DATASET_URL}/resolve/{REVISION}/{path}": digest
            for path, digest in SPECIFICATION_HASHES.items()
        },
        "inputs": {
            record.source_id: {
                "derivative": sha256(record.model_dump_json().encode()),
                "archives": record.source_hashes,
            }
            for record in records
        },
        "code_hashes": {
            path.relative_to(ROOT).as_posix(): sha256(path.read_bytes())
            for folder in ("evaluation", "solver/src", "schema/roomcraft_schema")
            for path in sorted((ROOT / folder).rglob("*.py"))
        },
    }
    write_immutable(directory / "manifest.json", json.dumps(manifest, indent=2) + "\n")
    results = []
    with (directory / "rooms.jsonl").open("x", encoding="utf-8", newline="\n") as handle:
        for record in records:
            result = compare(record, args.cache, split)
            handle.write(result.model_dump_json() + "\n")
            handle.flush()
            results.append(result)
    summary = summarize(results)
    write_immutable(directory / "summary.json", json.dumps(summary, indent=2) + "\n")
    print(json.dumps({"output": str(directory), "summary": summary}, indent=2))
    return int(summary["source_rule_passes"] != len(results) or bool(summary["quantized_errors"]))


if __name__ == "__main__":
    raise SystemExit(main())
