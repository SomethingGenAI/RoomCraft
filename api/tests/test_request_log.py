"""ROO-146: agent logs show what ran, how long it took and what failed, without user text."""

import logging
import re
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from test_catalogue_rag_flow import load_real_inputs
from test_orchestrator import LedgerModel, proposal
from test_planning_service import FakeProducer, request, run

from roomcraft_api import main
from roomcraft_api.agent_tools import ToolDispatcher, TurnState
from roomcraft_api.api_cost import PlanCostLedger
from roomcraft_api.request_log import (
    REQUEST_ID_HEADER,
    RequestIdFilter,
    current_request_id,
    log_phase,
    request_scope,
)

logger = logging.getLogger("roomcraft_api.test_request_log")


def messages(caplog: pytest.LogCaptureFixture) -> list[str]:
    return [r.getMessage() for r in caplog.records if r.name.startswith("roomcraft_api")]


def test_request_scope_tags_records_and_restores_the_previous_id() -> None:
    record = logging.LogRecord("roomcraft_api", logging.INFO, __file__, 1, "x", None, None)
    with request_scope("abc123"):
        assert current_request_id() == "abc123"
        RequestIdFilter().filter(record)
    assert record.request_id == "abc123"  # type: ignore[attr-defined]
    assert current_request_id() == "-"


def test_a_phase_logs_its_duration_and_the_error_type_only(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO)
    with log_phase(logger, "solve_and_recover", revision_round=1):
        pass
    with pytest.raises(ValueError), log_phase(logger, "release_check"):
        raise ValueError("user wrote: my secret address")
    ok, failed = messages(caplog)
    assert re.fullmatch(
        r"planning_phase phase=solve_and_recover revision_round=1 outcome=ok duration_ms=\d+", ok
    )
    assert re.fullmatch(
        r"planning_phase phase=release_check outcome=error error_type=ValueError "
        r"duration_ms=\d+",
        failed,
    )


def test_tool_calls_log_outcome_codes_but_never_arguments(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO)

    def broken_search(query: object) -> list[object]:
        raise RuntimeError("backend echoed: SECRET-STYLE")

    dispatcher = ToolDispatcher(TurnState(), search=broken_search)
    dispatcher.dispatch("search_catalog", {"category": "desk", "style": "SECRET-STYLE"})
    dispatcher.dispatch("delete_everything", {"note": "SECRET-ARG"})
    search, unknown = [m for m in messages(caplog) if m.startswith("agent_tool")]
    assert re.fullmatch(
        r"agent_tool tool=search_catalog status=unavailable reason=catalogue_unavailable "
        r"results=- duration_ms=\d+",
        search,
    )
    assert unknown.startswith("agent_tool tool=unknown status=rejected reason=tool_not_authorized")
    assert "SECRET" not in caplog.text


def test_a_planning_request_logs_each_phase_round_and_tool_without_user_text(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO)
    data, products = request()
    _, _, _, queries, _ = load_real_inputs()
    model = LedgerModel(proposal(products), refuse_after=99)
    result = run(data, model, FakeProducer(queries), PlanCostLedger(Decimal("1")))
    assert result.outcome.status == "verified"  # type: ignore[attr-defined]
    logged = messages(caplog)
    phases = [re.search(r"phase=(\w+)", m)[1] for m in logged if m.startswith("planning_phase")]  # type: ignore[index]
    assert phases == [
        "validate_catalogue",
        "style_embedding",
        "agent_round",
        "solve_and_recover",
        "release_check",
    ]
    assert all("outcome=ok" in m for m in logged if m.startswith("planning_phase"))
    tools = [m for m in logged if m.startswith("agent_tool")]
    assert any("tool=search_catalog status=ok" in m for m in tools)
    assert any("tool=propose_selection" in m for m in tools)
    assert re.search(r"agent_round .* duration_s=\d+\.\d\d llm_latency_s=", caplog.text)
    assert logged[-1].startswith("planning status=verified")
    assert data.user_wish not in caplog.text


def test_each_http_request_gets_an_id_in_its_logs_and_response(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: list[str] = []

    def no_database() -> object:
        # Runs in the endpoint's worker thread, like the planning code.
        seen.append(current_request_id())
        raise RuntimeError("no database in tests")

    monkeypatch.setattr(main, "get_pool", no_database)
    with TestClient(main.app) as client:
        first = client.get("/api/health")
        second = client.get("/api/health")
    ids = [first.headers[REQUEST_ID_HEADER], second.headers[REQUEST_ID_HEADER]]
    assert seen == ids and ids[0] != ids[1]
    assert all(re.fullmatch(r"[0-9a-f]{12}", request_id) for request_id in ids)
