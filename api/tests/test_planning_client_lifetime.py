"""Planning client lifecycle with fake Gemini transport, clock and per-request ledgers."""

from __future__ import annotations

from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from decimal import Decimal
from threading import Barrier, Event

import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from test_catalogue_rag_flow import load_real_inputs
from test_llm_client import FALLBACK, PRIMARY, Clock, FakeModels, ok
from test_manual_planning import candidate
from test_planning_routes import SETTINGS, body
from test_planning_service import runtime

from roomcraft_api import planning_routes
from roomcraft_api.api_cost import PlanCostLedger
from roomcraft_api.config import Settings, get_settings
from roomcraft_api.llm_client import LLMUnavailableError, plan_cost_ledger
from roomcraft_api.llm_gemini import GeminiClient
from roomcraft_api.main import lifespan
from roomcraft_api.orchestrator import PlanningOutcome
from roomcraft_api.planning_routes import get_catalogue, get_clock, get_producer_factory
from roomcraft_api.planning_service import PlanningResult

# End-to-end planning flow (real catalogue + solver); deselect with -m 'not slow'.
pytestmark = pytest.mark.slow


class FakeTransport:
    def __init__(self, script: dict[str, list[object]]) -> None:
        self.models = FakeModels(script)
        self.closed = 0

    def close(self) -> None:
        self.closed += 1


@contextmanager
def planning_app(settings: Settings) -> Iterator[FastAPI]:
    application = FastAPI(lifespan=lifespan)
    application.include_router(planning_routes.router, prefix="/api")
    application.dependency_overrides[get_settings] = lambda: settings
    application.dependency_overrides[get_catalogue] = runtime
    _, _, _, _, as_of = load_real_inputs()
    application.dependency_overrides[get_clock] = lambda: lambda: as_of
    application.dependency_overrides[get_producer_factory] = lambda: no_producer
    try:
        yield application
    finally:
        application.dependency_overrides.clear()


def no_producer(*args: object, **kwargs: object) -> object:
    raise AssertionError("Preflight should not initialize a provider")


def configured_settings() -> Settings:
    return SETTINGS.model_copy(
        update={
            "gemini_api_key": Settings(_env_file=None, gemini_api_key="test-key").gemini_api_key,
            "llm_model": PRIMARY,
            "llm_fallback_model": FALLBACK,
            "llm_max_retries": 0,
            "llm_price_input_eur_per_mtok": 1.0,
            "llm_price_output_eur_per_mtok": 2.0,
        }
    )


def install_fake_generation(
    monkeypatch: pytest.MonkeyPatch,
    script: dict[str, list[object]],
) -> tuple[list[FakeTransport], list[GeminiClient], list[PlanCostLedger]]:
    clock = Clock()
    transports: list[FakeTransport] = []
    clients: list[GeminiClient] = []
    ledgers: list[PlanCostLedger] = []

    def sdk(**kwargs: object) -> FakeTransport:
        transport = FakeTransport(script)
        transports.append(transport)
        return transport

    def make_client(settings: Settings) -> GeminiClient:
        return GeminiClient(settings, clock=clock)

    def plan(
        data: object, client: GeminiClient, *, settings: Settings, **kwargs: object
    ) -> PlanningResult:
        clients.append(client)
        ledger = plan_cost_ledger(settings)
        ledgers.append(ledger)
        bound = client.with_ledger(ledger)
        try:
            bound.generate("test wish", purpose="agent", deadline=clock.now + 100)
            outcome = PlanningOutcome("agent_incomplete", "Scripted transport test")
        except LLMUnavailableError:
            outcome = PlanningOutcome("agent_unavailable", "Scripted outage")
        clock.now += 1
        return PlanningResult(outcome, None, ledger.accounted_eur, 0)

    monkeypatch.setattr("roomcraft_api.llm_gemini.genai.Client", sdk)
    monkeypatch.setattr(planning_routes, "make_llm_client", make_client)
    monkeypatch.setattr(planning_routes, "run_planning", plan)
    return transports, clients, ledgers


