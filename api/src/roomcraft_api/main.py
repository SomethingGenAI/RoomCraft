from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .db import close_pool, get_pool


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    yield
    close_pool()


app = FastAPI(title="RoomCraft API", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=get_settings().cors_origins, allow_methods=["*"])


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness plus a database round trip; 'error' instead of raising so the UI can show it."""
    try:
        with get_pool().connection(timeout=5) as conn:
            conn.execute("SELECT 1")
        db = "ok"
    except Exception:
        db = "error"
    return {"status": "ok", "database": db}
