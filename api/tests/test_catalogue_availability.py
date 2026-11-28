"""Authored public-response fixtures; no live stock or reviewer assertions."""

import copy
import json
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from catalogue_fixtures import NOW, approve_record

from roomcraft_api.catalogue import review_hash, validate_catalogue
from roomcraft_api.catalogue_availability import enrich_ikea_availability, main
from roomcraft_schema.catalogue import CatalogueFile, CatalogueProduct

STAMP = NOW + timedelta(minutes=1)
ACQUIRED = STAMP + timedelta(seconds=1)
URL = "https://api.salesitem.ingka.com/availabilities/ru/de?itemNos=12345678&zip=80331"


@pytest.fixture
def product(catalogue: CatalogueFile) -> CatalogueProduct:
    item = catalogue.products[0]
    item.retailer_id = "ikea_de"
    item.variant_id = "12345678"
    approve_record(item)
    return item


@pytest.fixture
def response() -> dict:
    return {
        "timestamp": STAMP.isoformat(),
        "traceId": "ignored-untrusted-value",
        "availabilities": [
            {
                "itemKey": {"itemNo": "12345678", "itemType": "ART"},
                "classUnitKey": {"classUnitType": "STO", "classUnitCode": "343"},
                "availableForCashCarry": True,
            },
            {
                "itemKey": {"itemNo": "12345678", "itemType": "ART"},
                "classUnitKey": {"classUnitType": "RU", "classUnitCode": "DE"},
                "zipCode": "80331",
                "availableForHomeDelivery": True,
                "buyingOption": {
                    "homeDelivery": {
                        "range": {"inRange": True},
                        "availability": {
                            "parcel": True,
                            "limitedDeliveryMethods": False,
                            "updateDateTime": (STAMP - timedelta(days=1)).isoformat(),
                        },
                    }
                },
            },
        ],
    }


def _enrich(product: CatalogueProduct, response: dict, **kwargs: object) -> CatalogueProduct:
    arguments = {"source_url": URL, "postal_code": "80331", "observed_at": ACQUIRED}
    arguments.update(kwargs)
    return enrich_ikea_availability(product, json.dumps(response).encode(), **arguments)


def test_exact_home_observation_preserves_facts_and_invalidates_approval(
    product: CatalogueProduct, response: dict, catalogue: CatalogueFile
) -> None:
    original = product.model_dump()
    fresh = _enrich(product, response)
    assert product.model_dump() == original
    assert fresh.availability.state == "available"
    assert fresh.availability.postal_codes == ["80331"]
    assert fresh.availability.evidence.observed_at == STAMP
    assert fresh.approval is None and review_hash(fresh) != review_hash(product)
    for field in original.keys() - {"availability", "approval"}:
        assert getattr(fresh, field) == getattr(product, field)
    evidence = json.loads(fresh.availability.evidence.excerpt)
    assert evidence["record"]["buyingOption"]["homeDelivery"]["availability"]["parcel"]
    assert "traceId" not in evidence
    catalogue.products[0] = fresh
    assert (
        not validate_catalogue(catalogue, postal_code="80331", as_of=ACQUIRED)
        .assessments[0]
        .eligible
    )


@pytest.mark.parametrize(
    "state,expected", [(True, "available"), (False, "unavailable"), (None, "unknown")]
)
def test_unknown_and_unavailable_do_not_inherit_old_positive_stock(
    product: CatalogueProduct, response: dict, state: bool | None, expected: str
) -> None:
    row = response["availabilities"][1]
    row["availableForHomeDelivery"] = state
    fresh = _enrich(product, response)
    assert fresh.availability.state == expected
    assert fresh.approval is None


