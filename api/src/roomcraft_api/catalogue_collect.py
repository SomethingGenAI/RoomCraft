"""Collect exact product evidence in paced, resumable operator batches.

This prepares research candidates and captures. It never approves or publishes products.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from datetime import UTC, datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Literal
from urllib.parse import urljoin, urlsplit

from pydantic import Field, HttpUrl, model_validator

from roomcraft_schema.catalogue import CatalogueProduct, Evidence
from roomcraft_schema.common import Id, StrictModel
from roomcraft_schema.media import ImageRights, PhotoReference

from .catalogue_acquire import STOP_STATUSES, FetchResponse, _public_url
from .catalogue_availability import enrich_ikea_availability
from .catalogue_image import image_dimensions
from .catalogue_operator import _write
from .catalogue_sources import extract_ikea_candidate, extract_jysk_candidate
from .catalogue_text import apply_english_text, ikea_english_text

MAX_BYTES = 10_000_000
# Multi-language storage manuals observed during intake exceed the HTML/image cap.
# Only already-validated exact manual paths receive this separate bounded allowance.
MAX_MANUAL_BYTES = 25_000_000


def renew_collected_product(
    original: CatalogueProduct,
    collected: CatalogueProduct,
) -> CatalogueProduct:
    """Renew text/commercial facts while retaining the dated, reviewed physical configuration."""
    from .catalogue import centimetres

    collected = CatalogueProduct.model_validate(collected.model_dump())
    if (original.id, original.retailer_id, original.variant_id, original.category) != (
        collected.id,
        collected.retailer_id,
        collected.variant_id,
        collected.category,
    ) or not _same_article(str(original.product_url), str(collected.product_url)):
        raise ValueError("collected source belongs to a different product/configuration")
    if original.dimensions and collected.dimensions:
        previous = [
            centimetres(getattr(original.dimensions, field))
            for field in ("width", "depth", "height")
        ]
        current = [
            centimetres(getattr(collected.dimensions, field))
            for field in ("width", "depth", "height")
        ]
        if sorted(previous[:2]) != sorted(current[:2]) or previous[2] != current[2]:
            raise ValueError("changed physical dimensions require a full source review")
    retained = original.model_copy(deep=True)
    for field in ("title", "price", "availability", "image_url", "image_sha256"):
        setattr(retained, field, getattr(collected, field))
    locator = "Exact English Product JSON-LD article/name/material/description"
    english = [e for e in collected.use_evidence if e.locator == locator]
    retained.use_evidence = [e for e in original.use_evidence if e.locator != locator] + english
    retained.approval = None
    return retained


class SourceItem(StrictModel):
    retailer: Literal["ikea_de", "jysk_de"]
    variant: str = Field(pattern=r"^[0-9]{5,12}$")
    category: Id
    url: HttpUrl
    item_type: Literal["ART", "SPR"] = "ART"

    @model_validator(mode="after")
    def _identity(self) -> SourceItem:
        _public_url(str(self.url))
        path = urlsplit(str(self.url))
        if self.retailer == "ikea_de":
            if path.netloc != "www.ikea.com" or not path.path.rstrip("/").endswith(
                "-" + ("s" if self.item_type == "SPR" else "") + self.variant
            ):
                raise ValueError("IKEA source URL must match its exact article and type")
        elif path.netloc != "jysk.de" or self.item_type != "ART":
            raise ValueError("JYSK source must identify a German article")
        return self

    @property
    def product_id(self) -> str:
        return ("ikea_" if self.retailer == "ikea_de" else "jysk_") + self.variant


class CollectionBatch(StrictModel):
    items: list[SourceItem] = Field(min_length=1, max_length=20)
    postal_code: str = Field(default="80331", pattern=r"^[0-9]{5}$")

    @model_validator(mode="after")
    def _unique(self) -> CollectionBatch:
        if len({item.product_id for item in self.items}) != len(self.items):
            raise ValueError("duplicate article in collection batch")
        return self


class SourceAccessStopped(ValueError):
    """A denial stops the batch. Saved receipts remain available for inspection."""


def _hash(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def _write_bytes(path: Path, data: bytes) -> None:
    fd, name = tempfile.mkstemp(dir=path.parent)
    temporary = Path(name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.link(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def _same_article(before: str, after: str) -> bool:
    first, second = urlsplit(before), urlsplit(after)
    if first.scheme != second.scheme or first.netloc != second.netloc:
        return False
    if first.query != second.query or second.fragment:
        return False
    if first.netloc == "www.ikea.com":
        return first.path.split("/")[:4] == second.path.split("/")[:4] and (
            first.path.rstrip("/").rsplit("-", 1)[-1] == second.path.rstrip("/").rsplit("-", 1)[-1]
        )
    return first.path.rstrip("/") == second.path.rstrip("/") and first.query == second.query


class _ProductRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(
        self,
        req: urllib.request.Request,
        fp: object,
        code: int,
        msg: str,
        headers: object,
        newurl: str,
    ) -> urllib.request.Request | None:
        if not _same_article(req.full_url, newurl):
            raise ValueError("source redirect changed article, country or host")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _source_url(url: str) -> None:
    part = urlsplit(url)
    if part.scheme != "https" or part.fragment or part.username or part.password:
        raise ValueError("unsupported source URL")
    if part.netloc == "www.ikea.com":
        if not part.query and re.fullmatch(r"/de/(?:de|en)/p/[a-z0-9-]+-s?[0-9]{8}/?", part.path):
            return
        if not part.query and re.fullmatch(r"/de/(?:de|en)/cat/[a-z0-9-]+/?", part.path):
            return
        if not part.query and re.fullmatch(
            r"/de/(?:de|en)/images/products/[a-z0-9_-]+[.](?:jpg|png)", part.path
        ):
            return
        if not part.query and re.fullmatch(
            r"/de/(?:de|en)/(?:assembly_instructions|manuals)/[a-z0-9_-]+__AA-[0-9-]+[.]pdf",
            part.path,
        ):
            return
    elif re.fullmatch(r"cdn[1-4][.]jysk[.]com", part.netloc):
        if not part.query and re.fullmatch(r"/getimage/[a-zA-Z0-9._-]+/[0-9]+", part.path):
            return
        if not part.query and re.fullmatch(r"/ttr/ai/[0-9]+[.]pdf", part.path):
            return
    elif part.netloc == "jysk.de":
        _public_url(url)
        return
    elif part.netloc == "api.salesitem.ingka.com":
        if part.path == "/availabilities/ru/de" and re.fullmatch(
            r"itemNos=[0-9]{8}&zip=[0-9]{5}", part.query
        ):
            return
    raise ValueError("unsupported source URL")


def discover_ikea_articles(page: str, *, source_url: str) -> list[str]:
    """Read exact product links from one selected category page, without inferring product facts."""
    location = urlsplit(source_url)
    if location.netloc != "www.ikea.com" or not re.fullmatch(
        r"/de/(?:de|en)/cat/[a-z0-9-]+/?", location.path
    ):
        raise ValueError("expected an explicit IKEA Germany category page")
    _source_url(source_url)
    if len(page.encode("utf-8")) > MAX_BYTES:
        raise ValueError("category page exceeds source limit")
    links = set()

    class Links(HTMLParser):
        def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
            if tag != "a":
                return
            href = dict(attrs).get("href")
            if not href:
                return
            url = urljoin(source_url, href)
            part = urlsplit(url)
            if (
                part.netloc == "www.ikea.com"
                and not part.query
                and not part.fragment
                and re.fullmatch(r"/de/(?:de|en)/p/[a-z0-9-]+-s?[0-9]{8}/?", part.path)
            ):
                links.add(url)

    Links().feed(page)
    return sorted(links)


def _wire_response(url: str, client: str | None, timeout: float) -> FetchResponse:
    _source_url(url)
    maximum = MAX_MANUAL_BYTES if urlsplit(url).path.endswith(".pdf") else MAX_BYTES
    headers = {"User-Agent": "RoomCraft-course-catalogue-review/1.0"}
    if urlsplit(url).netloc == "api.salesitem.ingka.com":
        if not client or not re.fullmatch(r"[A-Za-z0-9_-]{1,200}", client):
            raise ValueError("stock capture needs the normal website public client identifier")
        headers.update({"Accept": "application/json;version=2", "x-client-id": client})
    try:
        opener = urllib.request.build_opener(_ProductRedirect())
        with opener.open(urllib.request.Request(url, headers=headers), timeout=timeout) as response:
            data = response.read(maximum + 1)
            return FetchResponse(
                response.status,
                {
                    "content-type": response.headers.get("Content-Type", ""),
                    "final-url": response.url,
                },
                data[:maximum],
                complete=len(data) <= maximum,
                error="BODY_TOO_LARGE" if len(data) > maximum else None,
            )
    except urllib.error.HTTPError as error:
        return FetchResponse(
            error.code, {"retry-after": error.headers.get("Retry-After", "")}, b"", False
        )
    except (OSError, ValueError):
        return FetchResponse(None, {}, b"", False, "SOURCE_REQUEST_FAILED")


def _fetch_response(url: str, client: str | None, timeout: float) -> FetchResponse:
    """Bound DNS, TLS, headers and the complete body with a killable worker."""
    _source_url(url)
    try:
        process = subprocess.run(
            [
                sys.executable,
                "-m",
                "roomcraft_api.catalogue_collect",
                "_fetch",
                url,
                client or "",
                str(timeout),
            ],
            timeout=timeout,
            capture_output=True,
            check=True,
        )
        value = json.loads(process.stdout)
        return FetchResponse(
            value["status"],
            value["headers"],
            base64.b64decode(value["body"], validate=True),
            value["complete"],
            value["error"],
        )
    except subprocess.TimeoutExpired:
        return FetchResponse(None, {}, b"", False, "REQUEST_TIMEOUT")
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError):
        return FetchResponse(None, {}, b"", False, "SOURCE_WORKER_FAILED")


class SourceCollector:
    """One sequential process captures evidence. Request headers are never written to receipts."""

    def __init__(self, run: Path, *, stock_client_id: str | None = None) -> None:
        self.run = run
        self.stock_client_id = stock_client_id
        self.next_request = 0.0
        self.deadline = time.monotonic() + 600

    def capture(self, stem: str, url: str, *, stock: bool = False) -> tuple[bytes, dict]:
        receipt_path = self.run / (stem + ".json")
        body_path = self.run / (stem + ".body")
        if receipt_path.exists():
            receipt = json.loads(receipt_path.read_text())
            if receipt["request_url"] != url:
                raise ValueError("saved capture belongs to a different URL")
            if receipt["status"] in STOP_STATUSES:
                raise SourceAccessStopped("saved source denial requires a new reviewed run")
            if receipt["status"] != 200 or not receipt["complete"]:
                raise ValueError("saved capture failed; inspect it before starting a new run")
            body = body_path.read_bytes()
            if _hash(body) != receipt["sha256"]:
                raise ValueError("saved source bytes changed")
            return body, receipt
        time.sleep(max(0, self.next_request - time.monotonic()))
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            raise SourceAccessStopped("batch time limit reached; completed captures retained")
        if stock and not self.stock_client_id:
            raise ValueError("stock capture needs the normal website public client identifier")
        started = datetime.now(UTC)
        receipt = {"request_url": url, "requested_at": started.isoformat()}
        response = _fetch_response(url, self.stock_client_id if stock else None, min(20, remaining))
        data = response.body
        received_at = datetime.now(UTC)
        # The measured website clock can lead ours by a few milliseconds. Preserve
        # its timestamp and finish the observation after the real local clock catches up.
        # Cached source dates are never advanced and the stock parser stays strict.
        if stock and response.status == 200 and response.complete:
            try:
                stamp = json.loads(data).get("timestamp")
                timestamp = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
                if timestamp.utcoffset() is not None:
                    lead = (timestamp - datetime.now(UTC)).total_seconds()
                    if 0 < lead <= 1:
                        time.sleep(lead + 0.001)
            except (AttributeError, ValueError, TypeError):
                pass  # Invalid source timestamps are rejected by the existing stock parser.
        receipt.update(
            status=response.status,
            complete=response.complete,
            error=response.error,
            final_url=response.headers.get("final-url", url),
            sha256=_hash(data),
            bytes=len(data),
            content_type=response.headers.get("content-type"),
            retry_after=response.headers.get("retry-after"),
        )
        if response.status == 200 and response.complete:
            _write_bytes(body_path, data)
        self.next_request = time.monotonic() + 2
        receipt["observed_at"] = datetime.now(UTC).isoformat()
        receipt["received_at"] = received_at.isoformat()
        _write(receipt_path, receipt)
        if receipt["status"] in STOP_STATUSES:
            raise SourceAccessStopped("source denied access; batch stopped, receipt retained")
        if receipt["status"] != 200 or not response.complete:
            raise ValueError("source request failed; receipt retained")
        return data, receipt

    def product(self, index: int, item: SourceItem, postal_code: str) -> dict:
        raw, receipt = self.capture(f"{index:03}-product", str(item.url))
        extractor = extract_ikea_candidate if item.retailer == "ikea_de" else extract_jysk_candidate
        product = extractor(
            raw.decode("utf-8"),
            url=receipt["final_url"],
            variant_id=item.variant,
            category=item.category,
            observed_at=datetime.fromisoformat(receipt["observed_at"]),
        )
        text = None
        if item.retailer == "ikea_de":
            english_url = str(item.url).replace("/de/de/", "/de/en/", 1)
            english, captured = self.capture(f"{index:03}-english", english_url)
            text = ikea_english_text(
                product,
                english.decode("utf-8"),
                url=captured["final_url"],
                observed_at=datetime.fromisoformat(captured["observed_at"]),
            )
            product = apply_english_text(product, text)
            if self.stock_client_id:
                url = f"https://api.salesitem.ingka.com/availabilities/ru/de?itemNos={item.variant}&zip={postal_code}"
                stock, captured = self.capture(f"{index:03}-stock", url, stock=True)
                product = enrich_ikea_availability(
                    product,
                    stock,
                    source_url=url,
                    postal_code=postal_code,
                    observed_at=datetime.fromisoformat(captured["observed_at"]),
                    item_type=item.item_type,
                )
        photo = None
        if product.image_url is not None:
            image, captured = self.capture(f"{index:03}-image", str(product.image_url))
            width, height, mime = image_dimensions(image)
            product.image_sha256 = _hash(image)
            photo = PhotoReference(
                original_url=product.image_url,
                source_hash=product.image_sha256,
                evidence=Evidence(
                    url=product.product_url,
                    observed_at=datetime.fromisoformat(captured["observed_at"]),
                    locator="Exact Product image URL and separately captured image bytes",
                    excerpt=json.dumps(
                        {
                            "article_number": item.variant,
                            "image_url": str(product.image_url),
                            "source_page_hash": receipt["sha256"],
                            "image_hash": product.image_sha256,
                            "width_px": width,
                            "height_px": height,
                        },
                        separators=(",", ":"),
                    ),
                ),
                byte_length=len(image),
                width_px=width,
                height_px=height,
                mime_type=mime,
                rights=ImageRights(
                    status="unconfirmed",
                    scope=(
                        "Exact product image captured for catalogue review. "
                        "Image-use rights remain unconfirmed."
                    ),
                ),
            )
        return {
            "product": product.model_dump(mode="json"),
            "colour_label_en": text.colour_label if text else None,
            "photo": photo.model_dump(mode="json") if photo else None,
            "status": "needs_review",
            "next_step": (
                "Review the exact article, English finish and photo in the media manifest. "
                "Run catalogue:drawings with this collection before publication."
            ),
        }


def collect_batch(
    manifest: Path, run: Path, *, resume: bool = False, stock_client_id: str | None = None
) -> dict:
    """Collect exact source items, retaining completed captures and stopping on access denials."""
    raw = manifest.read_bytes()
    if len(raw) > 1_000_000:
        raise ValueError("collection manifest exceeds limit")
    batch = CollectionBatch.model_validate_json(raw)
    identity = _hash(raw)
    if resume:
        if json.loads((run / "started.json").read_text())["manifest_hash"] != identity:
            raise ValueError("resume requires the original manifest")
    else:
        run.mkdir(parents=True, exist_ok=False)
        _write(
            run / "started.json",
            {"manifest_hash": identity, "started_at": datetime.now(UTC).isoformat()},
        )
        with (run / "manifest-input.json").open("xb") as handle:
            handle.write(raw)
    collector = SourceCollector(run, stock_client_id=stock_client_id)
    results = []
    for index, item in enumerate(batch.items):
        output = run / f"{index:03}-result.json"
        if output.exists():
            result = json.loads(output.read_text())
            if result["product_id"] != item.product_id:
                raise ValueError("saved result belongs to a different product")
        else:
            try:
                result = collector.product(index, item, batch.postal_code)
            except SourceAccessStopped:
                raise
            except ValueError as error:
                result = {"status": "error", "error": str(error)}
            result["product_id"] = item.product_id
            _write(output, result)
        results.append(result)
    return {
        "products": len(results),
        "needs_review": sum(r["status"] == "needs_review" for r in results),
        "errors": sum(r["status"] == "error" for r in results),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("run", type=Path)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument(
        "--stock-client-file",
        type=Path,
        help="Private file holding the website public client identifier",
    )
    args = parser.parse_args()
    try:
        client = args.stock_client_file.read_text().strip() if args.stock_client_file else None
        result = collect_batch(args.manifest, args.run, resume=args.resume, stock_client_id=client)
        print(json.dumps(result))
        return int(bool(result["errors"]))
    except (ValueError, OSError):
        print(
            json.dumps(
                {"status": "stopped", "detail": "Inspect retained captures before continuing."}
            )
        )
        return 1


if __name__ == "__main__":
    if len(sys.argv) == 5 and sys.argv[1] == "_fetch":
        response = _wire_response(sys.argv[2], sys.argv[3] or None, float(sys.argv[4]))
        print(
            json.dumps(
                {
                    "status": response.status,
                    "headers": dict(response.headers),
                    "body": base64.b64encode(response.body).decode("ascii"),
                    "complete": response.complete,
                    "error": response.error,
                }
            )
        )
    else:
        raise SystemExit(main())
