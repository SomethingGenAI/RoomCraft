"""Authored source fixtures and local transports only; no retailer/network calls."""

import hashlib
import json
import os
import subprocess
from datetime import timedelta
from pathlib import Path
from unittest.mock import Mock

import pytest
from catalogue_fixtures import NOW, make_catalogue

from roomcraft_api import catalogue_acquire as module
from roomcraft_api.catalogue_acquire import AcquisitionLimits, FetchResponse, acquire, public_get
from roomcraft_schema.catalogue import CatalogueProduct

URL = "https://www.ikea.com/de/de/p/synthetic-chair-12345678/"
URL2 = "https://www.ikea.com/de/de/p/synthetic-chair-87654321/"


def page(variant: str = "12345678", url: str = URL, *, jysk: bool = False) -> bytes:
    product = {
        "@type": "Product",
        "sku" if jysk else "mpn": variant,
        "name": "Synthetic chair",
        "width": "45 cm",
        "depth": "50 cm",
        "height": "80 cm",
        "offers": {
            "@type": "Offer",
            "url": url,
            "price": "25.99",
            "priceCurrency": "EUR",
            "availability": "https://schema.org/InStock",
        },
    }
    return ('<script type="application/ld+json">' + json.dumps(product) + "</script>").encode()


def response(body: bytes | None = None, status: int = 200, **headers: str) -> FetchResponse:
    return FetchResponse(
        status,
        {"content-type": "text/html; charset=utf-8", **headers},
        page() if body is None else body,
    )


@pytest.fixture
def setup(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path, CatalogueProduct]:
    monkeypatch.setattr(module, "REPOSITORY", tmp_path)
    source = tmp_path / "schema/roomcraft_schema/catalogue.py"
    source.parent.mkdir(parents=True)
    source.write_bytes(b"# synthetic schema code identity")
    product = make_catalogue().products[0]
    data = product.model_dump(mode="json")
    data.update(retailer_id="ikea_de", variant_id="12345678", product_url=URL)
    product = CatalogueProduct.model_validate(data)
    path = tmp_path / "original.json"
    path.write_bytes(b"  \n" + product.model_dump_json(indent=3).encode() + b"\n\n")
    return path, tmp_path / "artifacts/catalogue-refresh/test-run", product


def run(
    setup: tuple[Path, Path, CatalogueProduct],
    replies: list[FetchResponse | Exception],
    *,
    limits: AcquisitionLimits | None = None,
    elapsed: float = 0.25,
    ids: list[str] | None = None,
) -> tuple[dict, list[tuple[str, float, int]]]:
    source, output, product = setup
    clock = [0.0]
    calls = []

    def transport(url: str, timeout: float, cap: int) -> FetchResponse:
        calls.append((url, timeout, cap))
        clock[0] += elapsed
        result = replies.pop(0)
        if isinstance(result, Exception):
            raise result
        return result

    def sleep(delay: float) -> None:
        clock[0] += delay

    result = acquire(
        [source],
        ids or [product.id],
        output,
        limits=limits,
        transport=transport,
        monotonic=lambda: clock[0],
        now=lambda: NOW + timedelta(seconds=clock[0]),
        sleep=sleep,
    )
    assert json.loads((output / "manifest.json").read_bytes()) == result
    return result, calls


def add_product(setup: tuple[Path, Path, CatalogueProduct]) -> list[str]:
    source, _, product = setup
    catalogue = make_catalogue()
    data = product.model_dump(mode="json")
    data.update(id="second_product", variant_id="87654321", product_url=URL2)
    second = CatalogueProduct.model_validate(data)
    catalogue.products = [product, second]
    source.write_bytes(catalogue.model_dump_json(indent=4).encode() + b"\n\n")
    return [product.id, second.id]


