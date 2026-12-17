"""The reviewed expansion joins real recorded data; it supplies no human/KPI evidence."""

import json
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from roomcraft_api.catalogue import review_hash, validate_catalogue
from roomcraft_api.catalogue_bundle import read_bundle
from roomcraft_api.catalogue_store import read_catalogue_file

DATA = Path(__file__).resolve().parents[2] / "data/catalogue/student-room-2026-12-16"


@pytest.mark.parametrize("kind", ["image", "profile"])
def test_expanded_bundle_has_every_source_product_and_exact_provenance(kind: str) -> None:
    catalogue = read_catalogue_file(DATA / "catalogue.json")
    bundle = read_bundle(catalogue, DATA / "media.json", DATA / f"{kind}-vectors.json")
    assert len(catalogue.products) == 300
    assert set(bundle.vectors) == {p.id for p in catalogue.products}
    assert len(bundle.media.products) == 300
    assert len(bundle.media.variant_groups) == 55
    assert all(p.approval and p.approval.content_hash == review_hash(p) for p in catalogue.products)
    assert bundle.space.model == "gemini-embedding-2" and bundle.space.dimensions == 768
    assert all(
        v.input_kind == ("image" if kind == "image" else "image_text")
        for v in bundle.vectors.values()
    )
    assert all(
        record.photo and record.photo.rights.status == "unconfirmed"
        for record in bundle.media.products
    )


@pytest.mark.parametrize("mode", ["delivery", "self_transport"])
def test_recorded_eligibility_and_expiry_match_the_review(mode: str) -> None:
    catalogue = read_catalogue_file(DATA / "catalogue.json")
    review = json.loads((DATA / "review.json").read_text())
    instant = datetime.fromisoformat(review["assessed_at"])
    actual = validate_catalogue(catalogue, postal_code="80331", as_of=instant, fulfilment_mode=mode)
    assert sum(p.eligible for p in actual.assessments) == review["validation"][mode]["eligible"]
    assert {p.product_id for p in actual.assessments if not p.eligible} == set(
        review["validation"][mode]["excluded"]
    )
    expired = validate_catalogue(
        catalogue, postal_code="80331", as_of=instant + timedelta(hours=721), fulfilment_mode=mode
    )
    assert all(not p.eligible and p.snapshot is None for p in expired.assessments)
