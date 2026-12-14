"""Shared-password access for the classroom deployment.

Vercel's own password protection needs a paid plan, so the API enforces one shared
password itself. This keeps strangers from using the app (and its paid model calls) and
is the precondition for the classroom photo display. It is not per-user authentication:
everyone with the password shares the same access, and no personal data is stored.
"""

import hashlib
import hmac
import time
from collections.abc import Awaitable, Callable
from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, SecretStr

from .config import Settings, get_settings

COOKIE_NAME = "roomcraft_access"
# Health stays open for uptime checks; /api/access is the login itself.
OPEN_PATHS = frozenset({"/api/health", "/api/access"})
# A failed attempt waits this long, which slows guessing without a shared store.
FAILED_ATTEMPT_DELAY_S = 0.5

router = APIRouter(prefix="/access", tags=["access"])


class AccessStatus(BaseModel):
    required: bool
    granted: bool


class AccessRequest(BaseModel):
    password: str = Field(min_length=1, max_length=200)


def _signature(password: SecretStr, expires: int) -> str:
    """HMAC keyed by the password: changing the password ends every session."""
    key = password.get_secret_value().encode()
    return hmac.new(key, f"roomcraft-access:{expires}".encode(), hashlib.sha256).hexdigest()


def issue_token(password: SecretStr, *, now: float, hours: int) -> str:
    expires = int(now) + hours * 3600
    return f"{expires}.{_signature(password, expires)}"


def token_is_valid(password: SecretStr, token: str | None, *, now: float, hours: int) -> bool:
    if not token or token.count(".") != 1:
        return False
    expires_text, signature = token.split(".")
    if not expires_text.isdigit():
        return False
    expires = int(expires_text)
    # Reject expired tokens and tokens that claim a longer life than this server issues.
    if not now < expires <= now + hours * 3600:
        return False
    return hmac.compare_digest(signature, _signature(password, expires))


def _current_settings(app: FastAPI) -> Settings:
    """Honour dependency overrides so tests configure the middleware like the routes."""
    return app.dependency_overrides.get(get_settings, get_settings)()


def _granted(request: Request, settings: Settings) -> bool:
    if settings.app_access_password is None:
        return True
    return token_is_valid(
        settings.app_access_password,
        request.cookies.get(COOKIE_NAME),
        now=time.time(),
        hours=settings.app_access_session_hours,
    )


def install_access_middleware(app: FastAPI) -> None:
    @app.middleware("http")
    async def require_access(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        path = request.url.path.rstrip("/") or "/"
        if path.startswith("/api") and path not in OPEN_PATHS:
            if not _granted(request, _current_settings(app)):
                return JSONResponse(
                    {"detail": "Enter the classroom password to use RoomCraft."},
                    status_code=401,
                )
        return await call_next(request)


@router.get("", response_model=AccessStatus)
def access_status(
    request: Request, settings: Annotated[Settings, Depends(get_settings)]
) -> AccessStatus:
    return AccessStatus(
        required=settings.app_access_password is not None, granted=_granted(request, settings)
    )


@router.post("", response_model=AccessStatus)
def grant_access(
    body: AccessRequest,
    response: Response,
    settings: Annotated[Settings, Depends(get_settings)],
) -> AccessStatus:
    password = settings.app_access_password
    if password is None:
        return AccessStatus(required=False, granted=True)
    # Compare fixed-length digests so the comparison time does not depend on the length.
    supplied = hashlib.sha256(body.password.encode()).digest()
    expected = hashlib.sha256(password.get_secret_value().encode()).digest()
    if not hmac.compare_digest(supplied, expected):
        time.sleep(FAILED_ATTEMPT_DELAY_S)
        raise HTTPException(401, "That password is not correct.")
    hours = settings.app_access_session_hours
    response.set_cookie(
        COOKIE_NAME,
        issue_token(password, now=time.time(), hours=hours),
        max_age=hours * 3600,
        path="/api",
        httponly=True,
        # Browsers accept Secure cookies on http://localhost, so local dev keeps working.
        secure=True,
        samesite="strict",
    )
    return AccessStatus(required=True, granted=True)


@router.delete("", response_model=AccessStatus)
def revoke_access(
    response: Response, settings: Annotated[Settings, Depends(get_settings)]
) -> AccessStatus:
    response.delete_cookie(COOKIE_NAME, path="/api", secure=True, httponly=True, samesite="strict")
    required = settings.app_access_password is not None
    return AccessStatus(required=required, granted=not required)