def test_acquired_evidence_preserves_exact_input_and_resets_review(
    setup: tuple[Path, Path, CatalogueProduct],
) -> None:
    source, output, _ = setup
    before = source.read_bytes()
    report, calls = run(setup, [response()])
    assert calls == [(URL, 20, 10_000_000)]
    assert source.read_bytes() == before == (output / "inputs/000.json").read_bytes()
    assert report["inputs"][0]["sha256"] == "sha256:" + hashlib.sha256(before).hexdigest()
    assert report["code_sha256"] and not report["code_changed_during_run"]
    assert report["counts"] == {"needs_review": 1, "failed": 0, "skipped": 0}
    receipt = report["receipts"][0]
    original_receipt = (output / receipt["path"]).read_bytes()
    assert receipt["sha256"] == "sha256:" + hashlib.sha256(original_receipt).hexdigest()
    attempt = receipt["requests"][0]
    assert attempt["body_sha256"] == "sha256:" + hashlib.sha256(page()).hexdigest()
    assert (output / attempt["body_path"]).read_bytes() == page()
    fresh = CatalogueProduct.model_validate_json((output / receipt["candidate_path"]).read_bytes())
    assert fresh.price.amount == "25.99"
    assert (
        fresh.approval is fresh.image_sha256 is fresh.installation is fresh.complete_for_use is None
    )
    assert fresh.availability.state == "unknown" and fresh.availability.postal_codes == []
    assert fresh.identity_evidence.observed_at.isoformat() == receipt["observed_at"]
    assert report["images_acquired"] is False and report["automatic_approval"] is False


@pytest.mark.parametrize(
    "body", [b"challenge/error page", page("87654321"), page(url=URL + "sibling"), b"\xff"]
)
def test_invalid_source_retained_without_advancing_facts(
    setup: tuple[Path, Path, CatalogueProduct], body: bytes
) -> None:
    source, output, _ = setup
    before = source.read_bytes()
    report, _ = run(setup, [response(body)])
    receipt = report["receipts"][0]
    assert receipt["error"] == "SOURCE_VALIDATION_FAILED" and "observed_at" not in receipt
    assert (output / receipt["requests"][0]["body_path"]).read_bytes() == body
    assert source.read_bytes() == before and not list((output / "candidates").iterdir())


@pytest.mark.parametrize("status", [401, 403, 407, 429, 451, 503])
def test_denial_or_rate_limit_stops_whole_batch_without_retry(
    setup: tuple[Path, Path, CatalogueProduct], status: int
) -> None:
    ids = add_product(setup)
    report, calls = run(
        setup, [response(b"access denied", status, **{"retry-after": "3600"})], ids=ids
    )
    assert len(calls) == 1 and report["selected_product_ids"] == ids
    assert report["counts"] == {"needs_review": 0, "failed": 1, "skipped": 1}
    assert report["stop_reason"] == "RETAILER_ACCESS_OR_RATE_LIMIT"
    assert report["receipts"][1]["requests"] == []
    assert report["receipts"][0]["requests"][0]["headers"]["retry-after"] == "3600"


def test_partial_failure_and_pacing_keep_denominator(
    setup: tuple[Path, Path, CatalogueProduct],
) -> None:
    ids = add_product(setup)
    report, calls = run(
        setup, [response(b"no longer here", 404), response(page("87654321", URL2))], ids=ids
    )
    assert len(calls) == 2
    assert report["counts"] == {"needs_review": 1, "failed": 1, "skipped": 0}
    assert (
        report["receipts"][1]["requests"][0]["requested_at"]
        == (NOW + timedelta(seconds=2.25)).isoformat()
    )


@pytest.mark.parametrize(
    "target",
    [
        "https://evil.example/product",
        "http://www.ikea.com/de/de/p/synthetic-chair-12345678/",
        URL.replace("12345678", "87654321"),
        URL + "?tracking=1",
        URL + "#anchor",
        "https://user:pass@www.ikea.com/de/de/p/synthetic-chair-12345678/",
        URL.replace("www.ikea.com", "127.0.0.1"),
        "/de/de/p/different-name-12345678/",
    ],
)
def test_unsafe_redirect_is_not_requested(
    setup: tuple[Path, Path, CatalogueProduct], target: str
) -> None:
    report, calls = run(setup, [response(b"redirect", 302, location=target)])
    assert len(calls) == 1 and report["receipts"][0]["error"] == "UNSAFE_REDIRECT"


def test_only_same_path_slash_redirect_is_allowed(
    setup: tuple[Path, Path, CatalogueProduct],
) -> None:
    report, calls = run(setup, [response(b"", 301, location=URL.rstrip("/")), response()])
    assert [call[0] for call in calls] == [URL, URL.rstrip("/")]
    assert report["counts"]["needs_review"] == 1
    assert report["receipts"][0]["final_url"] == URL.rstrip("/")


