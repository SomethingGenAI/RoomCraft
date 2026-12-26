"""Offline operator regressions with authored pages/approvals and disposable PostgreSQL."""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import psycopg
import pytest
from catalogue_fixtures import NOW
from pydantic import HttpUrl
from test_catalogue_bundle import bundle as bundle_fixture
from test_catalogue_renewal import URL, page, stock, synthetic_review
from test_catalogue_renewal import reviewed as reviewed
from test_catalogue_store import Database
from test_catalogue_store import database as database

from roomcraft_api import catalogue_operator as operator
from roomcraft_api.catalogue import catalogue_snapshot_id, review_hash, validate_catalogue
from roomcraft_api.catalogue_bundle import CatalogueBundleStore, RetrievalBundle
from roomcraft_api.catalogue_renewal import SavedPageCapture, prepare_saved_price_renewal
from roomcraft_api.catalogue_store import CatalogueStoreError
from roomcraft_api.embeddings import content_hash
from roomcraft_schema.catalogue import CatalogueFile, CatalogueProduct


def capture(raw: bytes, *, url: str = URL) -> SavedPageCapture:
    return SavedPageCapture(
        source_url=url,
        observed_at=NOW,
        source_sha256=content_hash(raw),
        complete=True,
        captured_by="authored regression capture; no actual source/human review",
        method="saved_html",
    )


def batch_files(
    root: Path, catalogue: CatalogueFile, raw: bytes, *, kind: str = "price"
) -> tuple[Path, Path, Path]:
    root.mkdir(exist_ok=True)
    source = root / "source.html"
    source.write_bytes(raw)
    base = root / "base.json"
    base.write_text(catalogue.model_dump_json(), encoding="utf-8")
    task = {
        "product_id": catalogue.products[0].id,
        "kind": kind,
        "source": source.name,
        "capture": capture(raw).model_dump(mode="json"),
    }
    tasks = root / "tasks.json"
    tasks.write_text(json.dumps({"tasks": [task]}), encoding="utf-8")
    return base, tasks, root / "run"


def stage(root: Path, catalogue: CatalogueFile, raw: bytes, *, kind: str = "price") -> Path:
    base, tasks, run = batch_files(root, catalogue, raw, kind=kind)
    result = operator.stage_batch(base, tasks, run, postal_code="80331")
    assert result["complete"], result
    return run


def approve(run: Path, product_id: str) -> CatalogueFile:
    result = json.loads((run / "000.json").read_bytes())
    base = CatalogueFile.model_validate_json((run / "base.json").read_bytes())
    product = CatalogueProduct.model_validate(result["product"])
    base.products = [product]
    operator.record_review(run, product_id, synthetic_review(base))
    return operator.reviewed_catalogue(run)[1]


@pytest.fixture
def operator_bundle(reviewed: CatalogueFile) -> RetrievalBundle:
    return bundle_fixture.__wrapped__(reviewed)


def test_saved_price_capture_preserves_structure_and_requires_review(
    reviewed: CatalogueFile,
) -> None:
    before = reviewed.model_dump_json()
    raw = page()
    pending = prepare_saved_price_renewal(reviewed, reviewed.products[0].id, raw, capture(raw))
    new = pending.products[0]
    assert new.price.amount == "59.99" and new.approval is None
    for field in new.model_dump().keys() - {"price", "approval"}:
        assert getattr(new, field) == getattr(reviewed.products[0], field)
    assert new.price.evidence.observed_at == NOW
    assert content_hash(raw) in new.price.evidence.excerpt
    assert reviewed.model_dump_json() == before
    assert not validate_catalogue(pending, postal_code="80331", as_of=NOW).assessments[0].eligible


@pytest.mark.parametrize(
    "bad", ["bytes", "url", "incomplete", "future", "blank_operator", "old", "structure"]
)
def test_bad_saved_capture_cannot_renew(reviewed: CatalogueFile, bad: str) -> None:
    raw = page()
    evidence = capture(raw)
    if bad == "bytes":
        raw += b"changed"
    elif bad == "url":
        evidence.source_url = HttpUrl("https://www.ikea.com/de/de/p/other-87654321/")
    elif bad == "incomplete":
        evidence.complete = False
    elif bad == "future":
        evidence.observed_at = datetime.now(UTC) + timedelta(days=1)
    elif bad == "blank_operator":
        evidence.captured_by = " "
    elif bad == "old":
        evidence.observed_at = reviewed.products[0].price.evidence.observed_at
    else:
        raw = page(width="81 cm")
        evidence = capture(raw)
    before = reviewed.model_dump_json()
    with pytest.raises(ValueError):
        prepare_saved_price_renewal(reviewed, reviewed.products[0].id, raw, evidence)
    assert reviewed.model_dump_json() == before


