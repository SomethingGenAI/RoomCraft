"""Operator maintenance: check → stage saved sources → review → preview/publish.

Offline staging resumes at the first missing result. Publication is explicit and delegates
to the existing immutable bundle store. No network acquisition, approval or model call.
"""

from __future__ import annotations

import argparse
import json
import os
import tempfile
from datetime import UTC, datetime, timedelta
from math import ceil
from pathlib import Path
from typing import Literal

import psycopg
from pydantic import BaseModel, Field, StrictBool, StrictInt, model_validator

from roomcraft_schema.catalogue import Approval, CatalogueFile, CatalogueProduct
from roomcraft_schema.common import Id, StrictModel
from roomcraft_schema.embeddings import ContentHash
from roomcraft_schema.media import CatalogueMedia, PhotoReference

from .catalogue import catalogue_snapshot_id, centimetres, review_hash, validate_catalogue
from .catalogue_bundle import CatalogueBundleStore, read_bundle, rebind_bundle
from .catalogue_expiry import expiry_report
from .catalogue_media import CatalogueMediaIndex
from .catalogue_refresh import refresh_product
from .catalogue_renewal import (
    SavedPageCapture,
    apply_renewal_review,
    prepare_price_renewal,
    prepare_saved_price_renewal,
    prepare_stock_renewal,
    read_acquisition_receipt,
)
from .catalogue_sources import extract_ikea_candidate, extract_jysk_candidate
from .catalogue_store import CatalogueStoreError, read_catalogue_file
from .config import get_settings
from .embeddings import content_hash

# Facts that only the captured source may supply; review details must keep them as staged.
SOURCED_FIELDS = ("price", "availability", "dimensions")


class MaintenanceTask(StrictModel):
    """Private operator input; paths are relative to the task file, not the checkout."""

    kind: Literal["price", "stock", "refresh", "add"]
    product_id: Id
    source: Path
    capture: SavedPageCapture | None = None
    receipt: Path | None = None
    retailer: Literal["ikea_de", "jysk_de"] = "ikea_de"
    variant: str | None = None
    category: Id | None = None
    postal_code: str | None = Field(default=None, pattern=r"^[0-9]{5}$")
    item_type: Literal["ART", "SPR"] = "ART"

    @model_validator(mode="after")
    def _required_sources(self) -> MaintenanceTask:
        if self.kind == "price":
            if (self.capture is None) == (self.receipt is None):
                raise ValueError("price needs a saved capture OR completed acquisition receipt")
        elif self.capture is None or self.receipt is not None:
            raise ValueError("stock/refresh/add require a saved capture, not an HTTP receipt")
        if self.kind == "stock" and self.postal_code is None:
            raise ValueError("stock needs an exact postcode")
        if self.capture and (self.capture.method == "saved_json") != (self.kind == "stock"):
            raise ValueError("stock uses saved_json; product pages use saved_html/browser_dom")
        if self.kind == "add" and not (self.variant and self.category):
            raise ValueError("new products need exact variant and reviewed category")
        if self.kind != "add" and (self.variant is not None or self.category is not None):
            raise ValueError("existing products keep their variant/category")
        if self.kind != "stock" and (self.postal_code is not None or self.item_type != "ART"):
            raise ValueError("postcode/item type apply only to stock")
        return self


class MaintenanceBatch(StrictModel):
    tasks: list[MaintenanceTask] = Field(min_length=1, max_length=80)

    @model_validator(mode="after")
    def _unique(self) -> MaintenanceBatch:
        if len({task.product_id for task in self.tasks}) != len(self.tasks):
            raise ValueError("one action per product per batch; renew price/stock separately")
        return self


def _read(path: Path, limit: int = 10_000_000) -> bytes:
    with path.open("rb") as handle:
        raw = handle.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("input exceeds operator resource limit")
    return raw


