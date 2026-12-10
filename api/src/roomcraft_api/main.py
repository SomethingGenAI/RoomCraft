import logging
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from .access import install_access_middleware
from .access import router as access_router
from .catalogue_routes import router as catalogue_router
from .config import get_settings
from .db import close_pool, get_pool
from .intake.routes import router as intake_router
from .planning_routes import close_plan_client
from .planning_routes import router as planning_router
from .request_log import REQUEST_ID_HEADER, RequestIdFilter, request_scope

# Uvicorn configures its own loggers. Keep request timing/cost/rejection metadata
# visible under the documented default command as well as operator log configs.
api_logger = logging.getLogger("roomcraft_api")
api_logger.setLevel(logging.INFO)
if not api_logger.hasHandlers():
    handler = logging.StreamHandler()
    # request= groups one request's agent, tool, phase and LLM lines (ROO-146).
    handler.addFilter(RequestIdFilter())
    handler.setFormatter(
        logging.Formatter("%(levelname)s %(name)s request=%(request_id)s %(message)s")
    )
    api_logger.addHandler(handler)


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    try:
        yield
    finally:
        try:
            close_plan_client(application)
        finally:
            close_pool()


app = FastAPI(title="RoomCraft API", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=get_settings().cors_origins, allow_methods=["*"])
install_access_middleware(app)


@app.middleware("http")
async def tag_request(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """One random ID per request for its log lines; returned so a failure can be looked up.

    Added after the access check, so it runs first and refused requests get an ID too.
    """
    with request_scope() as request_id:
        response = await call_next(request)
    response.headers[REQUEST_ID_HEADER] = request_id
    return response


# Every route lives under /api: Vercel forwards /api/* to this service, and the Vite dev proxy
# keeps the prefix too, so paths are identical locally and in the deployment.
router = APIRouter(prefix="/api")


@router.get("/health")
def health() -> dict[str, str]:
    """Liveness plus a database round trip; 'error' instead of raising so the UI can show it."""
    try:
        with get_pool().connection(timeout=5) as conn:
            conn.execute("SELECT 1")
        db = "ok"
    except Exception:
        db = "error"
    return {"status": "ok", "database": db}


router.include_router(access_router)
router.include_router(intake_router)
router.include_router(planning_router)
router.include_router(catalogue_router)
app.include_router(router)
