from fastapi.testclient import TestClient

from roomcraft_api.main import app


def test_health_responds_without_database() -> None:
    response = TestClient(app).get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