def test_cooldown_survives_http_requests_and_shutdown_closes_once(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    transports, clients, ledgers = install_fake_generation(
        monkeypatch,
        {
            PRIMARY: [TimeoutError(), ok("wrong fresh primary")],
            FALLBACK: [ok("first"), ok("second")],
        },
    )
    with planning_app(configured_settings()) as application, TestClient(application) as http:
        assert http.post("/api/plans", json=body()).status_code == 200
        assert http.post("/api/plans", json=body()).status_code == 200
        assert len(transports) == 1
        assert transports[0].models.calls == [PRIMARY, FALLBACK, FALLBACK]
        assert clients[0] is clients[1]
        assert ledgers[0] is not ledgers[1]
        assert ledgers[0].accounted_eur == ledgers[1].accounted_eur + Decimal("0.03")
        assert [len(ledger.entries) for ledger in ledgers] == [2, 1]
        assert transports[0].closed == 0
    assert transports[0].closed == 1


def test_new_app_lifespan_has_a_fresh_client(monkeypatch: pytest.MonkeyPatch) -> None:
    transports, clients, _ = install_fake_generation(
        monkeypatch, {PRIMARY: [ok("first"), ok("second")]}
    )
    with planning_app(configured_settings()) as application:
        for _ in range(2):
            with TestClient(application) as http:
                assert http.post("/api/plans", json=body()).status_code == 200
        assert clients[0] is not clients[1]
        assert len(transports) == 2 and all(t.closed == 1 for t in transports)


def test_cold_and_unsupported_requests_keep_sdk_lazy(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("roomcraft_api.llm_gemini.genai.Client", no_producer)
    with planning_app(configured_settings()) as application, TestClient(application) as http:
        assert getattr(application.state, "planning_client", None) is None
        reply = http.post("/api/plans", json=body(profile={"must_haves": ["wardrobe"]}))
        assert reply.status_code == 200 and reply.json()["status"] == "user_action_required"
        assert application.state.planning_client._client is None
    assert application.state.planning_client is None


def test_manual_verification_needs_no_client_or_model_config(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("roomcraft_api.llm_gemini.genai.Client", no_producer)
    with planning_app(Settings(_env_file=None)) as application, TestClient(application) as http:
        reply = http.post(
            "/api/plans/check",
            json={
                "request": body(profile={"must_haves": ["desk"]}),
                "candidate": candidate().model_dump(mode="json"),
            },
        )
        assert reply.status_code == 200 and reply.json()["status"] == "verified"
        assert getattr(application.state, "planning_client", None) is None


@pytest.mark.parametrize(
    "changes",
    [
        {"gemini_api_key": None},
        {"gemini_api_key": Settings(_env_file=None, gemini_api_key="").gemini_api_key},
        {"llm_attempt_reserve_eur": None},
        {"api_usd_to_eur": None},
    ],
)
def test_missing_config_blocks_before_client_construction(
    monkeypatch: pytest.MonkeyPatch, changes: dict[str, object]
) -> None:
    monkeypatch.setattr(planning_routes, "make_llm_client", no_producer)
    with (
        planning_app(configured_settings().model_copy(update=changes)) as application,
        TestClient(application) as http,
    ):
        assert http.post("/api/plans", json=body()).status_code == 503
        assert getattr(application.state, "planning_client", None) is None


@pytest.mark.parametrize("mutate_in_place", [False, True])
def test_changed_runtime_config_requires_restart(
    monkeypatch: pytest.MonkeyPatch, mutate_in_place: bool
) -> None:
    transports, _, _ = install_fake_generation(monkeypatch, {PRIMARY: [ok("first")]})
    settings = configured_settings()
    with planning_app(settings) as application, TestClient(application) as http:
        assert http.post("/api/plans", json=body()).status_code == 200
        if mutate_in_place:
            settings.llm_attempt_reserve_eur = Decimal("0.04")
        else:
            application.dependency_overrides[get_settings] = lambda: settings.model_copy(
                update={"llm_attempt_reserve_eur": Decimal("0.04")}
            )
        reply = http.post("/api/plans", json=body())
        assert reply.status_code == 503 and "restart" in reply.json()["detail"]
        assert len(transports) == 1 and len(transports[0].models.calls) == 1
        assert transports[0].closed == 0
    assert transports[0].closed == 1


def test_concurrent_first_access_builds_one_app_client_and_one_sdk(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    constructors: list[GeminiClient] = []
    transports: list[FakeTransport] = []
    entered = Event()
    release = Event()
    start = Barrier(9)

    def sdk(**kwargs: object) -> FakeTransport:
        transport = FakeTransport({})
        transports.append(transport)
        entered.set()
        assert release.wait(5)
        return transport

    def make_client(settings: Settings) -> GeminiClient:
        client = GeminiClient(settings)
        constructors.append(client)
        return client

    monkeypatch.setattr("roomcraft_api.llm_gemini.genai.Client", sdk)
    monkeypatch.setattr(planning_routes, "make_llm_client", make_client)
    settings = configured_settings()
    with planning_app(settings) as application, TestClient(application):

        def access() -> tuple[object, object]:
            start.wait(timeout=5)
            request = Request({"type": "http", "app": application})
            client = planning_routes.get_plan_client(request, settings)
            return client, client.client

        with ThreadPoolExecutor(max_workers=8) as executor:
            futures = [executor.submit(access) for _ in range(8)]
            start.wait(timeout=5)
            assert entered.wait(5)
            release.set()
            results = [future.result(timeout=5) for future in futures]
        assert len(constructors) == 1 and len(transports) == 1
        assert all(client is constructors[0] and sdk is transports[0] for client, sdk in results)
        assert transports[0].closed == 0
    assert transports[0].closed == 1


def test_failed_request_keeps_transport_open_until_shutdown(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    transports, _, _ = install_fake_generation(
        monkeypatch, {PRIMARY: [TimeoutError()], FALLBACK: [TimeoutError()]}
    )
    with planning_app(configured_settings()) as application, TestClient(application) as http:
        reply = http.post("/api/plans", json=body())
        assert reply.json()["status"] == "agent_unavailable"
        assert len(transports) == 1 and transports[0].closed == 0
    assert transports[0].closed == 1
