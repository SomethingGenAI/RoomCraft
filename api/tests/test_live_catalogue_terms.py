"""The intake endpoint reads source categories from the database catalogue before model calls."""

from pathlib import Path

from fastapi import HTTPException
from fastapi.testclient import TestClient
from test_intake import FakeLLM, extraction, post

from roomcraft_api.catalogue_routes import get_current_catalogue
from roomcraft_api.config import Settings, get_settings
from roomcraft_api.llm import get_llm
from roomcraft_api.main import app
from roomcraft_schema import CatalogueFile


def client(llm: FakeLLM, current: object) -> TestClient:
    # A missing catalogue file, as on Vercel, where only api/ is deployed (ROO-133).
    settings = Settings(_env_file=None, catalogue_path=Path("/nonexistent/catalogue.json"))
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_llm] = lambda: llm
    app.dependency_overrides[get_current_catalogue] = current
    return TestClient(app)


def test_endpoint_uses_database_categories_without_catalogue_file(
    catalogue: CatalogueFile,
) -> None:
    llm = FakeLLM(extraction(must_haves=["desk"]))
    try:
        # Synthetic storage-only catalogue stands in for the database snapshot.
        with client(llm, lambda: (catalogue, None)) as api:
            response = post(api, must_have=["desk"])
        assert response.status_code == 200
        assert response.json()["catalogue"]["categories"] == []
        assert response.json()["catalogue"]["unsupported_categories"] == ["desk"]
        assert len(llm.prompts) == 1
    finally:
        app.dependency_overrides.clear()


def test_unavailable_catalogue_blocks_before_model() -> None:
    def unavailable() -> object:
        raise HTTPException(503, "The furniture catalogue is unavailable. Try again later.")

    llm = FakeLLM(extraction())
    try:
        with client(llm, unavailable) as api:
            response = post(api)
        assert response.status_code == 503
        assert llm.prompts == []
    finally:
        app.dependency_overrides.clear()