def test_stage_retains_source_diff_gaps_and_preview_does_not_approve(
    tmp_path: Path, reviewed: CatalogueFile
) -> None:
    run = stage(tmp_path, reviewed, page())
    result = json.loads((run / "000.json").read_bytes())
    assert result["source_sha256"] == content_hash(page())
    assert (run / "000.body").read_bytes() == page()
    assert result["product"]["approval"] is None
    assert any(change["field"] == "price" for change in result["changes"])
    assert any(issue["code"] == "UNREVIEWED" for issue in result["issues"])
    preview = operator.record_review(run, reviewed.products[0].id)
    assert preview["content_hash"] == result["content_hash"]
    assert not (run / "000.review.json").exists()
    with pytest.raises(OSError):
        operator.reviewed_catalogue(run)
    changed = approve(run, reviewed.products[0].id)
    assert changed.products[0].price.amount == "59.99"
    assert changed.products[0].approval.content_hash == review_hash(changed.products[0])


def test_deep_untrusted_source_is_retained_as_failure_without_advancing_facts(
    tmp_path: Path, reviewed: CatalogueFile
) -> None:
    raw = b'<script type="application/ld+json">' + b"[" * 2000 + b"{}" + b"]" * 2000 + b"</script>"
    before = reviewed.model_dump_json()
    base, tasks, run = batch_files(tmp_path, reviewed, raw)
    result = operator.stage_batch(base, tasks, run, postal_code="80331")
    assert not result["complete"]
    assert result["results"][0]["status"] == "error"
    assert (run / "000.body").read_bytes() == raw
    assert reviewed.model_dump_json() == before
    with pytest.raises(ValueError, match="failed task"):
        operator.reviewed_catalogue(run)


@pytest.mark.parametrize("change", ["base", "tasks", "source", "result", "review"])
def test_reviewed_run_rejects_changed_evidence(
    tmp_path: Path, reviewed: CatalogueFile, change: str
) -> None:
    run = stage(tmp_path, reviewed, page())
    approve(run, reviewed.products[0].id)
    if change in ("base", "tasks"):
        path = run / f"{change}.json"
        path.write_bytes(path.read_bytes() + b" ")
    elif change == "source":
        (run / "000.body").write_bytes(b"different source")
    else:
        path = run / ("000.json" if change == "result" else "000.review.json")
        value = json.loads(path.read_bytes())
        value["product"]["price"]["amount"] = "1.00"
        path.write_text(json.dumps(value), encoding="utf-8")
    with pytest.raises(ValueError):
        operator.reviewed_catalogue(run)


def test_structure_change_requires_general_refresh_and_new_media(
    tmp_path: Path, reviewed: CatalogueFile
) -> None:
    raw = page(width="81 cm")
    base, tasks, run = batch_files(tmp_path / "price", reviewed, raw)
    result = operator.stage_batch(base, tasks, run, postal_code="80331")
    assert not result["complete"]
    assert "structural evidence" in result["results"][0]["reason"]
    with pytest.raises(ValueError, match="failed task"):
        operator.reviewed_catalogue(run)
    run = stage(tmp_path / "refresh", reviewed, raw, kind="refresh")
    result = json.loads((run / "000.json").read_bytes())
    assert result["product"]["dimensions"]["width"]["value"] == "81"
    assert result["product"]["image_sha256"] is None
    assert result["product"]["complete_for_use"] is None
    assert "Thanh" in result["next_step"]
    assert "catalogue:drawings" in result["next_step"]


def test_drawing_review_joins_the_exact_photo_and_rejects_mixed_inputs(
    reviewed: CatalogueFile, operator_bundle: RetrievalBundle
) -> None:
    catalogue, bundle = reviewed, operator_bundle
    record = bundle.media.products[0]
    original = bundle.id
    result = operator.drawing_inputs(catalogue, bundle.media)
    assert result["catalogue_snapshot"] == bundle.catalogue_snapshot
    first = result["products"][0]
    assert first["source_hash"] == record.photo.source_hash
    assert first["facts"]["product_id"] == record.product_id
    assert first["facts"]["category"] == catalogue.products[0].category
    assert first["plan_finish"] is None
    assert "https://" not in json.dumps(result)
    assert bundle.id == original
    record.photo.source_hash = "sha256:" + "b" * 64
    with pytest.raises(ValueError, match="photo does not match"):
        operator.drawing_inputs(catalogue, bundle.media)


