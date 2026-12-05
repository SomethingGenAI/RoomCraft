"""Operator-run public product-page refresh; retained evidence, never automatic approval.

Only exact input product URLs are fetched. Output is a new ignored evidence directory;
no catalogue, database or previous run is mutated. No images, retries or scheduling.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import http.client
import json
import os
import re
import stat
import subprocess
import sys
import time
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from pydantic import BaseModel, ConfigDict, Field

from roomcraft_schema.catalogue import CatalogueFile, CatalogueProduct

from .catalogue_refresh import refresh_product

REPOSITORY = Path(__file__).resolve().parents[3]
MAX_INPUT_BYTES = 8_000_000
MAX_TOTAL_INPUT_BYTES = 32_000_000
STOP_STATUSES = {401, 403, 407, 429, 451, 503}
REDIRECT_STATUSES = {301, 302, 303, 307, 308}


class UnsupportedAcquisitionPlatform(ValueError):
    """The operator command requires POSIX advisory locks and no-follow file opens."""


class AcquisitionLimits(BaseModel):
    """Operator may lower bounded limits, but cannot remove pacing or resource ceilings."""

    model_config = ConfigDict(extra="forbid", frozen=True)
    max_products: int = Field(default=10, ge=1, le=20, strict=True)
    max_requests: int = Field(default=20, ge=1, le=40, strict=True)
    max_redirects: int = Field(default=1, ge=0, le=2, strict=True)
    max_body_bytes: int = Field(default=10_000_000, ge=1, le=10_000_000, strict=True)
    max_total_body_bytes: int = Field(default=50_000_000, ge=1, le=100_000_000, strict=True)
    request_timeout_seconds: float = Field(default=20, ge=0.1, le=30)
    batch_timeout_seconds: float = Field(default=180, ge=0.1, le=600)
    min_interval_seconds: float = Field(default=2, ge=2, le=60)


@dataclass(frozen=True)
class FetchResponse:
    """One GET only. Body is exact received bytes, possibly a bounded failure prefix."""

    status: int | None
    headers: Mapping[str, str]
    body: bytes
    complete: bool = True
    error: str | None = None


Transport = Callable[[str, float, int], FetchResponse]


def _hash(raw: bytes) -> str:
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def _public_url(url: str) -> None:
    part = urlsplit(url)
    if (
        len(url) > 2048
        or not url.isascii()
        or any(char.isspace() for char in url)
        or "?" in url
        or "#" in url
        or part.scheme != "https"
        or part.netloc not in {"www.ikea.com", "jysk.de"}
        or part.query
        or part.fragment
        or re.fullmatch(r"/[a-zA-Z0-9/_-]+", part.path) is None
        or "//" in part.path
    ):
        raise ValueError("UNSAFE_PRODUCT_URL")
    if part.netloc == "www.ikea.com":
        valid = re.fullmatch(r"/de/de/p/[a-z0-9-]+-s?[0-9]{8}/?", part.path)
    else:
        # JYSK pages use category/subcategory/product slugs; category pages are excluded.
        valid = re.fullmatch(r"/[a-z0-9-]+/[a-z0-9-]+/[a-z0-9-]+/?", part.path)
    if valid is None:
        raise ValueError("UNSUPPORTED_PRODUCT_URL")


def _product_url(product: CatalogueProduct) -> str:
    url = str(product.product_url)
    _public_url(url)
    part = urlsplit(url)
    if product.retailer_id == "ikea_de":
        variant = product.variant_id.replace(".", "")
        if (
            part.netloc != "www.ikea.com"
            or re.fullmatch(r"[0-9]{8}", variant) is None
            or not re.search(r"-s?" + variant + r"/?$", part.path)
        ):
            raise ValueError("SOURCE_IDENTITY_MISMATCH")
    elif product.retailer_id != "jysk_de" or (
        part.netloc != "jysk.de" or re.fullmatch(r"[0-9]{5,12}", product.variant_id) is None
    ):
        raise ValueError("SOURCE_IDENTITY_MISMATCH")
    return url


def _wire_get(url: str, timeout: float, max_bytes: int) -> FetchResponse:
    """Private worker: direct TLS only, with no cookies, auth, proxy or redirect machinery."""
    _public_url(url)
    if not 0 < timeout <= 30 or not 1 <= max_bytes <= 10_000_000:
        raise ValueError("INVALID_TRANSPORT_LIMIT")
    part = urlsplit(url)
    connection = http.client.HTTPSConnection(part.hostname, timeout=timeout)
    status = None
    headers: dict[str, str] = {}
    body = bytearray()
    try:
        connection.request(
            "GET",
            part.path,
            headers={
                "User-Agent": "RoomCraft-course-catalogue-review/1.0",
                "Accept": "text/html,application/xhtml+xml",
                "Accept-Encoding": "identity",
            },
        )
        response = connection.getresponse()
        status = response.status
        for key in (
            "content-type",
            "content-length",
            "content-encoding",
            "location",
            "retry-after",
        ):
            value = response.getheader(key)
            if value is not None:
                headers[key] = value[:4096]
        if status in STOP_STATUSES:
            # Capture denial/rate-limit status without waiting for a challenge body to finish.
            return FetchResponse(status, headers, b"", False, "ACCESS_RESPONSE_BODY_NOT_READ")
        while len(body) <= max_bytes:
            chunk = response.read(min(65_536, max_bytes + 1 - len(body)))
            if not chunk:
                if response.length not in {None, 0}:
                    return FetchResponse(status, headers, bytes(body), False, "INCOMPLETE_BODY")
                return FetchResponse(status, headers, bytes(body))
            body.extend(chunk)
        return FetchResponse(status, headers, bytes(body[:max_bytes]), False, "BODY_TOO_LARGE")
    except (OSError, http.client.HTTPException):
        return FetchResponse(status, headers, bytes(body), False, "NETWORK_ERROR")
    finally:
        connection.close()


def public_get(url: str, timeout: float, max_bytes: int) -> FetchResponse:
    """Bound the whole GET, including DNS/TLS/slow headers, with a killable subprocess."""
    _public_url(url)
    if not 0 < timeout <= 30 or not 1 <= max_bytes <= 10_000_000:
        raise ValueError("INVALID_TRANSPORT_LIMIT")
    try:
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "roomcraft_api.catalogue_acquire",
                "_get",
                url,
                str(timeout),
                str(max_bytes),
            ],
            capture_output=True,
            timeout=timeout,
            check=True,
        )
        value = json.loads(result.stdout)
        return FetchResponse(
            value["status"],
            value["headers"],
            base64.b64decode(value["body"], validate=True),
            value["complete"],
            value["error"],
        )
    except subprocess.TimeoutExpired:
        # A killed worker cannot provide a trustworthy partial observation.
        return FetchResponse(None, {}, b"", False, "REQUEST_TIMEOUT")
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError):
        return FetchResponse(None, {}, b"", False, "TRANSPORT_ERROR")


def _read_input(path: Path) -> bytes:
    # Reject FIFOs/devices and final symlinks before reading; never wait on a pipe.
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as handle:
        if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
            raise ValueError("INPUT_MUST_BE_REGULAR_FILE")
        raw = handle.read(MAX_INPUT_BYTES + 1)
    if len(raw) > MAX_INPUT_BYTES:
        raise ValueError("INPUT_TOO_LARGE")
    return raw


def _inputs(paths: Sequence[Path]) -> tuple[list[dict], dict[str, CatalogueProduct]]:
    if not 1 <= len(paths) <= 20:
        raise ValueError("INPUT_FILE_LIMIT")
    records, products, identities = [], {}, set()
    total = 0
    for index, path in enumerate(paths):
        raw = _read_input(path)
        total += len(raw)
        if total > MAX_TOTAL_INPUT_BYTES:
            raise ValueError("TOTAL_INPUT_LIMIT")
        value = json.loads(raw)
        candidates = (
            CatalogueFile.model_validate(value).products
            if isinstance(value, dict) and "products" in value
            else [CatalogueProduct.model_validate(value)]
        )
        for product in candidates:
            variant = (
                product.variant_id.replace(".", "")
                if product.retailer_id == "ikea_de"
                else product.variant_id
            )
            identity = (product.retailer_id, variant)
            if product.id in products or identity in identities:
                raise ValueError("DUPLICATE_INPUT_PRODUCT")
            products[product.id] = product
            identities.add(identity)
        records.append(
            {
                "original_path": str(path.absolute()),
                "path": f"inputs/{index:03d}.json",
                "sha256": _hash(raw),
                "bytes": len(raw),
                "product_ids": [p.id for p in candidates],
                "raw": raw,
            }
        )
    return records, products


def _prepare_output(output: Path) -> Path:
    root = REPOSITORY / "artifacts" / "catalogue-refresh"
    output = output.absolute()
    if (
        output.parent != root
        or re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,95}", output.name) is None
    ):
        raise ValueError("OUTPUT_MUST_BE_NEW_IGNORED_RUN_DIRECTORY")
    for parent in (root.parent, root):
        if parent.is_symlink():
            raise ValueError("OUTPUT_SYMLINK_FORBIDDEN")
        parent.mkdir(mode=0o700, exist_ok=True)
    return output


@contextmanager
def _operator_lock(output: Path) -> Iterator[None]:
    # Importing the module (including --help) remains portable. Never run without a lock.
    if os.name != "posix" or not hasattr(os, "O_NOFOLLOW"):
        raise UnsupportedAcquisitionPlatform("Use Linux, macOS or WSL2 for catalogue refresh")
    try:
        import fcntl
    except ImportError as exc:
        raise UnsupportedAcquisitionPlatform("POSIX advisory locking is unavailable") from exc
    output = _prepare_output(output)
    fd = os.open(output.parent / ".acquire.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "rb") as handle:
        if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
            raise ValueError("INVALID_OPERATOR_LOCK")
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError("ANOTHER_ACQUISITION_RUNNING") from None
        yield
        # Closing the descriptor also releases this lock after errors or process termination.


def _new_run(output: Path) -> Path:
    output = _prepare_output(output)
    output.mkdir(mode=0o700)  # Exclusive reservation; a concurrent run cannot reuse this name.
    for child in ("inputs", "sources", "candidates", "receipts"):
        (output / child).mkdir(mode=0o700)
    return output


def _write(path: Path, value: bytes | dict) -> str:
    raw = value if isinstance(value, bytes) else (json.dumps(value, indent=2) + "\n").encode()
    with path.open("xb") as handle:
        handle.write(raw)
    return _hash(raw)


def _code_hashes() -> dict[str, str]:
    sources = sorted((REPOSITORY / "api/src/roomcraft_api").glob("catalogue*.py"))
    sources += sorted((REPOSITORY / "schema/roomcraft_schema").glob("*.py"))
    return {str(path.relative_to(REPOSITORY)): _hash(path.read_bytes()) for path in sources}


def _acquire_run(
    inputs: Sequence[Path],
    product_ids: Sequence[str],
    output: Path,
    *,
    limits: AcquisitionLimits | None = None,
    transport: Transport = public_get,
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
    monotonic: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], None] = time.sleep,
) -> dict:
    """Acquire an explicit bounded selection, returning the written final run manifest."""
    limits = AcquisitionLimits.model_validate((limits or AcquisitionLimits()).model_dump())
    if not 1 <= len(product_ids) <= limits.max_products or len(set(product_ids)) != len(
        product_ids
    ):
        raise ValueError("INVALID_BATCH_SELECTION")
    records, products = _inputs(inputs)
    if any(key not in products for key in product_ids):
        raise ValueError("UNKNOWN_PRODUCT_SELECTION")
    output = _new_run(output)
    for record in records:
        _write(output / record["path"], record.pop("raw"))
    code = _code_hashes()
    manifest = {
        "kind": "catalogue_acquisition_review_run_v1",
        "started_at": now().isoformat(),
        "limits": limits.model_dump(),
        "inputs": records,
        "code_sha256": code,
        "selected_product_ids": list(product_ids),
        "images_acquired": False,
        "automatic_approval": False,
        "transport": "public_https" if transport is public_get else "injected_test_transport",
    }
    _write(output / "started.json", manifest)
    start = monotonic()
    next_request = start
    requests = total_bytes = 0
    stop = None
    receipts = []
    for index, product_id in enumerate(product_ids):
        product = products[product_id]
        receipt = {
            "product_id": product_id,
            "retailer_id": product.retailer_id,
            "variant_id": product.variant_id,
            "input_product_sha256": _hash(product.model_dump_json().encode()),
            "request_url": str(product.product_url),
            "status": "failed",
            "error": stop,
            "requests": [],
        }
        if stop:
            receipt["status"] = "skipped"
        else:
            try:
                url = _product_url(product)
            except ValueError as exc:
                receipt["error"] = str(exc)
            else:
                for hop in range(limits.max_redirects + 1):
                    remaining = limits.batch_timeout_seconds - (monotonic() - start)
                    delay = max(0, next_request - monotonic())
                    if remaining <= delay or requests >= limits.max_requests:
                        stop = "BATCH_TIME_LIMIT" if remaining <= delay else "REQUEST_LIMIT"
                        receipt["error"] = stop
                        if not receipt["requests"]:
                            receipt["status"] = "skipped"
                        break
                    if total_bytes >= limits.max_total_body_bytes:
                        stop = receipt["error"] = "TOTAL_BODY_LIMIT"
                        if not receipt["requests"]:
                            receipt["status"] = "skipped"
                        break
                    if delay:
                        sleep(delay)
                    timeout = min(
                        limits.request_timeout_seconds,
                        limits.batch_timeout_seconds - (monotonic() - start),
                    )
                    if timeout <= 0:
                        stop = receipt["error"] = "BATCH_TIME_LIMIT"
                        if not receipt["requests"]:
                            receipt["status"] = "skipped"
                        break
                    cap = min(limits.max_body_bytes, limits.max_total_body_bytes - total_bytes)
                    request_start = monotonic()
                    requested_at = now().isoformat()
                    try:
                        response = transport(url, timeout, cap)
                    except (OSError, TimeoutError):
                        response = FetchResponse(None, {}, b"", False, "TRANSPORT_ERROR")
                    elapsed = monotonic() - request_start
                    next_request = monotonic() + limits.min_interval_seconds
                    requests += 1
                    body = response.body[:cap]
                    total_bytes += len(body)
                    stamp = now()
                    source_path = f"sources/{index:03d}-{hop}.body"
                    headers = {k.lower(): v for k, v in response.headers.items()}
                    attempt = {
                        "request_url": url,
                        "final_url": url,
                        "requested_at": requested_at,
                        "finished_at": stamp.isoformat(),
                        "elapsed_seconds": round(elapsed, 6),
                        "http_status": response.status,
                        "headers": headers,
                        "body_path": source_path,
                        "body_sha256": _write(output / source_path, body),
                        "body_bytes": len(body),
                        "body_complete": response.complete and len(response.body) <= cap,
                        "error": response.error,
                    }
                    receipt["requests"].append(attempt)
                    if response.status in STOP_STATUSES:
                        stop = receipt["error"] = "RETAILER_ACCESS_OR_RATE_LIMIT"
                        break
                    if elapsed >= timeout or monotonic() - start >= limits.batch_timeout_seconds:
                        receipt["error"] = "REQUEST_TIMEOUT"
                        break
                    if response.error or not attempt["body_complete"]:
                        receipt["error"] = response.error or "BODY_TOO_LARGE"
                        break
                    if response.status in REDIRECT_STATUSES:
                        redirected = urljoin(url, headers.get("location", ""))
                        try:
                            _public_url(redirected)
                            if redirected.rstrip("/") != url.rstrip("/") or redirected == url:
                                raise ValueError("UNSAFE_REDIRECT")
                        except ValueError:
                            receipt["error"] = "UNSAFE_REDIRECT"
                            break
                        if hop == limits.max_redirects:
                            receipt["error"] = "REDIRECT_LIMIT"
                            break
                        url = redirected
                        continue
                    if response.status != 200:
                        receipt["error"] = "HTTP_STATUS"
                        break
                    mime = headers.get("content-type", "").split(";")[0].strip().lower()
                    if mime not in {"text/html", "application/xhtml+xml"} or headers.get(
                        "content-encoding", "identity"
                    ).lower() not in {"identity", ""}:
                        receipt["error"] = "UNSUPPORTED_RESPONSE_ENCODING"
                        break
                    try:
                        fresh = refresh_product(product, body.decode("utf-8"), observed_at=stamp)
                    except (ValueError, RecursionError):
                        receipt["error"] = "SOURCE_VALIDATION_FAILED"
                        break
                    candidate_path = f"candidates/{index:03d}.json"
                    receipt.update(
                        status="needs_review",
                        error=None,
                        observed_at=stamp.isoformat(),
                        final_url=url,
                        candidate_path=candidate_path,
                        candidate_sha256=_write(
                            output / candidate_path,
                            (fresh.model_dump_json(indent=2) + "\n").encode(),
                        ),
                    )
                    break
        path = f"receipts/{index:03d}.json"
        receipts.append({"path": path, "sha256": _write(output / path, receipt), **receipt})
    changed = code != _code_hashes()
    manifest.update(
        finished_at=now().isoformat(),
        receipts=receipts,
        counts={
            status: sum(r["status"] == status for r in receipts)
            for status in ("needs_review", "failed", "skipped")
        },
        requests=requests,
        retained_body_bytes=total_bytes,
        stop_reason=stop,
        code_changed_during_run=changed,
        reviewable=not changed,
    )
    _write(output / "manifest.json", manifest)
    return manifest


def acquire(
    inputs: Sequence[Path],
    product_ids: Sequence[str],
    output: Path,
    *,
    limits: AcquisitionLimits | None = None,
    transport: Transport = public_get,
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
    monotonic: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], None] = time.sleep,
) -> dict:
    """Acquire an explicit selection; only one operator run per checkout may run at once."""
    with _operator_lock(output):
        return _acquire_run(
            inputs,
            product_ids,
            output,
            limits=limits,
            transport=transport,
            now=now,
            monotonic=monotonic,
            sleep=sleep,
        )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", action="append", required=True, type=Path)
    parser.add_argument("--product", action="append", required=True)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--max-products", type=int, default=10)
    parser.add_argument("--max-requests", type=int, default=20)
    args = parser.parse_args()
    try:
        manifest = acquire(
            args.input,
            args.product,
            args.output,
            limits=AcquisitionLimits(
                max_products=args.max_products, max_requests=args.max_requests
            ),
        )
    except UnsupportedAcquisitionPlatform as exc:
        print(json.dumps({"status": "error", "code": "UNSUPPORTED_PLATFORM", "detail": str(exc)}))
        return 1
    except (ValueError, OSError) as exc:
        print(json.dumps({"status": "error", "code": type(exc).__name__}))
        return 1
    print(json.dumps({"status": "recorded", "counts": manifest["counts"]}))
    return int(
        bool(manifest["counts"]["failed"] or manifest["counts"]["skipped"])
        or not manifest["reviewable"]
    )


if __name__ == "__main__":
    if len(sys.argv) == 5 and sys.argv[1] == "_get":
        response = _wire_get(sys.argv[2], float(sys.argv[3]), int(sys.argv[4]))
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