def test_redirect_count_is_bounded(setup: tuple[Path, Path, CatalogueProduct]) -> None:
    report, calls = run(
        setup, [response(b"", 302, location=URL.rstrip("/")), response(b"", 302, location=URL)]
    )
    assert len(calls) == 2 and report["receipts"][0]["error"] == "REDIRECT_LIMIT"


@pytest.mark.parametrize(
    "failure", [TimeoutError(), FetchResponse(None, {}, b"", False, "REQUEST_TIMEOUT")]
)
def test_timeout_records_failure_without_retry(
    setup: tuple[Path, Path, CatalogueProduct], failure: FetchResponse | Exception
) -> None:
    report, calls = run(setup, [failure])
    assert len(calls) == 1 and report["counts"]["failed"] == 1
    assert "observed_at" not in report["receipts"][0]


def test_late_complete_response_cannot_advance_facts(
    setup: tuple[Path, Path, CatalogueProduct],
) -> None:
    report, _ = run(
        setup, [response()], limits=AcquisitionLimits(request_timeout_seconds=1), elapsed=2
    )
    assert report["receipts"][0]["error"] == "REQUEST_TIMEOUT"


def test_oversized_body_retains_only_bounded_prefix(
    setup: tuple[Path, Path, CatalogueProduct],
) -> None:
    report, calls = run(setup, [response(b"x" * 11)], limits=AcquisitionLimits(max_body_bytes=10))
    receipt = report["receipts"][0]
    assert calls[0][2] == 10 and receipt["error"] == "BODY_TOO_LARGE"
    assert receipt["requests"][0]["body_complete"] is False
    assert (setup[1] / receipt["requests"][0]["body_path"]).read_bytes() == b"x" * 10


@pytest.mark.parametrize(
    "limits,error",
    [
        (AcquisitionLimits(max_requests=1), "REQUEST_LIMIT"),
        (AcquisitionLimits(batch_timeout_seconds=1), "BATCH_TIME_LIMIT"),
        (AcquisitionLimits(max_total_body_bytes=len(page())), "TOTAL_BODY_LIMIT"),
    ],
)
def test_batch_limits_prevent_second_request(
    setup: tuple[Path, Path, CatalogueProduct], limits: AcquisitionLimits, error: str
) -> None:
    ids = add_product(setup)
    report, calls = run(setup, [response()], limits=limits, ids=ids)
    assert len(calls) == 1 and report["stop_reason"] == error
    assert report["receipts"][1]["error"] == error


@pytest.mark.parametrize(
    "headers", [{"content-type": "application/json"}, {"content-encoding": "gzip"}]
)
def test_non_html_or_encoded_response_not_accepted(
    setup: tuple[Path, Path, CatalogueProduct], headers: dict[str, str]
) -> None:
    report, _ = run(setup, [response(**headers)])
    assert report["receipts"][0]["error"] == "UNSUPPORTED_RESPONSE_ENCODING"


@pytest.mark.parametrize(
    "url",
    [
        URL + "?",
        URL + "#",
        URL + "?x=1",
        URL.replace("www.ikea.com", "jysk.de"),
        URL.replace("12345678", "87654321"),
        URL.replace("/de/de/", "/us/en/"),
        "https://www.ikea.com/de/de/p/../secret",
        "https://jysk.de/buro/schreibtische",
    ],
)
def test_bad_input_url_does_not_make_request(
    setup: tuple[Path, Path, CatalogueProduct], url: str
) -> None:
    source, _, product = setup
    data = product.model_dump(mode="json")
    data["product_url"] = url
    source.write_text(json.dumps(data))
    report, calls = run(setup, [])
    assert not calls and report["counts"]["failed"] == 1


def test_jysk_exact_sku_and_offer_support(setup: tuple[Path, Path, CatalogueProduct]) -> None:
    source, _, product = setup
    url = "https://jysk.de/buro/stuehle/synthetic-chair"
    data = product.model_dump(mode="json")
    data.update(retailer_id="jysk_de", variant_id="1234567", product_url=url)
    source.write_text(json.dumps(data))
    report, calls = run(setup, [response(page("1234567", url, jysk=True))])
    assert calls[0][0] == url and report["counts"]["needs_review"] == 1


