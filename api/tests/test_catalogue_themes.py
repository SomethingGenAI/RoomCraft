"""Proposed-theme inventory is source-bound and never a style or fit guarantee."""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

import pytest
from pydantic import ValidationError

from roomcraft_api.catalogue import catalogue_snapshot_id, validate_catalogue
from roomcraft_api.catalogue_themes import check_theme_bindings, summarise_theme_coverage
from roomcraft_schema import CatalogueFile, CatalogueMedia, CatalogueThemeHints

DATA = Path(__file__).resolve().parents[2] / "data" / "catalogue"
AS_OF = datetime.fromisoformat("2026-11-30T18:44:53.926427+00:00")


def _load() -> tuple[CatalogueFile, CatalogueMedia, CatalogueThemeHints]:
    return (
        CatalogueFile.model_validate_json((DATA / "expanded-beta-catalogue.json").read_bytes()),
        CatalogueMedia.model_validate_json((DATA / "picks-media.json").read_bytes()),
        CatalogueThemeHints.model_validate_json((DATA / "picks-theme-hints.json").read_bytes()),
    )


def test_real_proposed_theme_coverage_uses_complete_prices_and_distinct_families() -> None:
    catalogue, media, hints = _load()
    checked = validate_catalogue(
        catalogue,
        postal_code="80331",
        as_of=AS_OF,
        fulfilment_mode="self_transport",
        pickup_store_id="ikea_de_066",
    )
    coverage = summarise_theme_coverage(catalogue, checked, media, hints)
    assert len(hints.products) == 80
    assert hints.review_status == "proposed_human_review_pending"
    for theme in ["scandinavian", "minimal"]:
        assert all(len(cell.family_ids) >= 2 for cell in coverage[theme].values())
    assert coverage["scandinavian"]["sleeping"].minimum_merchandise_cents == 13500
    assert len(coverage["cosy"]["working"].family_ids) == 1
    strict = summarise_theme_coverage(catalogue, checked, media, hints, core_only=True)
    assert not strict["industrial"]["sleeping"].product_ids
    assert "ikea_40177233" not in strict["industrial"]["storage"].product_ids


def test_expired_products_cannot_pad_theme_inventory() -> None:
    catalogue, media, hints = _load()
    checked = validate_catalogue(
        catalogue,
        postal_code="80331",
        as_of=AS_OF + timedelta(hours=721),
        fulfilment_mode="self_transport",
        pickup_store_id="ikea_de_066",
    )
    coverage = summarise_theme_coverage(catalogue, checked, media, hints)
    assert all(not cell.product_ids for cells in coverage.values() for cell in cells.values())


@pytest.mark.parametrize(
    "field,value",
    [
        ("product_id", "unknown"),
        ("image_hash", "sha256:" + "b" * 64),
    ],
)
def test_proposed_visual_labels_cannot_survive_changed_identity(field: str, value: str) -> None:
    catalogue, _, hints = _load()
    setattr(hints.products[0], field, value)
    with pytest.raises(ValueError, match="product image"):
        check_theme_bindings(catalogue, hints)


def test_catalogue_changes_require_a_new_bound_theme_review() -> None:
    catalogue, _, hints = _load()
    catalogue.products[0].title = "Changed source"
    assert catalogue_snapshot_id(catalogue) != hints.catalogue_snapshot
    with pytest.raises(ValueError, match="snapshot"):
        check_theme_bindings(catalogue, hints)


def test_proposed_hints_cannot_claim_human_review_or_unknown_theme() -> None:
    _, _, hints = _load()
    data = hints.model_dump()
    data["review_status"] = "human_approved"
    with pytest.raises(ValidationError):
        CatalogueThemeHints.model_validate(data)
    data = hints.model_dump()
    data["products"][0]["assignments"][0]["theme"] = "unknown"
    with pytest.raises(ValidationError):
        CatalogueThemeHints.model_validate(data)
