"""Classroom photo switch: synthetic media only; no real photo, licence or network."""

from __future__ import annotations

import pytest
from catalogue_fixtures import NOW
from pydantic import SecretStr, ValidationError
from test_catalogue_bundle import bundle as bundle

from roomcraft_api.catalogue import validate_catalogue
from roomcraft_api.catalogue_bundle import RetrievalBundle
from roomcraft_api.catalogue_routes import product_views
from roomcraft_api.config import Settings
from roomcraft_schema import CatalogueFile
from roomcraft_schema.media import ImageRights


def _views(catalogue: CatalogueFile, bundle: RetrievalBundle, mode: str) -> list:
    validation = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    return product_views(catalogue, bundle, validation, as_of=NOW, photo_display=mode)


def test_default_withholds_unconfirmed_photos(
    catalogue: CatalogueFile, bundle: RetrievalBundle
) -> None:
    [view] = _views(catalogue, bundle, "licensed_only")
    assert view.photo_status == "rights_unconfirmed" and view.image_url is None


def test_classroom_demo_shows_unconfirmed_photo_without_claiming_a_licence(
    catalogue: CatalogueFile, bundle: RetrievalBundle
) -> None:
    [view] = _views(catalogue, bundle, "classroom_demo")
    assert str(view.image_url) == str(bundle.media.products[0].photo.original_url)
    # The status still tells the UI that no permission was established.
    assert view.photo_status == "rights_unconfirmed"


def test_classroom_demo_keeps_restricted_photos_hidden(
    catalogue: CatalogueFile, bundle: RetrievalBundle
) -> None:
    bundle.media.products[0].photo.rights = ImageRights(
        status="restricted", scope="Synthetic restriction for this test."
    )
    [view] = _views(catalogue, bundle, "classroom_demo")
    assert view.photo_status == "restricted" and view.image_url is None


def test_classroom_demo_requires_the_access_password() -> None:
    with pytest.raises(ValidationError, match="requires APP_ACCESS_PASSWORD"):
        Settings(_env_file=None, photo_display_mode="classroom_demo")
    settings = Settings(
        _env_file=None,
        photo_display_mode="classroom_demo",
        app_access_password=SecretStr("synthetic-classroom-pass"),
    )
    assert settings.photo_display_mode == "classroom_demo"