def test_drawing_review_rejects_package_dimensions(
    reviewed: CatalogueFile, operator_bundle: RetrievalBundle
) -> None:
    reviewed.products[0].dimensions.kind = "packaging"
    operator_bundle.media.catalogue_snapshot = catalogue_snapshot_id(reviewed)
    with pytest.raises(ValueError, match="assembled dimensions"):
        operator.drawing_inputs(reviewed, operator_bundle.media)


def test_drawing_review_matches_actual_collection_bytes_and_never_renews_a_capture(
    tmp_path: Path, reviewed: CatalogueFile, operator_bundle: RetrievalBundle
) -> None:
    record = operator_bundle.media.products[0]
    product = reviewed.products[0]
    body = b"synthetic operator photo evidence"
    product.image_sha256 = record.photo.source_hash = content_hash(body)
    operator_bundle.media.catalogue_snapshot = catalogue_snapshot_id(reviewed)
    result = {
        "status": "needs_review",
        "product_id": product.id,
        "product": product.model_dump(mode="json"),
        "photo": record.photo.model_dump(mode="json"),
    }
    receipt = {
        "request_url": str(product.image_url),
        "sha256": record.photo.source_hash,
        "complete": True,
        "status": 200,
    }
    operator._write(tmp_path / "000-result.json", result)
    operator._write(tmp_path / "000-image.json", receipt)
    image = tmp_path / "000-image.body"
    image.write_bytes(body)
    sheet = operator.drawing_inputs(reviewed, operator_bundle.media, tmp_path)
    assert sheet["products"][0]["capture"] == image.name
    assert "https://" not in json.dumps(sheet)
    image.write_bytes(b"another finish")
    with pytest.raises(ValueError, match="photo does not match"):
        operator.drawing_inputs(reviewed, operator_bundle.media, tmp_path)
    assert image.read_bytes() == b"another finish"
    image.write_bytes(body)
    for bad in [None, [], {**receipt, "complete": 1}, {**receipt, "status": 404}]:
        (tmp_path / "000-image.json").write_text(json.dumps(bad))
        with pytest.raises(ValueError):
            operator.drawing_inputs(reviewed, operator_bundle.media, tmp_path)
    (tmp_path / "000-image.json").write_text(json.dumps(receipt))
    for bad in [[], {**result, "product_id": "different"}, {**result, "photo": None}]:
        (tmp_path / "000-result.json").write_text(json.dumps(bad))
        with pytest.raises(ValueError):
            operator.drawing_inputs(reviewed, operator_bundle.media, tmp_path)


def test_missing_task_resumes_and_completed_sources_are_not_refetched(
    tmp_path: Path, reviewed: CatalogueFile, monkeypatch: pytest.MonkeyPatch
) -> None:
    base, tasks, run = batch_files(tmp_path, reviewed, page())
    original = operator._stage_product

    def interrupt(*args: object):
        raise KeyboardInterrupt

    monkeypatch.setattr(operator, "_stage_product", interrupt)
    with pytest.raises(KeyboardInterrupt):
        operator.stage_batch(base, tasks, run, postal_code="80331")
    assert (run / "started.json").exists() and not (run / "000.json").exists()
    monkeypatch.setattr(operator, "_stage_product", original)
    assert operator.stage_batch(base, tasks, run, postal_code="80331", resume=True)["complete"]
    result = (run / "000.json").read_bytes()
    (tmp_path / "source.html").unlink()
    assert operator.stage_batch(base, tasks, run, postal_code="80331", resume=True)["complete"]
    assert (run / "000.json").read_bytes() == result


def test_failed_capture_is_retained_and_not_retried_on_resume(
    tmp_path: Path, reviewed: CatalogueFile
) -> None:
    base, tasks, run = batch_files(tmp_path, reviewed, page())
    (tmp_path / "source.html").unlink()
    first = operator.stage_batch(base, tasks, run, postal_code="80331")
    assert not first["complete"]
    (tmp_path / "source.html").write_bytes(page())
    assert operator.stage_batch(base, tasks, run, postal_code="80331", resume=True) == first
    assert CatalogueFile.model_validate_json((run / "base.json").read_bytes()) == reviewed


