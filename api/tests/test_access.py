"""Shared classroom password: synthetic settings only, no real password or network."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr, ValidationError

from roomcraft_api import access, main
from roomcraft_api.access import COOKIE_NAME, issue_token, token_is_valid
from roomcraft_api.config import Settings, get_settings
from roomcraft_api.main import app

PASSWORD = "synthetic-classroom-pass"


def _client(settings: Settings) -> Iterator[TestClient]:
    app.dependency_overrides[get_settings] = lambda: settings
    try:
        # Secure cookies are only sent over https, as in the deployment.
        with TestClient(app, base_url="https://testserver") as http:
            yield http
    finally:
        app.dependency_overrides.clear()


@pytest.fixture
def protected(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    monkeypatch.setattr(access, "FAILED_ATTEMPT_DELAY_S", 0)
    yield from _client(Settings(_env_file=None, app_access_password=SecretStr(PASSWORD)))


@pytest.fixture
def open_app() -> Iterator[TestClient]:
    yield from _client(Settings(_env_file=None))


def test_without_a_password_the_app_stays_open(open_app: TestClient) -> None:
    assert open_app.get("/api/access").json() == {"required": False, "granted": True}
    # Reaches the route itself (which refuses for its own reasons), not the access check.
    assert open_app.post("/api/plans", json={}).status_code != 401


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("get", "/api/catalogue"),
        ("post", "/api/catalogue/recommendations"),
        ("post", "/api/plans"),
        ("post", "/api/plans/check"),
        ("get", "/api/catalogue/"),
        ("get", "/api/unknown"),
    ],
)
def test_every_api_route_needs_the_password(protected: TestClient, method: str, path: str) -> None:
    response = getattr(protected, method)(path)
    assert response.status_code == 401
    assert "password" in response.json()["detail"]


def _no_database() -> None:
    raise OSError("no database in unit tests")


def test_health_and_status_stay_open(
    protected: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Fail the pool immediately instead of waiting out the 5 s connection timeout.
    monkeypatch.setattr(main, "get_pool", _no_database)
    assert protected.get("/api/health").status_code == 200
    assert protected.get("/api/access").json() == {"required": True, "granted": False}


def test_wrong_password_is_refused_without_a_cookie(protected: TestClient) -> None:
    response = protected.post("/api/access", json={"password": "not-the-password"})
    assert response.status_code == 401
    assert COOKIE_NAME not in response.cookies
    assert protected.post("/api/plans", json={}).status_code == 401


def test_correct_password_grants_a_scoped_http_only_cookie(protected: TestClient) -> None:
    response = protected.post("/api/access", json={"password": PASSWORD})
    assert response.json() == {"required": True, "granted": True}
    header = response.headers["set-cookie"].lower()
    for attribute in ("httponly", "secure", "samesite=strict", "path=/api"):
        assert attribute in header
    assert PASSWORD not in header
    assert protected.get("/api/access").json()["granted"] is True
    # Past the access check: the route itself now answers.
    assert protected.post("/api/plans", json={}).status_code != 401
    protected.delete("/api/access")
    assert protected.post("/api/plans", json={}).status_code == 401


def test_forged_and_stale_tokens_are_refused(protected: TestClient) -> None:
    secret = SecretStr(PASSWORD)
    for token in (
        "garbage",
        "123.abc",
        issue_token(SecretStr("another-password"), now=1e9, hours=12),
        issue_token(secret, now=0, hours=12),
    ):
        headers = {"cookie": f"{COOKIE_NAME}={token}"}
        assert protected.post("/api/plans", json={}, headers=headers).status_code == 401


def test_token_lifetime_is_bounded() -> None:
    secret = SecretStr(PASSWORD)
    token = issue_token(secret, now=1000, hours=12)
    assert token_is_valid(secret, token, now=1001, hours=12)
    assert not token_is_valid(secret, token, now=1000 + 12 * 3600, hours=12)
    # A token that claims a longer life than this server issues is refused.
    assert not token_is_valid(secret, issue_token(secret, now=1000, hours=48), now=1001, hours=12)
    assert not token_is_valid(SecretStr("changed-password"), token, now=1001, hours=12)


def test_password_settings_are_validated() -> None:
    assert Settings(_env_file=None, app_access_password="  ").app_access_password is None
    with pytest.raises(ValidationError, match="8 to 200"):
        Settings(_env_file=None, app_access_password="short")