def _write(path: Path, value: object) -> None:
    # Publish complete bytes exclusively. A kill during the temporary write leaves no
    # final result, so resume can repeat that task without overwriting evidence.
    raw = json.dumps(value, ensure_ascii=False, indent=2) + "\n"
    fd, name = tempfile.mkstemp(dir=path.parent)
    temporary = Path(name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(raw)
            handle.flush()
            os.fsync(handle.fileno())
        os.link(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def _changes(before: CatalogueProduct | None, after: CatalogueProduct) -> list[dict]:
    old = before.model_dump(mode="json") if before else {}
    return [
        {"field": field, "before": old.get(field), "after": value}
        for field, value in after.model_dump(mode="json").items()
        if old.get(field) != value
    ]


def check_catalogue(
    catalogue: CatalogueFile, *, postal_code: str, due_days: int = 7, as_of: datetime | None = None
) -> dict:
    """Surface per-fact expiry, required updates and current source rejection reasons."""
    if not 0 <= due_days <= 30:
        raise ValueError("due-days must be between 0 and 30")
    report = expiry_report(catalogue, postal_code=postal_code, as_of=as_of)
    now = datetime.fromisoformat(report["assessed_at"])
    report["due_observations"] = [
        fact
        for fact in report["observations"]
        if datetime.fromisoformat(fact["expires_at"]) <= now + timedelta(days=due_days)
    ]
    report["eligible_count"] = sum(p["eligible"] for p in report["products"])
    report["total_products"] = len(catalogue.products)
    return report


def _load_run(run: Path) -> tuple[CatalogueFile, MaintenanceBatch]:
    start = json.loads(_read(run / "started.json"))
    base, tasks = _read(run / "base.json"), _read(run / "tasks.json")
    if start["base_sha256"] != content_hash(base) or start["tasks_sha256"] != content_hash(tasks):
        raise ValueError("run inputs changed; start a new run against the current catalogue")
    return CatalogueFile.model_validate_json(base), MaintenanceBatch.model_validate_json(tasks)


def _result(run: Path, index: int, task: MaintenanceTask) -> dict:
    result = json.loads(_read(run / f"{index:03}.json"))
    if result["product_id"] != task.product_id or result["kind"] != task.kind:
        raise ValueError("result does not match its task")
    if result.get("source_sha256"):
        if content_hash(_read(run / f"{index:03}.body")) != result["source_sha256"]:
            raise ValueError("retained source changed; start a new run")
    if result["status"] == "needs_review":
        product = CatalogueProduct.model_validate(result["product"])
        if product.id != task.product_id or result["content_hash"] != review_hash(product):
            raise ValueError("staged product identity changed")
    elif result["status"] != "error":
        raise ValueError("unknown stage result")
    return result


def _stage_product(catalogue: CatalogueFile, task: MaintenanceTask, raw: bytes) -> CatalogueProduct:
    original = next((p for p in catalogue.products if p.id == task.product_id), None)
    if task.kind == "add":
        if original is not None:
            raise ValueError("new product ID already exists")
        assert task.capture is not None
        task.capture.validate_bytes(raw, source_url=str(task.capture.source_url))
        extractor = extract_ikea_candidate if task.retailer == "ikea_de" else extract_jysk_candidate
        product = extractor(
            raw.decode("utf-8"),
            url=str(task.capture.source_url),
            variant_id=task.variant,
            category=task.category,
            observed_at=task.capture.observed_at,
        )
        if product.id != task.product_id:
            raise ValueError("product ID must match the exact source adapter identity")
        return product
    if original is None:
        raise ValueError("unknown catalogue product")
    if task.kind == "price":
        if task.receipt is not None:
            pending = prepare_price_renewal(
                catalogue, task.product_id, raw, read_acquisition_receipt(task.receipt)
            )
        else:
            assert task.capture is not None
            pending = prepare_saved_price_renewal(catalogue, task.product_id, raw, task.capture)
    else:
        assert task.capture is not None
        task.capture.validate_bytes(
            raw,
            source_url=str(original.product_url)
            if task.kind == "refresh"
            else str(task.capture.source_url),
        )
        if task.kind == "refresh":
            return refresh_product(
                original, raw.decode("utf-8"), observed_at=task.capture.observed_at
            )
        pending = prepare_stock_renewal(
            catalogue,
            task.product_id,
            raw,
            source_url=str(task.capture.source_url),
            postal_code=task.postal_code,
            observed_at=task.capture.observed_at,
            item_type=task.item_type,
        )
    return next(p for p in pending.products if p.id == task.product_id)


def stage_batch(
    catalogue_path: Path, tasks_path: Path, run: Path, *, postal_code: str, resume: bool = False
) -> dict:
    """Freeze inputs and retain each result; resume missing tasks, never silently retry failures."""
    catalogue = read_catalogue_file(catalogue_path)
    batch = MaintenanceBatch.model_validate_json(_read(tasks_path, 1_000_000))
    for task in batch.tasks:
        task.source = (tasks_path.parent / task.source).resolve()
        if task.receipt:
            task.receipt = (tasks_path.parent / task.receipt).resolve()
    if resume:
        saved, saved_batch = _load_run(run)
        if saved != catalogue or saved_batch != batch:
            raise ValueError("resume requires the original catalogue and tasks")
    else:
        run.mkdir(parents=True, exist_ok=False)
        _write(run / "base.json", catalogue.model_dump(mode="json"))
        _write(run / "tasks.json", batch.model_dump(mode="json"))
        _write(
            run / "started.json",
            {
                "kind": "catalogue_operator_run_v1",
                "started_at": datetime.now(UTC).isoformat(),
                "base_sha256": content_hash(_read(run / "base.json")),
                "tasks_sha256": content_hash(_read(run / "tasks.json")),
                "expected_current": catalogue_snapshot_id(catalogue),
            },
        )
    results = []
    for index, task in enumerate(batch.tasks):
        output = run / f"{index:03}.json"
        if not output.exists():
            result = {"product_id": task.product_id, "kind": task.kind}
            try:
                raw = _read(task.source)
                # Retain readable source bytes even when parsing/renewal rejects them.
                (run / f"{index:03}.body").write_bytes(raw)
                result.update(
                    source_sha256=content_hash(raw),
                    capture=task.capture.model_dump(mode="json") if task.capture else None,
                )
                product = _stage_product(catalogue, task, raw)
                original = next((p for p in catalogue.products if p.id == product.id), None)
                assessment = validate_catalogue(
                    _replace(catalogue, product), postal_code=postal_code, as_of=datetime.now(UTC)
                )
                issues = next(
                    item.issues for item in assessment.assessments if item.product_id == product.id
                )
                result.update(
                    status="needs_review",
                    product=product.model_dump(mode="json"),
                    content_hash=review_hash(product),
                    acquisition_receipt=read_acquisition_receipt(task.receipt).model_dump(
                        mode="json"
                    )
                    if task.receipt
                    else None,
                    changes=_changes(original, product),
                    issues=[issue.model_dump(mode="json") for issue in issues],
                    next_step="review price/stock; unchanged media/vectors may be rebound"
                    if task.kind in ("price", "stock")
                    else (
                        "complete source/use and media review, compare each captured photo "
                        "with npm run catalogue:drawings in web; Thanh reviews vector inputs"
                    ),
                )
            except (ValueError, OSError, RecursionError, CatalogueStoreError) as exc:
                result.update(status="error", reason=str(exc))
            _write(output, result)
        results.append(_result(run, index, task))
    return {
        "run": str(run),
        "expected_current": catalogue_snapshot_id(catalogue),
        "results": results,
        "complete": all(r["status"] == "needs_review" for r in results),
    }


def _replace(catalogue: CatalogueFile, product: CatalogueProduct) -> CatalogueFile:
    updated = catalogue.model_copy(deep=True)
    if any(p.id == product.id for p in updated.products):
        updated.products = [product if p.id == product.id else p for p in updated.products]
    else:
        updated.products.append(product)
    return CatalogueFile.model_validate(updated.model_dump())


def record_review(
    run: Path, product_id: str, approval: Approval | None = None, *, details: Path | None = None
) -> dict:
    """Record a supplied operator assertion; optional enriched details need their own exact hash."""
    catalogue, batch = _load_run(run)
    index = next(i for i, task in enumerate(batch.tasks) if task.product_id == product_id)
    result = _result(run, index, batch.tasks[index])
    if result["status"] != "needs_review":
        raise ValueError("failed source cannot be reviewed")
    staged = CatalogueProduct.model_validate(result["product"])
    product = CatalogueProduct.model_validate_json(_read(details)) if details else staged
    if any(
        getattr(product, field) != getattr(staged, field)
        for field in ("id", "retailer_id", "variant_id", "product_url")
    ):
        raise ValueError("review cannot switch exact product identity")
    if details is not None and batch.tasks[index].kind in ("price", "stock"):
        raise ValueError("price/stock renewals are reviewed as staged; details are not accepted")
    # Sourced commercial/geometry facts come only from the captured bytes; details may
    # complete other review facts but cannot replace, add or remove these.
    if any(getattr(product, field) != getattr(staged, field) for field in SOURCED_FIELDS):
        raise ValueError("review details cannot change sourced price, availability or dimensions")
    pending = _replace(catalogue, product)
    if approval is None:
        return {
            "status": "needs_review",
            "content_hash": review_hash(product),
            "review_changes": _changes(staged, product),
        }
    approved = apply_renewal_review(pending, product_id, approval)
    product = next(p for p in approved.products if p.id == product_id)
    review = {
        "staged_sha256": content_hash(_read(run / f"{index:03}.json")),
        "product": product.model_dump(mode="json"),
        "review_changes": _changes(staged, product),
    }
    _write(run / f"{index:03}.review.json", review)
    return review


def reviewed_catalogue(run: Path) -> tuple[CatalogueFile, CatalogueFile]:
    """Assemble only complete, exact reviewed tasks; unresolved failures block publication."""
    base, batch = _load_run(run)
    updated = base.model_copy(deep=True)
    for index, task in enumerate(batch.tasks):
        result = _result(run, index, task)
        if result["status"] != "needs_review":
            raise ValueError("failed task blocks publication; select a new explicit batch")
        review = json.loads(_read(run / f"{index:03}.review.json"))
        if review["staged_sha256"] != content_hash(_read(run / f"{index:03}.json")):
            raise ValueError("staged result changed after review")
        product = CatalogueProduct.model_validate(review["product"])
        staged = CatalogueProduct.model_validate(result["product"])
        if (
            any(
                getattr(product, field) != getattr(staged, field)
                for field in ("id", "retailer_id", "variant_id", "product_url")
            )
            or any(getattr(product, field) != getattr(staged, field) for field in SOURCED_FIELDS)
            or product.approval is None
        ):
            raise ValueError("review must retain identity and exact approval")
        approval, product.approval = product.approval, None
        updated = apply_renewal_review(_replace(updated, product), task.product_id, approval)
    return base, updated


def publish_run(
    store: CatalogueBundleStore,
    run: Path,
    *,
    expected_bundle: str,
    postal_code: str,
    apply: bool = False,
    media: Path | None = None,
    vectors: Path | None = None,
) -> dict:
    """Preview by default; reuse existing expected-pointer atomic publication on explicit apply."""
    if (media is None) != (vectors is None):
        raise ValueError("supply both media and vectors")
    base, updated = reviewed_catalogue(run)
    current, previous = store.current()
    if (
        catalogue_snapshot_id(base) != catalogue_snapshot_id(current)
        or previous.id != expected_bundle
    ):
        raise CatalogueStoreError("CURRENT_CATALOGUE_OR_BUNDLE_CHANGED")
    bundle = (
        read_bundle(updated, media, vectors)
        if media is not None
        else rebind_bundle(updated, current, previous)
    )
    report = check_catalogue(updated, postal_code=postal_code)
    result = {
        "status": "preview",
        "expected_current": catalogue_snapshot_id(base),
        "expected_bundle": expected_bundle,
        "new_bundle": bundle.id,
        "catalogue": updated.model_dump(mode="json"),
        "assessment": report,
    }
    if apply:
        store.import_bundle(
            updated,
            bundle,
            expected_current=catalogue_snapshot_id(base),
            expected_bundle=expected_bundle,
        )
        result["status"] = "published"
    return result


class _CollectionResult(BaseModel):
    """Only fields needed for matching, ignoring notes and unrelated capture metadata."""

    product_id: Id
    status: Literal["needs_review", "error"]
    product: CatalogueProduct | None = None
    photo: PhotoReference | None = None


class _PhotoReceipt(BaseModel):
    request_url: str
    status: StrictInt
    complete: StrictBool
    sha256: ContentHash


def _check_collected_photos(directory: Path, index: CatalogueMediaIndex) -> dict[str, str]:
    """Match saved operator evidence to staged media. Never fetch replacement bytes here."""
    captures = {}
    results = sorted(directory.glob("[0-9][0-9][0-9]-result.json"))
    if not 1 <= len(results) <= 20:
        raise ValueError("expected one bounded collection run")
    for path in results:
        result = _CollectionResult.model_validate_json(_read(path))
        if result.status == "error":
            continue
        product_id = result.product_id
        product, photo = result.product, result.photo
        if not product or product.id != product_id:
            raise ValueError("collected article identity mismatch")
        record = index.get(product_id)
        if record is None:
            continue  # Some research candidates are deliberately left out of the catalogue.
        if not photo or not record.photo:
            raise ValueError("missing photo for collected article")
        stem = path.name[:3] + "-image"
        image = directory / (stem + ".body")
        receipt = _PhotoReceipt.model_validate_json(_read(directory / (stem + ".json"), 100_000))
        if (
            product_id in captures
            or product.retailer_id != record.retailer_id
            or product.variant_id != record.variant_id
            or product.image_url != photo.original_url
            or product.image_sha256 != photo.source_hash
            or photo.source_hash != record.photo.source_hash
            or photo.original_url != record.photo.original_url
            or receipt.request_url != str(record.photo.original_url)
            or receipt.status != 200
            or not receipt.complete
            or receipt.sha256 != record.photo.source_hash
            or content_hash(_read(image)) != record.photo.source_hash
        ):
            raise ValueError("collected photo does not match the staged article")
        captures[product_id] = image.name
    if not captures:
        raise ValueError("no matching collected photos")
    return captures


def drawing_inputs(
    catalogue: CatalogueFile, media: CatalogueMedia, collection: Path | None = None
) -> dict:
    """Offline illustration review before publication, including unapproved items.

    Check the same article, URL, photo hash and interchangeable groups as the live
    reader. Never put photo URLs, prices, approvals or model inputs in the sheet.
    """
    index = CatalogueMediaIndex(catalogue, media)
    captures = _check_collected_photos(collection, index) if collection else {}
    rows = []
    for product in catalogue.products:
        record = index.get(product.id)
        dims = product.assembly.dimensions if product.assembly else product.dimensions
        if not product.category or not dims or dims.kind != "assembled":
            raise ValueError("drawing review requires a category and assembled dimensions")
        width, depth = (ceil(centimetres(side)) for side in (dims.width, dims.depth))
        if min(width, depth) <= 0:
            raise ValueError("drawing review requires a positive footprint")
        rows.append(
            {
                "facts": {
                    "product_id": product.id,
                    "category": product.category,
                    "width_cm": width,
                    "depth_cm": depth,
                },
                "title": product.title,
                "colour_label": record.colour_label if record else None,
                "plan_finish": record.plan_finish.colours.model_dump()
                if record and record.plan_finish
                else None,
                "source_hash": record.photo.source_hash if record and record.photo else None,
                "capture": captures.get(product.id),
                "compatible_variant_product_ids": index.variant_ids(product.id),
            }
        )
    return {"catalogue_snapshot": index.snapshot_id, "products": rows}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("check", help="Offline eligibility and due-fact report")
    check.add_argument("catalogue", type=Path)
    check.add_argument("--postal-code", required=True)
    check.add_argument("--due-days", type=int, default=7)
    drawings = commands.add_parser("drawings", help="Validate inputs for web's catalogue:drawings")
    drawings.add_argument("catalogue", type=Path)
    drawings.add_argument("--media", type=Path, required=True)
    drawings.add_argument("--collection", type=Path, help="Check locally captured article photos")
    current = commands.add_parser("current", help="Read/export the current database catalogue")
    current.add_argument("--output", type=Path)
    capture = commands.add_parser(
        "capture", help="Describe already saved bytes and their actual time"
    )
    capture.add_argument("source", type=Path)
    capture.add_argument("--source-url", required=True)
    capture.add_argument("--observed-at", required=True)
    capture.add_argument("--captured-by", required=True)
    capture.add_argument(
        "--method", choices=("saved_html", "browser_dom", "saved_json"), required=True
    )
    capture.add_argument("--complete", action="store_true", required=True)
    stage = commands.add_parser("stage", help="Stage supplied source captures; never fetch")
    stage.add_argument("catalogue", type=Path)
    stage.add_argument("tasks", type=Path)
    stage.add_argument("--run", type=Path, required=True)
    stage.add_argument("--postal-code", required=True)
    stage.add_argument("--resume", action="store_true")
    review = commands.add_parser("review", help="Record an actual content-bound operator review")
    review.add_argument("run", type=Path)
    review.add_argument("product_id")
    review.add_argument(
        "--approval", type=Path, help="Actual operator Approval; omit to preview hash"
    )
    review.add_argument("--details", type=Path, help="Separately completed unapproved product JSON")
    export = commands.add_parser(
        "export", help="Export reviewed catalogue for media/vector handoff"
    )
    export.add_argument("run", type=Path)
    export.add_argument("--output", type=Path, required=True)
    publish = commands.add_parser("publish", help="Preview, then explicitly publish reviewed work")
    publish.add_argument("run", type=Path)
    publish.add_argument("--expected-bundle", required=True)
    publish.add_argument("--postal-code", required=True)
    publish.add_argument("--media", type=Path)
    publish.add_argument("--vectors", type=Path)
    publish.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    try:
        if args.command == "check":
            result = check_catalogue(
                read_catalogue_file(args.catalogue),
                postal_code=args.postal_code,
                due_days=args.due_days,
            )
        elif args.command == "drawings":
            result = drawing_inputs(
                read_catalogue_file(args.catalogue),
                CatalogueMedia.model_validate_json(_read(args.media)),
                args.collection,
            )
        elif args.command == "capture":
            raw = _read(args.source)
            metadata = SavedPageCapture(
                source_url=args.source_url,
                observed_at=args.observed_at,
                source_sha256=content_hash(raw),
                captured_by=args.captured_by,
                method=args.method,
                complete=args.complete,
            )
            metadata.validate_bytes(raw, source_url=args.source_url)
            result = metadata.model_dump(mode="json")
        elif args.command == "stage":
            result = stage_batch(
                args.catalogue,
                args.tasks,
                args.run,
                postal_code=args.postal_code,
                resume=args.resume,
            )
        elif args.command == "review":
            result = record_review(
                args.run,
                args.product_id,
                Approval.model_validate_json(_read(args.approval, 100_000))
                if args.approval
                else None,
                details=args.details,
            )
        elif args.command == "export":
            base, catalogue = reviewed_catalogue(args.run)
            _write(args.output, catalogue.model_dump(mode="json"))
            result = {
                "expected_current": catalogue_snapshot_id(base),
                "catalogue_snapshot": catalogue_snapshot_id(catalogue),
                "output": str(args.output),
            }
        else:
            settings = get_settings()
            with psycopg.connect(
                settings.database_url_unpooled or settings.database_url
            ) as connection:
                store = CatalogueBundleStore(connection)
                if args.command == "current":
                    catalogue, bundle = store.current()
                    if args.output:
                        _write(args.output, catalogue.model_dump(mode="json"))
                    result = {
                        "catalogue_snapshot": bundle.catalogue_snapshot,
                        "bundle_id": bundle.id,
                    }
                else:
                    result = publish_run(
                        store,
                        args.run,
                        expected_bundle=args.expected_bundle,
                        postal_code=args.postal_code,
                        apply=args.apply,
                        media=args.media,
                        vectors=args.vectors,
                    )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 1 if args.command == "stage" and not result["complete"] else 0
    except (
        ValueError,
        OSError,
        KeyError,
        StopIteration,
        RecursionError,
        CatalogueStoreError,
        psycopg.Error,
    ) as exc:
        # Connection errors can contain passwords/hosts. Never print exception text here.
        print(json.dumps({"status": "error", "code": type(exc).__name__}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