def test_interruption_during_result_publication_leaves_a_resumable_missing_task(
    tmp_path: Path, reviewed: CatalogueFile, monkeypatch: pytest.MonkeyPatch
) -> None:
    base, tasks, run = batch_files(tmp_path, reviewed, page())
    link = operator.os.link

    def interrupt(source: Path, destination: Path) -> None:
        if destination.name == "000.json":
            raise KeyboardInterrupt
        link(source, destination)

    monkeypatch.setattr(operator.os, "link", interrupt)
    with pytest.raises(KeyboardInterrupt):
        operator.stage_batch(base, tasks, run, postal_code="80331")
    assert not (run / "000.json").exists()
    assert (run / "000.body").read_bytes() == page()
    monkeypatch.setattr(operator.os, "link", link)
    assert operator.stage_batch(base, tasks, run, postal_code="80331", resume=True)["complete"]
    before = (run / "000.json").read_bytes()
    with pytest.raises(FileExistsError):
        operator._write(run / "000.json", {"replacement": True})
    assert (run / "000.json").read_bytes() == before


def test_stock_capture_keeps_provider_age_and_unavailable_item_is_excluded(
    tmp_path: Path, reviewed: CatalogueFile
) -> None:
    raw = stock(NOW).replace(
        b'"availableForHomeDelivery": true', b'"availableForHomeDelivery": false'
    )
    base, tasks, run = batch_files(tmp_path, reviewed, raw, kind="stock")
    value = json.loads(tasks.read_bytes())
    task = value["tasks"][0]
    task["capture"] = capture(
        raw, url="https://api.salesitem.ingka.com/availabilities/ru/de?itemNos=12345678&zip=80331"
    ).model_dump(mode="json")
    task["capture"]["observed_at"] = (NOW + timedelta(minutes=1)).isoformat()
    task["capture"]["method"] = "saved_json"
    task["postal_code"] = "80331"
    tasks.write_text(json.dumps(value), encoding="utf-8")
    assert operator.stage_batch(base, tasks, run, postal_code="80331")["complete"]
    changed = approve(run, reviewed.products[0].id)
    product = changed.products[0]
    assert product.availability.state == "unavailable"
    assert product.availability.evidence.observed_at == NOW
    assert product.price == reviewed.products[0].price
    assessment = validate_catalogue(changed, postal_code="80331", as_of=NOW)
    assert not assessment.assessments[0].eligible


def test_new_exact_variant_is_a_research_candidate_with_explicit_gaps(
    tmp_path: Path, reviewed: CatalogueFile
) -> None:
    raw = page().replace(b"123.456.78", b"876.543.21").replace(b"12345678", b"87654321")
    base, tasks, run = batch_files(tmp_path, reviewed, raw, kind="add")
    value = json.loads(tasks.read_bytes())
    task = value["tasks"][0]
    task.update(product_id="ikea_87654321", variant="87654321", category="shelf")
    task["capture"] = capture(raw, url=URL.replace("12345678", "87654321")).model_dump(mode="json")
    tasks.write_text(json.dumps(value), encoding="utf-8")
    result = operator.stage_batch(base, tasks, run, postal_code="80331")
    assert result["complete"], result
    candidate = result["results"][0]
    assert candidate["product"]["approval"] is None
    assert candidate["product"]["clearance"] is None
    assert any(issue["code"] == "MISSING" for issue in candidate["issues"])
    assert len(reviewed.products) == 1


