"""Portable acceptance for the published coverage set; no retailer or provider calls."""

import json
from collections import Counter
from datetime import datetime
from pathlib import Path

from roomcraft_api.catalogue import validate_catalogue
from roomcraft_api.catalogue_bundle import read_bundle
from roomcraft_api.catalogue_store import read_catalogue_file

ROOT = Path(__file__).resolve().parents[2] / "data" / "catalogue"
NEW = ROOT / "student-room-2026-12-17"
OLD = ROOT / "student-room-2026-12-16"


def test_coverage_preserves_original_products_and_meets_each_target() -> None:
    catalogue = read_catalogue_file(NEW / "catalogue.json")
    previous = read_catalogue_file(OLD / "catalogue.json")
    products = {product.id: product for product in catalogue.products}
    assert len(products) == len(catalogue.products) == 390
    assert all(products[product.id] == product for product in previous.products)
    counts = Counter(product.category for product in catalogue.products)
    assert {
        key: counts[key] for key in ("wardrobe", "shelf", "chest_of_drawers", "floor_lamp")
    } == {
        "wardrobe": 20,
        "shelf": 32,
        "chest_of_drawers": 32,
        "floor_lamp": 20,
    }
    assert (
        sum(
            counts[key]
            for key in (
                "clothes_rail",
                "coat_rack",
                "shoe_rack",
                "shoe_storage_bench",
                "storage_trolley",
            )
        )
        == 31
    )
    assert not {"ikea_29654810", "ikea_09654788", "ikea_29654805"} & products.keys()


def test_dated_eligibility_and_complete_vidja_bulb_purchase() -> None:
    catalogue = read_catalogue_file(NEW / "catalogue.json")
    instant = datetime.fromisoformat(
        json.loads((NEW / "publication.json").read_text())["published_at"]
    )
    pickup = validate_catalogue(
        catalogue, postal_code="80331", as_of=instant, fulfilment_mode="self_transport"
    )
    delivery = validate_catalogue(
        catalogue, postal_code="80331", as_of=instant, fulfilment_mode="delivery"
    )
    assert sum(item.eligible for item in pickup.assessments) == 390
    assert sum(item.eligible for item in delivery.assessments) == 300
    vidja = next(product for product in catalogue.products if product.id == "ikea_00309198")
    assert vidja.assembly is not None and len(vidja.assembly.parts) == 1
    assert vidja.assembly.parts[0].variant_id == "70583966"
    assert vidja.assembly.parts[0].quantity == 3
    assert (
        next(
            item.snapshot.price_cents for item in pickup.assessments if item.product_id == vidja.id
        )
        == 3896
    )


def test_each_recipe_preserves_previous_vectors_and_matches_all_photos() -> None:
    catalogue = read_catalogue_file(NEW / "catalogue.json")
    previous = read_catalogue_file(OLD / "catalogue.json")
    publication = json.loads((NEW / "publication.json").read_text())
    for filename, kind in (("image-vectors.json", "image"), ("profile-vectors.json", "image_text")):
        bundle = read_bundle(catalogue, NEW / "media.json", NEW / filename)
        key = "active_bundle_id" if kind == "image" else "inactive_profile_bundle_id"
        assert bundle.id == publication[key]  # Optional media fields cannot change old identities.
        old = read_bundle(previous, OLD / "media.json", OLD / filename)
        assert len(bundle.vectors) == len(bundle.media.products) == 390
        assert bundle.space == old.space
        assert all(bundle.vectors[key] == vector for key, vector in old.vectors.items())
        assert {vector.input_kind for vector in bundle.vectors.values()} == {kind}