def test_existing_output_is_never_reused(setup: tuple[Path, Path, CatalogueProduct]) -> None:
    run(setup, [response()])
    before = {p: p.read_bytes() for p in setup[1].rglob("*") if p.is_file()}
    with pytest.raises(FileExistsError):
        run(setup, [])
    assert all(p.read_bytes() == raw for p, raw in before.items())


def test_concurrent_run_cannot_multiply_request_rate(
    setup: tuple[Path, Path, CatalogueProduct],
) -> None:
    source, output, product = setup
    with module._operator_lock(output):
        with pytest.raises(ValueError, match="ANOTHER_ACQUISITION_RUNNING"):
            acquire([source], [product.id], output.with_name("different-run"))
    assert not output.exists() and not output.with_name("different-run").exists()
    report, _ = run(setup, [response()])
    assert report["counts"]["needs_review"] == 1


@pytest.mark.parametrize(
    "bad_output", ["original.json", "artifacts/catalogue-refresh/../escape", "data/output"]
)
def test_output_traversal_or_nonignored_path_rejected(
    setup: tuple[Path, Path, CatalogueProduct], bad_output: str
) -> None:
    source, _, product = setup
    before = source.read_bytes()
    with pytest.raises((ValueError, FileExistsError)):
        acquire([source], [product.id], source.parent / bad_output)
    assert source.read_bytes() == before


def test_symlink_output_root_rejected(setup: tuple[Path, Path, CatalogueProduct]) -> None:
    source, _, _ = setup
    elsewhere = source.parent / "elsewhere"
    elsewhere.mkdir()
    (source.parent / "artifacts").symlink_to(elsewhere, target_is_directory=True)
    with pytest.raises(ValueError, match="SYMLINK"):
        run(setup, [])
    assert list(elsewhere.iterdir()) == []


def test_input_symlink_rejected(setup: tuple[Path, Path, CatalogueProduct]) -> None:
    source, output, product = setup
    link = source.parent / "input-link"
    link.symlink_to(source)
    with pytest.raises(OSError):
        acquire([link], [product.id], output)
    assert not output.exists()


@pytest.mark.parametrize(
    "ids", [[], ["unknown"], ["test_product"] * 2, [str(i) for i in range(21)]]
)
def test_explicit_selection_guard(
    setup: tuple[Path, Path, CatalogueProduct], ids: list[str]
) -> None:
    source, output, _ = setup
    with pytest.raises(ValueError):
        acquire([source], ids, output)
    assert not output.exists()


def test_subprocess_watchdog_bounds_dns_and_body_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    runner = Mock(side_effect=subprocess.TimeoutExpired("worker", 0.2))
    monkeypatch.setattr(module.subprocess, "run", runner)
    result = public_get(URL, 0.2, 100)
    assert result.error == "REQUEST_TIMEOUT" and not result.complete
    assert runner.call_args.kwargs["timeout"] == 0.2
    assert runner.call_args.args[0][2] == "roomcraft_api.catalogue_acquire"


