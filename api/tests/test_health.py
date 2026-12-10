import pytest
from fastapi.testclient import TestClient

from roomcraft_api import main
from roomcraft_api.main import app


def _no_database() -> None:
    raise OSError("no database in unit tests")


def test_health_responds_without_database(monkeypatch: pytest.MonkeyPatch) -> None:
    # Fail the pool immediately instead of waiting out the 5 s connection timeout.
    monkeypatch.setattr(main, "get_pool", _no_database)
    response = TestClient(app).get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "error"}
