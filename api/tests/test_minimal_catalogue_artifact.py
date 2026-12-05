"""Keep the committed dated catalogue compatible without refreshing retailer facts."""

from datetime import UTC, datetime
from pathlib import Path

from roomcraft_api.catalogue import validate_catalogue
from roomcraft_api.catalogue_store import read_catalogue_file

CATALOGUE = Path(__file__).resolve().parents[2] / "data/catalogue/minimal-beta-catalogue.json"
REVIEW_PERIOD = datetime(2026, 11, 29, 16, tzinfo=UTC)


def test_committed_minimal_catalogue_retains_three_complete_reviewed_selections() -> None:
    catalogue = read_catalogue_file(CATALOGUE)
    result = validate_catalogue(catalogue, postal_code="80331", as_of=REVIEW_PERIOD)
    assert {item.product_id for item in result.assessments if item.eligible} == {
        "ikea_90493955",
        "ikea_30576717",
        "ikea_40395245",
    }
    assert all(item.eligible for item in result.assessments)
    assert sum(item.snapshot.price_cents for item in result.assessments) == 18499
    bed = next(item for item in result.assessments if item.product_id == "ikea_40395245")
    assert len(bed.snapshot.purchase_lines) == 3


def test_committed_minimal_catalogue_does_not_release_expired_or_other_postcode_data() -> None:
    catalogue = read_catalogue_file(CATALOGUE)
    expired = validate_catalogue(
        catalogue, postal_code="80331", as_of=datetime(2026, 12, 31, tzinfo=UTC)
    )
    wrong_place = validate_catalogue(catalogue, postal_code="99999", as_of=REVIEW_PERIOD)
    for result in (expired, wrong_place):
        assert not any(item.eligible for item in result.assessments)
        assert all(item.snapshot is None for item in result.assessments)