def test_wire_transport_never_follows_redirects_or_loads_cookies(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    reply = Mock(status=302, length=0)
    reply.getheader.side_effect = lambda key: "https://evil.example/" if key == "location" else None
    reply.read.return_value = b""
    connection = Mock()
    connection.getresponse.return_value = reply
    constructor = Mock(return_value=connection)
    monkeypatch.setattr(module.http.client, "HTTPSConnection", constructor)
    result = module._wire_get(URL, 2, 100)
    assert result.status == 302 and connection.request.call_count == 1
    constructor.assert_called_once_with("www.ikea.com", timeout=2)
    args, kwargs = connection.request.call_args
    assert args == ("GET", "/de/de/p/synthetic-chair-12345678/")
    assert set(kwargs["headers"]) == {"Accept", "Accept-Encoding", "User-Agent"}
    connection.close.assert_called_once()


def test_wire_transport_detects_truncated_content_length(monkeypatch: pytest.MonkeyPatch) -> None:
    reply = Mock(status=200, length=5)
    reply.getheader.return_value = None
    reply.read.return_value = b""
    connection = Mock()
    connection.getresponse.return_value = reply
    monkeypatch.setattr(module.http.client, "HTTPSConnection", Mock(return_value=connection))
    result = module._wire_get(URL, 2, 100)
    assert result.error == "INCOMPLETE_BODY" and not result.complete


@pytest.mark.parametrize("status", [403, 429])
def test_wire_access_denial_does_not_wait_for_challenge_body(
    monkeypatch: pytest.MonkeyPatch, status: int
) -> None:
    reply = Mock(status=status)
    reply.getheader.side_effect = lambda key: "60" if key == "retry-after" else None
    connection = Mock()
    connection.getresponse.return_value = reply
    monkeypatch.setattr(module.http.client, "HTTPSConnection", Mock(return_value=connection))
    result = module._wire_get(URL, 2, 100)
    assert result.status == status and result.headers["retry-after"] == "60"
    assert not result.complete and result.error == "ACCESS_RESPONSE_BODY_NOT_READ"
    reply.read.assert_not_called()


def test_wire_body_read_is_bounded(monkeypatch: pytest.MonkeyPatch) -> None:
    reply = Mock(status=200)
    reply.getheader.return_value = None
    reply.read.return_value = b"x" * 11
    connection = Mock()
    connection.getresponse.return_value = reply
    monkeypatch.setattr(module.http.client, "HTTPSConnection", Mock(return_value=connection))
    result = module._wire_get(URL, 2, 10)
    assert result.body == b"x" * 10 and result.error == "BODY_TOO_LARGE"
    reply.read.assert_called_once_with(11)


def test_oversized_input_refused_before_output(setup: tuple[Path, Path, CatalogueProduct]) -> None:
    source, output, product = setup
    source.write_bytes(b" " * 8_000_001)
    with pytest.raises(ValueError, match="INPUT_TOO_LARGE"):
        acquire([source], [product.id], output)
    assert not output.exists()


def test_pipe_input_never_blocks(setup: tuple[Path, Path, CatalogueProduct]) -> None:
    source, output, product = setup
    pipe = source.parent / "pipe"
    os.mkfifo(pipe)
    with pytest.raises(ValueError, match="REGULAR_FILE"):
        acquire([pipe], [product.id], output)
    assert not output.exists()


def test_multiple_inputs_keep_individual_exact_bytes(
    setup: tuple[Path, Path, CatalogueProduct],
) -> None:
    source, output, product = setup
    extra = source.parent / "extra.json"
    data = product.model_dump(mode="json")
    data.update(id="unselected", variant_id="87654321", product_url=URL2)
    extra.write_text(json.dumps(data, indent=7) + "\n")
    report = acquire(
        [source, extra], [product.id], output, transport=lambda *args: response(), now=lambda: NOW
    )
    assert report["selected_product_ids"] == [product.id]
    assert (output / "inputs/001.json").read_bytes() == extra.read_bytes()


def test_duplicate_input_variant_rejected(setup: tuple[Path, Path, CatalogueProduct]) -> None:
    source, output, product = setup
    second = source.parent / "same-variant.json"
    data = product.model_dump(mode="json")
    data.update(id="different_id", variant_id="123.456.78")
    second.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="DUPLICATE_INPUT_PRODUCT"):
        acquire([source, second], [product.id], output)
    assert not output.exists()


def test_code_change_during_run_invalidates_reviewability(
    setup: tuple[Path, Path, CatalogueProduct], monkeypatch: pytest.MonkeyPatch
) -> None:
    counter = iter([{"module": "old"}, {"module": "new"}])
    monkeypatch.setattr(module, "_code_hashes", lambda: next(counter))
    report, _ = run(setup, [response()])
    assert report["counts"]["needs_review"] == 1
    assert report["code_changed_during_run"] and not report["reviewable"]


@pytest.mark.parametrize(
    "setting",
    [
        {"min_interval_seconds": 0},
        {"max_products": 21},
        {"max_requests": 41},
        {"max_body_bytes": 10_000_001},
        {"max_total_body_bytes": 100_000_001},
        {"request_timeout_seconds": 31},
        {"batch_timeout_seconds": 601},
        {"max_redirects": 3},
    ],
)
def test_resource_ceilings_cannot_be_disabled(setting: dict[str, int]) -> None:
    with pytest.raises(ValueError):
        AcquisitionLimits(**setting)
