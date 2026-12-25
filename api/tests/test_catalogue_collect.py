"""Operator capture identity, replay and source-denial behaviour without network calls."""

import json
from datetime import UTC, datetime, timedelta
from io import BytesIO
from pathlib import Path

import pytest
from pydantic import ValidationError

import roomcraft_api.catalogue_collect as collect
from roomcraft_api.catalogue_acquire import FetchResponse
from roomcraft_schema import CatalogueFile

URL = "https://www.ikea.com/de/de/p/table-white-12345678/"


@pytest.mark.parametrize(
    "url",
    [
        "https://www.ikea.com/de/de/assembly_instructions/shelf-white__AA-1234567-1-2.pdf",
        "https://www.ikea.com/de/de/manuals/vittsjoe-table__AA-2431352-2-2.pdf",
        "https://cdn3.jysk.com/ttr/ai/7315254.pdf",
    ],
)
def test_exact_public_manual_paths_are_supported(url: str) -> None:
    collect._source_url(url)


@pytest.mark.parametrize(
    "url",
    [
        "https://www.ikea.com/de/de/assembly_instructions/unknown.pdf",
        "https://cdn3.jysk.com/ttr/ai/7315254.pdf?other=1",
        "https://cdn3.jysk.com/ttr/ai/../../private.pdf",
        "https://cdn3.jysk.com/private/7315254.pdf",
        "https://example.test/ttr/ai/7315254.pdf",
    ],
)
def test_manual_capture_rejects_other_paths_and_hosts(url: str) -> None:
    with pytest.raises(ValueError, match="unsupported"):
        collect._source_url(url)


def item() -> dict:
    return {"retailer": "ikea_de", "variant": "12345678", "category": "side_table", "url": URL}


@pytest.mark.parametrize("change", ["id", "country", "host", "combination"])
def test_manifest_rejects_wrong_source_identity(change: str) -> None:
    value = item()
    if change == "id":
        value["variant"] = "87654321"
    elif change == "country":
        value["url"] = URL.replace("/de/de/", "/gb/en/")
    elif change == "host":
        value["url"] = URL.replace("www.ikea.com", "example.test")
    else:
        value["item_type"] = "SPR"
    with pytest.raises(ValidationError):
        collect.SourceItem.model_validate(value)


def test_batch_rejects_duplicate_articles() -> None:
    with pytest.raises(ValidationError):
        collect.CollectionBatch.model_validate({"items": [item(), item()]})


def test_renewal_retains_reviewed_axes_and_clears_approval(catalogue: CatalogueFile) -> None:
    original = catalogue.products[0]
    collected = original.model_copy(deep=True)
    collected.title = "English display text"
    collected.dimensions.width, collected.dimensions.depth = (
        collected.dimensions.depth,
        collected.dimensions.width,
    )
    result = collect.renew_collected_product(original, collected)
    assert result.title == collected.title and result.approval is None
    assert result.dimensions == original.dimensions
    assert result.clearance == original.clearance and result.installation == original.installation
    assert original.approval is not None


def test_changed_dimensions_cannot_be_renewed(catalogue: CatalogueFile) -> None:
    original = catalogue.products[0]
    collected = original.model_copy(deep=True)
    collected.dimensions.height.value = "200"
    with pytest.raises(ValueError, match="full source review"):
        collect.renew_collected_product(original, collected)


def test_renewal_cannot_transfer_another_article(catalogue: CatalogueFile) -> None:
    original = catalogue.products[0]
    collected = original.model_copy(update={"variant_id": "different"})
    with pytest.raises(ValueError, match="different"):
        collect.renew_collected_product(original, collected)


def test_english_redirect_keeps_market_and_article() -> None:
    english = URL.replace("/de/de/", "/de/en/")
    assert collect._same_article(english, english.replace("table-white", "different-slug"))
    assert not collect._same_article(english, english.replace("12345678", "87654321"))
    assert not collect._same_article(english, english.replace("/de/en/", "/gb/en/"))
    assert not collect._same_article(english, english + "?variant=other")


