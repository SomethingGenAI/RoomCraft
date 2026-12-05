"""The existing intake endpoint reads configured source categories before model calls."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from test_intake import FakeLLM, extraction, post

from roomcraft_api.config import Settings, get_settings
from roomcraft_api.llm import get_llm
from roomcraft_api.main import app
from roomcraft_schema import CatalogueFile


def client(path: Path, llm: FakeLLM) -> TestClient:
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None, catalogue_path=path)
    app.dependency_overrides[get_llm] = lambda: llm
    return TestClient(app)


def test_endpoint_uses_actual_configured_categories(
    tmp_path: Path, catalogue: CatalogueFile
) -> None:
    path = tmp_path / "catalogue.json"
    path.write_text(catalogue.model_dump_json())  # synthetic storage-only source catalogue
    llm = FakeLLM(extraction(must_haves=["desk"]))
    try:
        with client(path, llm) as api:
            response = post(api, must_have=["desk"])
        assert response.status_code == 200
        assert response.json()["catalogue"]["categories"] == []
        assert response.json()["catalogue"]["unsupported_categories"] == ["desk"]
        assert len(llm.prompts) == 1
    finally:
        app.dependency_overrides.clear()


@pytest.mark.parametrize("invalid_json", [False, True])
def test_unavailable_catalogue_blocks_before_model(tmp_path: Path, invalid_json: bool) -> None:
    path = tmp_path / "missing.json"
    if invalid_json:
        path.write_text("{}")
    llm = FakeLLM(extraction())
    try:
        with client(path, llm) as api:
            response = post(api)
        assert response.status_code == 503
        assert response.json()["detail"] == "The catalogue is unavailable. Try again later."
        assert llm.prompts == []
    finally:
        app.dependency_overrides.clear()
