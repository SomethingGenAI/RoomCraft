"""Request IDs and timings for agent logs (ROO-146): what the agent did, where it was slow.

Every ``roomcraft_api`` log record carries ``request_id``, so one request's lines can be found
together even when requests interleave. The ID is random and is returned to the caller in
``X-Request-ID``. Log codes, counts and durations only: never user text, model text, retailer
text or exception messages, which can contain any of them.
"""

from __future__ import annotations

import logging
import time
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar

REQUEST_ID_HEADER = "X-Request-ID"
_request_id: ContextVar[str] = ContextVar("roomcraft_request_id", default="-")


def new_request_id() -> str:
    return uuid.uuid4().hex[:12]


def current_request_id() -> str:
    return _request_id.get()


@contextmanager
def request_scope(request_id: str | None = None) -> Iterator[str]:
    """Tag log records in this context with one request ID."""
    token = _request_id.set(request_id or new_request_id())
    try:
        yield _request_id.get()
    finally:
        _request_id.reset(token)


class RequestIdFilter(logging.Filter):
    """Adds ``request_id`` to each record, so a formatter may use ``%(request_id)s``."""

    def filter(self, record: logging.LogRecord) -> bool:
        if not hasattr(record, "request_id"):
            record.request_id = _request_id.get()
        return True


@contextmanager
def log_phase(logger: logging.Logger, phase: str, **fields: object) -> Iterator[None]:
    """Log one ``planning_phase`` line with its duration, also when the phase raises.

    ``fields`` must be codes or counts, never free text.
    """
    extra = "".join(f" {key}={value}" for key, value in fields.items())
    started = time.monotonic()
    try:
        yield
    except BaseException as exc:
        logger.info(
            "planning_phase phase=%s%s outcome=error error_type=%s duration_ms=%d",
            phase,
            extra,
            type(exc).__name__,
            (time.monotonic() - started) * 1000,
        )
        raise
    logger.info(
        "planning_phase phase=%s%s outcome=ok duration_ms=%d",
        phase,
        extra,
        (time.monotonic() - started) * 1000,
    )