def test_preview_then_atomic_publication_preserves_vectors_history_and_rollback(
    tmp_path: Path, reviewed: CatalogueFile, operator_bundle: RetrievalBundle, database: Database
) -> None:
    raw = page().replace(b"image.jpg", b"exact-product.jpg")
    run = stage(tmp_path, reviewed, raw)
    changed = approve(run, reviewed.products[0].id)
    with database.connect() as connection:
        store = CatalogueBundleStore(connection)
        store.import_bundle(reviewed, operator_bundle, expected_current=None, expected_bundle=None)
        preview = operator.publish_run(
            store, run, expected_bundle=operator_bundle.id, postal_code="80331"
        )
        assert preview["status"] == "preview"
        assert store.current() == (reviewed, operator_bundle)
        published = operator.publish_run(
            store, run, expected_bundle=operator_bundle.id, postal_code="80331", apply=True
        )
        current, bundle = store.current()
        assert published["status"] == "published" and current == changed
        assert bundle.vectors == operator_bundle.vectors
        assert bundle.media.products == operator_bundle.media.products
        assert store.load(operator_bundle.id) == (reviewed, operator_bundle)
        with pytest.raises(CatalogueStoreError, match="CHANGED"):
            operator.publish_run(
                store, run, expected_bundle=operator_bundle.id, postal_code="80331", apply=True
            )
        store.import_bundle(
            reviewed,
            operator_bundle,
            expected_current=catalogue_snapshot_id(changed),
            expected_bundle=bundle.id,
        )
        assert store.current() == (reviewed, operator_bundle)
        assert (
            store.current()[0].products[0].price.evidence.observed_at
            == reviewed.products[0].price.evidence.observed_at
        )


def test_database_error_never_prints_connection_details(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def fail(*args: object, **kwargs: object):
        raise psycopg.OperationalError("password=synthetic-secret host=private-host")

    monkeypatch.setattr(operator.psycopg, "connect", fail)
    monkeypatch.setattr(sys, "argv", ["catalogue_operator", "current"])
    assert operator.main() == 1
    output = capsys.readouterr().out
    assert json.loads(output) == {"status": "error", "code": "OperationalError"}
    assert "synthetic-secret" not in output and "private-host" not in output


def test_cli_capture_and_export_are_offline_and_utf8(
    tmp_path: Path,
    reviewed: CatalogueFile,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = tmp_path / "source.html"
    source.write_bytes(page())
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "operator",
            "capture",
            str(source),
            "--source-url",
            URL,
            "--observed-at",
            NOW.isoformat(),
            "--captured-by",
            "Fiktive Prüfung weiß",
            "--method",
            "saved_html",
            "--complete",
        ],
    )
    assert operator.main() == 0
    captured = json.loads(capsys.readouterr().out)
    assert captured["source_sha256"] == content_hash(page())
    assert captured["captured_by"] == "Fiktive Prüfung weiß"
    assert captured["observed_at"] == NOW.isoformat().replace("+00:00", "Z")
    run = stage(tmp_path, reviewed, page())
    changed = approve(run, reviewed.products[0].id)
    exported = tmp_path / "reviewed.json"
    monkeypatch.setattr(sys, "argv", ["operator", "export", str(run), "--output", str(exported)])
    assert operator.main() == 0
    assert CatalogueFile.model_validate_json(exported.read_bytes()) == changed
    result = json.loads(capsys.readouterr().out)
    assert result["expected_current"] == catalogue_snapshot_id(reviewed)
    assert result["catalogue_snapshot"] == catalogue_snapshot_id(changed)
    assert operator.main() == 1
    assert CatalogueFile.model_validate_json(exported.read_bytes()) == changed


def test_resume_rejects_a_different_base_or_task_list(
    tmp_path: Path, reviewed: CatalogueFile
) -> None:
    base, tasks, run = batch_files(tmp_path, reviewed, page())
    assert operator.stage_batch(base, tasks, run, postal_code="80331")["complete"]
    value = json.loads(tasks.read_bytes())
    value["tasks"][0]["kind"] = "refresh"
    tasks.write_text(json.dumps(value), encoding="utf-8")
    with pytest.raises(ValueError, match="original catalogue and tasks"):
        operator.stage_batch(base, tasks, run, postal_code="80331", resume=True)


def test_due_report_identifies_component_and_delivery_expiry(reviewed: CatalogueFile) -> None:
    from test_catalogue_assembly import make_assembly

    make_assembly(reviewed)
    report = operator.check_catalogue(reviewed, postal_code="80331", due_days=7, as_of=NOW)
    assert report["snapshot_id"] == catalogue_snapshot_id(reviewed)
    assert any(fact["owner_id"].endswith("/mattress") for fact in report["due_observations"])
    assert any(fact["field"] == "delivery" for fact in report["due_observations"])
    with pytest.raises(ValueError):
        operator.check_catalogue(reviewed, postal_code="80331", due_days=-1)


