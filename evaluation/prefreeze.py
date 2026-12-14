"""Explicit unsealed held-out preparation; no solver, scorer, provider or freeze calls."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

from roomcraft_api.catalogue import validate_catalogue
from roomcraft_schema.catalogue import CatalogueFile

from .dataset import (
    DATASET_URL,
    REVISION,
    SourceRoom,
    SourceSplit,
    _adapt_source_room,
    sha256,
)
from .freeze import MANIFEST_NAME, EvaluationCase
from .prepare_data import _fetch_allocated_source, _fetch_receipted, write_immutable
from .room_requests import prepare_requests, validate_request_contexts
from .synthetic_scenarios import (
    BUDGETS,
    PreparationPlan,
    PreparedRoom,
    Recipe,
    augment,
    coverage,
    make_plan,
    validate_plan,
)


def require_unsealed(root: Path) -> None:
    """Inspect seal/path metadata only, before any actual held-out file/network access."""
    root = root.absolute()
    for parent in (root, *root.parents):
        if parent.is_symlink():
            raise PermissionError("preparation roots cannot use symlinks")
        manifest = parent / MANIFEST_NAME
        if manifest.exists() or manifest.is_symlink():
            raise PermissionError("sealed inventory cannot be reopened for preparation")
        if parent.name == "private" and parent.parent.name == "docs" and parent.exists():
            if next(parent.rglob(MANIFEST_NAME), None) is not None:
                raise PermissionError("a private inventory is already sealed; stop preparation")


def fetch_prefreeze_source(source: str, filename: str, root: Path, split: SourceSplit) -> Path:
    """Separate held-out acquisition gate; the development fetcher remains dev-only."""
    require_unsealed(root)
    split = SourceSplit.model_validate(split.model_dump())
    if (
        source not in split.held_out
        or source in split.dev
        or filename not in {"boxes.npz", "shell.npz"}
    ):
        raise PermissionError("preparation may fetch only allocated held-out NPZ archives")
    return _fetch_allocated_source(source, filename, root / "raw")


def adapt_prefreeze_source(source: str, root: Path, split: SourceSplit) -> SourceRoom:
    """Bounded schema preparation, never checker/solver evaluation."""
    require_unsealed(root)
    split = SourceSplit.model_validate(split.model_dump())
    if source not in split.held_out or source in split.dev:
        raise PermissionError("source is not allocated to held-out preparation")
    return _adapt_source_room(
        source,
        root / "raw" / source / "boxes.npz",
        root / "raw" / source / "shell.npz",
        partition="held_out",
    )


def prepare(plan: PreparationPlan, root: Path, catalogue: CatalogueFile, as_of: datetime) -> dict:
    """Prepare actual records privately; preserve errors/unknown truth without replacement."""
    require_unsealed(root)
    plan = validate_plan(plan)
    assessed = validate_catalogue(
        catalogue,
        as_of=as_of,
        postal_code="80331",
        fulfilment_mode="self_transport",
        bed_access_profile="single_left",
    )
    write_immutable(root / "preparation-plan.json", plan.model_dump_json(indent=2) + chr(10))
    write_immutable(root / "catalogue.json", catalogue.model_dump_json(indent=2) + chr(10))
    licence_path = _fetch_receipted(
        f"{DATASET_URL}/resolve/{REVISION}/asset_licences.csv", root / "raw" / "asset_licences.csv"
    )
    with licence_path.open(newline="") as handle:
        licence_rows = list(csv.DictReader(handle))
    records, failures, request_failures, inventory = [], [], [], []

    def acquire(recipe: Recipe) -> PreparedRoom:
        for filename in ("boxes.npz", "shell.npz"):
            fetch_prefreeze_source(recipe.source_id, filename, root, plan.source_split)
        source = adapt_prefreeze_source(recipe.source_id, root, plan.source_split)
        return augment(source, recipe)

    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [(recipe, pool.submit(acquire, recipe)) for recipe in plan.recipes]
        for recipe, future in futures:
            try:
                record = future.result()
                require_unsealed(root)
                directory = root / "cases" / recipe.source_id
                write_immutable(
                    directory / "prepared.json", record.model_dump_json(indent=2) + chr(10)
                )
                write_immutable(
                    directory / "input.json",
                    json.dumps({"room": record.room.model_dump(mode="json")}, indent=2) + chr(10),
                )
                provenance = {
                    "source_id": recipe.source_id,
                    "source_revision": REVISION,
                    "source_hashes": record.source.source_hashes,
                    "source_url": record.source.source_url,
                    "licence": record.source.licence,
                    "adapter_version": record.source.adapter_version,
                    "authored_changes": record.authored_changes,
                    "recipe": recipe.model_dump(),
                    "human_review": "pending",
                    "measurement_claim": "synthetic, not measured",
                    "prepared_source_record_hash": sha256(
                        record.model_dump_json(indent=2).encode() + bytes([10])
                    ),
                    "catalogue_snapshot": assessed.snapshot_id,
                    "attribution": "Synthetic Bedroom Layouts by Spatial1ntelligence; "
                    "furniture source Amazon Berkeley Objects (ABO), CC BY 4.0.",
                    "licence_url": "https://creativecommons.org/licenses/by/4.0/",
                }
                write_immutable(
                    directory / "provenance.json", json.dumps(provenance, indent=2) + chr(10)
                )
                records.append(record)
                try:
                    expected = prepare_requests(record, catalogue, assessed)
                    validate_request_contexts(record.room, expected)
                    write_immutable(
                        directory / "expected.json", json.dumps(expected, indent=2) + chr(10)
                    )
                    inventory.append(
                        EvaluationCase(
                            id="synthetic_" + recipe.source_id.split("_")[0],
                            partition="held_out",
                            kind="room",
                            source_group=recipe.source_id,
                            origin="dataset_derived_synthetic",
                            input_path=f"cases/{recipe.source_id}/input.json",
                            expected_path=f"cases/{recipe.source_id}/expected.json",
                            provenance_path=f"cases/{recipe.source_id}/provenance.json",
                            budgets_cents=list(BUDGETS),
                        ).model_dump(mode="json")
                    )
                except ValueError as exc:
                    request_failures.append({"source_id": recipe.source_id, "reason": str(exc)})
            except (OSError, ValueError, KeyError) as exc:
                failures.append(
                    {"source_id": recipe.source_id, "reason": str(exc), "type": type(exc).__name__}
                )
    report = {
        "version": "synthetic-prefreeze-progress-1",
        "plan_hash": sha256(plan.model_dump_json().encode()),
        "allocated": 30,
        "source_derived_records_prepared": len(records),
        "numeric_requests_prepared": (len(records) - len(request_failures)) * 3,
        "reviewed": 0,
        "frozen": 0,
        "evaluated": 0,
        "coverage": coverage(records),
        "source_or_conversion_failures": failures,
        "request_preparation_failures": request_failures,
        "catalogue_eligibility_as_of": as_of.isoformat(),
        "missing": [
            "10 tape-measured rooms",
            "40 human-written wishes",
            "40 supplied edits",
            "human expectations/review",
            "two later edit-execution raters",
            "team-accessible private custody",
            "final freeze and evaluation",
        ],
        "limitations": [
            "Deliberate authored quotas, not empirical housing distribution",
            "Styles are scenario labels, not human wishes",
            "Engine selection fixtures are not end-to-end AI-selection results",
            "Unknown feasibility retained; preparation makes no KPI claims",
        ],
    }
    write_immutable(
        root / "index-fragment.json",
        json.dumps(
            {
                "status": "unsealed_synthetic_fragment_not_a_complete_freeze_index",
                "source_split": plan.source_split.model_dump(),
                "cases": inventory,
            },
            indent=2,
        )
        + chr(10),
    )
    used_assets = {item.asset_id for record in records for item in record.source.source_items}
    retained_licences = [row for row in licence_rows if row.get("model_id") in used_assets]
    if {row["model_id"] for row in retained_licences} != used_assets:
        raise ValueError("source furniture attribution has missing asset rows; preserve gap")
    write_immutable(
        root / "attribution.json",
        json.dumps(
            {
                "dataset": DATASET_URL,
                "revision": REVISION,
                "licence": "CC BY 4.0",
                "attribution": "Synthetic Bedroom Layouts by Spatial1ntelligence; "
                "furniture source ABO.",
                "licence_url": "https://creativecommons.org/licenses/by/4.0/",
                "upstream_asset_table_sha256": sha256(licence_path.read_bytes()),
                "changes": "Source-derived synthetic room variants; "
                "authored changes retained per case.",
                "assets": retained_licences,
            },
            indent=2,
        )
        + chr(10),
    )
    # Progress is a derived report; previous attempt reports remain separately inspectable.
    report_path = (
        root / f"progress-{sha256(json.dumps(report, sort_keys=True).encode())[7:19]}.json"
    )
    write_immutable(report_path, json.dumps(report, indent=2) + chr(10))
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    allocate = commands.add_parser("plan")
    allocate.add_argument(
        "--existing", type=Path, default=Path("evaluation/data/source-split.json")
    )
    allocate.add_argument("--output", type=Path, required=True)
    ingest = commands.add_parser("prepare")
    ingest.add_argument("--plan", type=Path, required=True)
    ingest.add_argument("--root", type=Path, required=True)
    ingest.add_argument("--catalogue", type=Path, required=True)
    ingest.add_argument("--as-of", type=datetime.fromisoformat, required=True)
    args = parser.parse_args()
    try:
        if args.command == "plan":
            plan = make_plan(SourceSplit.model_validate_json(args.existing.read_text()))
            write_immutable(args.output, plan.model_dump_json(indent=2) + chr(10))
            print("Allocated 30 sources; fixed 12/10/8 recipes before source access.")
        else:
            # CLI must keep actual artifacts under the existing ignored participant-data root.
            require_unsealed(args.root)
            private_root = (Path(__file__).resolve().parents[1] / "docs" / "private").resolve()
            root = args.root.resolve()
            if not root.is_relative_to(private_root):
                raise PermissionError("actual held-out preparation must use ignored docs/private")
            report = prepare(
                PreparationPlan.model_validate_json(args.plan.read_text()),
                root,
                CatalogueFile.model_validate_json(args.catalogue.read_text()),
                args.as_of,
            )
            print(json.dumps(report, indent=2))
            return int(
                bool(
                    report["source_or_conversion_failures"]
                    or report["request_preparation_failures"]
                )
            )
        return 0
    except (OSError, ValueError) as exc:
        print(f"Preparation failed ({type(exc).__name__}): {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