def test_capture_reuses_exact_bytes_without_request(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = []

    def fetch(url: str, client: str | None, timeout: float) -> FetchResponse:
        calls.append(url)
        return FetchResponse(200, {"final-url": url, "content-type": "text/html"}, b"source")

    monkeypatch.setattr(collect, "_fetch_response", fetch)
    collector = collect.SourceCollector(tmp_path)
    body, receipt = collector.capture("000-product", URL)
    assert body == b"source" and receipt["complete"]
    assert collector.capture("000-product", URL) == (body, receipt)
    assert calls == [URL]
    (tmp_path / "000-product.body").write_bytes(b"changed source")
    with pytest.raises(ValueError, match="changed"):
        collector.capture("000-product", URL)
    assert calls == [URL]


def test_denial_preserves_retry_after_and_stops(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        collect,
        "_fetch_response",
        lambda *args: FetchResponse(
            429,
            {"retry-after": "3600"},
            b"",
            False,
        ),
    )
    with pytest.raises(collect.SourceAccessStopped):
        collect.SourceCollector(tmp_path).capture("000-product", URL)
    receipt = json.loads((tmp_path / "000-product.json").read_text())
    assert receipt["status"] == 429 and receipt["retry_after"] == "3600"
    assert not (tmp_path / "000-product.body").exists()


def test_incomplete_success_cannot_supply_facts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        collect,
        "_fetch_response",
        lambda *args: FetchResponse(
            200,
            {},
            b"partial",
            False,
            "BODY_TOO_LARGE",
        ),
    )
    with pytest.raises(ValueError, match="failed"):
        collect.SourceCollector(tmp_path).capture("000-product", URL)
    assert not (tmp_path / "000-product.body").exists()
    with pytest.raises(ValueError, match="saved capture failed"):
        collect.SourceCollector(tmp_path).capture("000-product", URL)


@pytest.mark.parametrize(
    ("url", "size", "complete"),
    [
        (URL, 15, False),
        ("https://cdn3.jysk.com/ttr/ai/7315254.pdf", 15, True),
        ("https://cdn3.jysk.com/ttr/ai/7315254.pdf", 21, False),
    ],
)
def test_only_exact_manual_downloads_use_the_larger_bounded_limit(
    url: str, size: int, complete: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Small boundaries exercise the real streaming read, including the extra byte
    # needed to detect truncation. The advertised MIME cannot enlarge an HTML cap.
    class Response(BytesIO):
        status = 200
        headers = {"Content-Type": "application/pdf"}

    response = Response(b"x" * size)
    response.url = url

    class Opener:
        def open(self, request: object, timeout: float) -> Response:
            return response

    monkeypatch.setattr(collect, "MAX_BYTES", 10)
    monkeypatch.setattr(collect, "MAX_MANUAL_BYTES", 20)
    monkeypatch.setattr(collect.urllib.request, "build_opener", lambda *args: Opener())
    result = collect._wire_response(url, None, 1)
    assert result.complete is complete
    assert result.error == (None if complete else "BODY_TOO_LARGE")
    assert len(result.body) == min(size, 20 if url.endswith(".pdf") else 10)


def test_stock_client_identifier_is_not_recorded(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(collect, "_fetch_response", lambda *args: FetchResponse(200, {}, b"{}"))
    url = "https://api.salesitem.ingka.com/availabilities/ru/de?itemNos=12345678&zip=80331"
    collect.SourceCollector(tmp_path, stock_client_id="synthetic-client").capture(
        "000-stock", url, stock=True
    )
    assert "synthetic-client" not in (tmp_path / "000-stock.json").read_text()


def test_expired_batch_starts_no_request(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def forbidden(*args: object) -> FetchResponse:
        raise AssertionError("expired batch must not start a request")

    monkeypatch.setattr(collect, "_fetch_response", forbidden)
    collector = collect.SourceCollector(tmp_path)
    collector.deadline = 0
    with pytest.raises(collect.SourceAccessStopped):
        collector.capture("000-product", URL)


def test_small_provider_clock_lead_preserves_timestamp_and_finishes_after_it(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    stamp = datetime.now(UTC) + timedelta(milliseconds=30)
    data = json.dumps({"timestamp": stamp.isoformat()}).encode()
    monkeypatch.setattr(collect, "_fetch_response", lambda *args: FetchResponse(200, {}, data))
    url = "https://api.salesitem.ingka.com/availabilities/ru/de?itemNos=12345678&zip=80331"
    body, receipt = collect.SourceCollector(tmp_path, stock_client_id="synthetic-client").capture(
        "000-stock",
        url,
        stock=True,
    )
    assert body == data
    assert datetime.fromisoformat(receipt["observed_at"]) >= stamp
    assert datetime.fromisoformat(receipt["received_at"]) <= datetime.fromisoformat(
        receipt["observed_at"]
    )