@pytest.mark.parametrize(
    "problem",
    [
        "store_only",
        "wrong_article",
        "combination",
        "wrong_postcode",
        "wrong_country",
        "duplicate",
        "range_false",
        "missing_range",
        "string_boolean",
        "integer_boolean",
        "future_stock",
    ],
)
def test_unrelated_or_ambiguous_records_cannot_create_stock(
    product: CatalogueProduct, response: dict, problem: str
) -> None:
    row = response["availabilities"][1]
    if problem == "store_only":
        response["availabilities"].pop()
    elif problem == "wrong_article":
        row["itemKey"]["itemNo"] = "12345679"
    elif problem == "combination":
        row["itemKey"]["itemType"] = "SPR"
    elif problem == "wrong_postcode":
        row["zipCode"] = "10115"
    elif problem == "wrong_country":
        row["classUnitKey"]["classUnitCode"] = "AT"
    elif problem == "duplicate":
        response["availabilities"].append(copy.deepcopy(row))
    elif problem == "range_false":
        row["buyingOption"]["homeDelivery"]["range"]["inRange"] = False
    elif problem == "missing_range":
        row.pop("buyingOption")
    elif problem == "string_boolean":
        row["availableForHomeDelivery"] = "true"
    elif problem == "integer_boolean":
        row["availableForHomeDelivery"] = 1
    else:
        row["buyingOption"]["homeDelivery"]["updateDateTime"] = ACQUIRED.isoformat()
    before = product.model_dump_json()
    with pytest.raises(ValueError):
        _enrich(product, response)
    assert product.model_dump_json() == before


@pytest.mark.parametrize(
    "url",
    [
        URL.replace("https:", "http:"),
        URL.replace("ingka.com", "example.test"),
        URL + "&zip=80331",
        URL.replace("80331", "10115"),
        URL.replace("12345678", "12345679"),
        URL + "#fragment",
        URL.replace("api.salesitem", "user@api.salesitem"),
    ],
)
def test_source_identity_must_match_before_any_enrichment(
    product: CatalogueProduct, response: dict, url: str
) -> None:
    with pytest.raises(ValueError):
        _enrich(product, response, source_url=url)


def test_replaying_older_body_cannot_advance_dates(
    product: CatalogueProduct, response: dict
) -> None:
    fresh = _enrich(product, response, observed_at=ACQUIRED + timedelta(hours=1))
    assert fresh.availability.evidence.observed_at == STAMP
    response["timestamp"] = (
        product.availability.evidence.observed_at - timedelta(seconds=1)
    ).isoformat()
    with pytest.raises(ValueError):
        _enrich(product, response)


@pytest.mark.parametrize(
    "problem", ["naive", "future_acquisition", "future_response", "naive_response"]
)
def test_invalid_times_cannot_refresh_stock(
    product: CatalogueProduct, response: dict, problem: str
) -> None:
    observed = ACQUIRED
    if problem == "naive":
        observed = observed.replace(tzinfo=None)
    elif problem == "future_acquisition":
        observed = datetime.now(UTC) + timedelta(days=1)
    elif problem == "future_response":
        response["timestamp"] = (ACQUIRED + timedelta(seconds=1)).isoformat()
    else:
        response["timestamp"] = STAMP.replace(tzinfo=None).isoformat()
    with pytest.raises(ValueError):
        _enrich(product, response, observed_at=observed)


@pytest.mark.parametrize(
    "content", [b"{" * 10, b"[]", b'{"timestamp":1,"timestamp":2}', b'{"x":NaN}', b" " * 2_000_001]
)
def test_malformed_duplicate_nonfinite_and_oversize_sources_fail(
    product: CatalogueProduct, content: bytes
) -> None:
    with pytest.raises(ValueError):
        enrich_ikea_availability(
            product, content, source_url=URL, postal_code="80331", observed_at=ACQUIRED
        )


def test_cli_writes_separate_review_candidate_and_sanitizes_errors(
    product: CatalogueProduct,
    response: dict,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    original = tmp_path / "original.json"
    source = tmp_path / "source.json"
    output = tmp_path / "new.json"
    before = product.model_dump_json()
    original.write_text(before)
    source.write_text(json.dumps(response))
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "availability",
            str(original),
            str(source),
            "--source-url",
            URL,
            "--postal-code",
            "80331",
            "--observed-at",
            ACQUIRED.isoformat(),
            "--output",
            str(output),
        ],
    )
    assert main() == 0
    assert original.read_text() == before
    assert CatalogueProduct.model_validate_json(output.read_text()).approval is None
    assert main() == 1  # Refuses overwrite, even of its own earlier output.
    source.write_text('{"private_marker": "not-a-stock-response"}')
    assert main() == 1
    assert "private_marker" not in capsys.readouterr().out
