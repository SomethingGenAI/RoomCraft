"""Validate the portable CLIP export with its real evaluation-only schema, offline."""

import json
from pathlib import Path

from evaluation.style_clip import ClipSpace, ClipVector, canonical_hash, load_spec
from roomcraft_schema.catalogue import CatalogueFile

ROOT = Path(__file__).resolve().parents[2] / "data" / "catalogue"


def test_portable_clip_vectors_bind_images_and_pinned_independent_model() -> None:
    export = json.loads((ROOT / "expanded-image-vectors-2026-11-30.json").read_text())
    catalogue = CatalogueFile.model_validate_json(
        (ROOT / "expanded-beta-catalogue.json").read_text()
    )
    spec = load_spec()
    space = ClipSpace.model_validate(export["clip_space"])
    assert space.repository == spec.repository
    assert space.revision == spec.revision
    assert space.bundle_hash == canonical_hash(spec.model_dump())
    records = {record["product_id"]: record for record in export["products"]}
    assert len(records) == len(export["products"]) == len(catalogue.products)
    assert set(records) == {product.id for product in catalogue.products}
    for product in catalogue.products:
        record = records[product.id]
        vector = ClipVector.model_validate(record["clip"])
        assert vector.space == space
        assert vector.kind == "image"
        assert vector.source_hash == record["image_sha256"] == product.image_sha256
