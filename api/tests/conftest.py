"""Shared, explicitly synthetic catalogue data for API library tests."""

import pytest
from catalogue_fixtures import make_catalogue

from roomcraft_schema.catalogue import CatalogueFile


@pytest.fixture
def catalogue() -> CatalogueFile:
    return make_catalogue()