def test_two_product_batch_resumes_after_first_result_without_reopening_its_source(
    tmp_path: Path, reviewed: CatalogueFile, monkeypatch: pytest.MonkeyPatch
) -> None:
    base, tasks, run = batch_files(tmp_path, reviewed, page())
    raw = page().replace(b"123.456.78", b"876.543.21").replace(b"12345678", b"87654321")
    (tmp_path / "second.html").write_bytes(raw)
    value = json.loads(tasks.read_bytes())
    value["tasks"].append(
        {
            "kind": "add",
            "product_id": "ikea_87654321",
            "source": "second.html",
            "variant": "87654321",
            "category": "shelf",
            "capture": capture(raw, url=URL.replace("12345678", "87654321")).model_dump(
                mode="json"
            ),
        }
    )
    tasks.write_text(json.dumps(value), encoding="utf-8")
    prepare = operator._stage_product

    def interrupt(
        catalogue: CatalogueFile, task: operator.MaintenanceTask, source: bytes
    ) -> CatalogueProduct:
        if task.kind == "add":
            raise KeyboardInterrupt
        return prepare(catalogue, task, source)

    monkeypatch.setattr(operator, "_stage_product", interrupt)
    with pytest.raises(KeyboardInterrupt):
        operator.stage_batch(base, tasks, run, postal_code="80331")
    first = (run / "000.json").read_bytes()
    assert not (run / "001.json").exists()
    (tmp_path / "source.html").unlink()
    monkeypatch.setattr(operator, "_stage_product", prepare)
    result = operator.stage_batch(base, tasks, run, postal_code="80331", resume=True)
    assert result["complete"] and len(result["results"]) == 2
    assert (run / "000.json").read_bytes() == first


@pytest.mark.parametrize("field", ["id", "retailer_id", "variant_id", "product_url"])
def test_enriched_review_details_cannot_change_exact_identity(
    tmp_path: Path, reviewed: CatalogueFile, field: str
) -> None:
    run = stage(tmp_path, reviewed, page())
    product = json.loads((run / "000.json").read_bytes())["product"]
    product[field] = "https://example.test/other" if field == "product_url" else "different"
    details = tmp_path / "details.json"
    details.write_text(json.dumps(product), encoding="utf-8")
    with pytest.raises(ValueError, match="exact product identity"):
        operator.record_review(run, reviewed.products[0].id, details=details)
    assert not (run / "000.review.json").exists()


def test_price_renewal_rejects_review_details(tmp_path: Path, reviewed: CatalogueFile) -> None:
    # Review of PR53: a details file changed a parsed 59.99 price to 1.00 while its
    # evidence still quoted 59.99.
    run = stage(tmp_path, reviewed, page())
    product = json.loads((run / "000.json").read_bytes())["product"]
    product["price"]["amount"] = "1.00"
    details = tmp_path / "details.json"
    details.write_text(json.dumps(product), encoding="utf-8")
    with pytest.raises(ValueError, match="details are not accepted"):
        operator.record_review(run, reviewed.products[0].id, details=details)
    assert not (run / "000.review.json").exists()


@pytest.mark.parametrize("field", ["price", "availability", "dimensions"])
def test_refresh_review_details_cannot_change_sourced_facts(
    tmp_path: Path, reviewed: CatalogueFile, field: str
) -> None:
    run = stage(tmp_path, reviewed, page(), kind="refresh")
    product = json.loads((run / "000.json").read_bytes())["product"]
    assert product[field] is not None
    product[field] = None
    details = tmp_path / "details.json"
    details.write_text(json.dumps(product), encoding="utf-8")
    with pytest.raises(ValueError, match="cannot change sourced"):
        operator.record_review(run, reviewed.products[0].id, details=details)
    assert not (run / "000.review.json").exists()


def test_refresh_review_details_may_complete_other_facts(
    tmp_path: Path, reviewed: CatalogueFile
) -> None:
    # Boundary: details can still complete non-sourced review facts.
    run = stage(tmp_path, reviewed, page(), kind="refresh")
    product = json.loads((run / "000.json").read_bytes())["product"]
    product["configuration_note"] = "Reviewed: sold as one complete unit."
    details = tmp_path / "details.json"
    details.write_text(json.dumps(product), encoding="utf-8")
    result = operator.record_review(run, reviewed.products[0].id, details=details)
    assert result["status"] == "needs_review"
    assert [c["field"] for c in result["review_changes"]] == ["configuration_note"]
