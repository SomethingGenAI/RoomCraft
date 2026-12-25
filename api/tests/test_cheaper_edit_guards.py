"""Current request guards for one cheaper swap; real solver/catalogue, fake model only."""

from __future__ import annotations

import logging
from collections.abc import Iterator
from copy import deepcopy
from dataclasses import dataclass
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from test_catalogue_rag_flow import load_real_inputs, make_real_candidate
from test_planning_routes import SETTINGS, CheaperDeskInterpreter, body
from test_planning_service import runtime

from roomcraft_api import planning_service
from roomcraft_api.catalogue import validate_catalogue
from roomcraft_api.catalogue_quotes import resolve_delivery
from roomcraft_api.config import get_settings
from roomcraft_api.llm_client import LLMResult
from roomcraft_api.llm_gemini import GeminiClient
from roomcraft_api.main import app
from roomcraft_api.planning_routes import get_catalogue, get_clock, get_plan_client
from roomcraft_schema import Plan, SolveLimits, VerificationContext
from roomcraft_solver.costing import quote_delivery
from roomcraft_solver.placement import solve_layout

# End-to-end planning flow (real catalogue + solver); deselect with -m 'not slow'.
pytestmark = pytest.mark.slow


@pytest.fixture(scope="module")
def request_body() -> dict[str, object]:
    room, source, context = make_real_candidate()
    catalogue, _, _, _, as_of = load_real_inputs()
    validation = validate_catalogue(
        catalogue,
        postal_code="80331",
        as_of=as_of,
        fulfilment_mode="self_transport",
        pickup_store_id="ikea_de_066",
        bed_access_profile="single_left",
    )
    desk = next(i for i in source.items if i.id == "item_desk")
    desk.product_id = "ikea_69416884"
    desk.snapshot = context.products[desk.product_id]
    context.delivery = resolve_delivery(source, validation)
    result = solve_layout(room, source, context, SolveLimits(time_limit_s=10, max_candidates=20))
    assert result.status == "verified" and result.plan is not None
    return body(
        previous={
            "plan": result.plan.model_dump(mode="json"),
            "pinned_item_ids": [],
            "change_request": "a cheaper desk PRIVATE_WISH",
        }
    )


class Interpreter(CheaperDeskInterpreter):
    def __init__(self) -> None:
        super().__init__("item_desk")
        self.calls: list[dict[str, object]] = []

    def generate(self, contents: object, *, purpose: str, **kwargs: object) -> LLMResult:
        self.calls.append(kwargs)
        return super().generate(contents, purpose=purpose, **kwargs)


@pytest.fixture
def http() -> Iterator[tuple[TestClient, Interpreter]]:
    bundle = runtime()
    _, _, _, _, as_of = load_real_inputs()
    interpreter = Interpreter()
    app.dependency_overrides[get_settings] = lambda: SETTINGS
    app.dependency_overrides[get_catalogue] = lambda: bundle
    app.dependency_overrides[get_clock] = lambda: lambda: as_of
    app.dependency_overrides[get_plan_client] = lambda: interpreter
    try:
        yield TestClient(app), interpreter
    finally:
        app.dependency_overrides.clear()


@pytest.mark.parametrize("missing", ["sofa", "wardrobe"])
def test_current_must_haves_block_without_model_calls(
    http: tuple[TestClient, Interpreter],
    request_body: dict[str, object],
    missing: str,
) -> None:
    client, interpreter = http
    request = deepcopy(request_body)
    request["profile"] = {"must_haves": ["bed", "desk", missing]}
    response = client.post("/api/plans", json=request)
    assert response.status_code == 200
    assert response.json()["status"] == "user_action_required"
    assert response.json()["plan"] is None and not interpreter.calls


@pytest.mark.parametrize("pinned", [False, True])
def test_passed_retained_product_requires_user_action(
    http: tuple[TestClient, Interpreter],
    request_body: dict[str, object],
    pinned: bool,
) -> None:
    client, _ = http
    request = deepcopy(request_body)
    bed = next(i for i in request["previous"]["plan"]["items"] if i["id"] == "item_bed")
    product = next(p for p in runtime().catalogue.products if p.id == bed["product_id"])
    request["feedback"] = [
        {"product_id": product.id, "variant_id": product.variant_id, "vote": "pass"}
    ]
    request["previous"]["pinned_item_ids"] = ["item_bed"] if pinned else []
    result = client.post("/api/plans", json=request).json()
    assert result["status"] == "user_action_required" and result["plan"] is None


def test_disliked_replacement_is_filtered(
    http: tuple[TestClient, Interpreter],
    request_body: dict[str, object],
) -> None:
    client, _ = http
    request = deepcopy(request_body)
    room, _, context = make_real_candidate()
    catalogue, _, _, _, as_of = load_real_inputs()
    validation = validate_catalogue(
        catalogue,
        postal_code="80331",
        as_of=as_of,
        fulfilment_mode="self_transport",
        pickup_store_id="ikea_de_066",
        bed_access_profile="single_left",
    )
    previous = Plan.model_validate(request["previous"]["plan"])
    previous.items = [i for i in previous.items if i.id == "item_desk"]
    previous.placements = [p for p in previous.placements if p.item == "item_desk"]
    previous.preferences = []
    previous.verification = None
    previous.delivery = None
    context = VerificationContext.model_validate(
        {**context.model_dump(), "required_item_ids": ["item_desk"]}
    )
    context.delivery = resolve_delivery(previous, validation)
    previous.delivery = quote_delivery(previous, context)
    request["previous"]["plan"] = previous.model_dump(mode="json")
    request["profile"] = {"must_haves": ["desk"], "dislikes": ["light_colours"]}
    result = client.post("/api/plans", json=request).json()
    assert result["status"] == "not_verified" and result["plan"] is None


@pytest.mark.parametrize("blocked", [False, True])
def test_edit_logs_once_with_duration_outcome_and_cost_without_user_text(
    http: tuple[TestClient, Interpreter],
    request_body: dict[str, object],
    caplog: pytest.LogCaptureFixture,
    blocked: bool,
) -> None:
    client, _ = http
    request = deepcopy(request_body)
    if blocked:
        request["profile"] = {"must_haves": ["desk", "sofa"]}
    with caplog.at_level(logging.INFO, logger="roomcraft_api.orchestrator"):
        result = client.post("/api/plans", json=request).json()
    records = [r.getMessage() for r in caplog.records if r.getMessage().startswith("planning ")]
    assert len(records) == 1
    assert f"status={result['status']}" in records[0]
    assert "elapsed_s=" in records[0] and "ledger_eur=" in records[0]
    assert f"llm_calls={0 if blocked else 1}" in records[0]
    assert "PRIVATE_WISH" not in caplog.text


@dataclass
class Clock:
    now: float = 100.0


def test_expired_catalogue_preflight_starts_no_model_call(
    http: tuple[TestClient, Interpreter],
    request_body: dict[str, object],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client, interpreter = http
    clock = Clock()
    validate = planning_service.validate_catalogue

    def slow_validation(*args: object, **kwargs: object) -> object:
        result = validate(*args, **kwargs)
        clock.now += SETTINGS.plan_edit_time_limit_s + 1
        return result

    monkeypatch.setattr(planning_service, "validate_catalogue", slow_validation)
    monkeypatch.setattr(planning_service.time, "monotonic", lambda: clock.now)
    result = client.post("/api/plans", json=request_body).json()
    # Merge with #48: every planning deadline reports agent_incomplete/time_limit.
    assert (result["status"], result["reason"]) == ("agent_incomplete", "time_limit")
    assert result["plan"] is None
    assert interpreter.calls == []


def test_interpretation_deadline_stops_fallback_and_records_failed_attempt(
    http: tuple[TestClient, Interpreter],
    request_body: dict[str, object],
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    client, _ = http
    clock = Clock()
    calls = []

    def generate_content(*, model: str, config: object, **kwargs: object) -> object:
        calls.append(model)
        assert config.http_options.timeout <= 25_000
        clock.now += 26
        raise TimeoutError("PRIVATE_PROVIDER_ERROR")

    settings = SETTINGS.model_copy(
        update={
            "llm_model": "primary",
            "llm_fallback_model": "fallback",
            "plan_edit_time_limit_s": 25,
        }
    )
    app.dependency_overrides[get_settings] = lambda: settings
    model = GeminiClient(
        settings,
        client=SimpleNamespace(models=SimpleNamespace(generate_content=generate_content)),
        clock=lambda: clock.now,
    )
    app.dependency_overrides[get_plan_client] = lambda: model
    monkeypatch.setattr(planning_service.time, "monotonic", lambda: clock.now)
    with caplog.at_level(logging.INFO, logger="roomcraft_api.orchestrator"):
        result = client.post("/api/plans", json=request_body).json()
    assert (result["status"], result["reason"]) == ("agent_incomplete", "time_limit")
    assert result["plan"] is None
    assert calls == ["primary"]
    assert "failed_llm_requests=1" in caplog.text and "ledger_eur=0.03" in caplog.text
    assert "PRIVATE_PROVIDER_ERROR" not in caplog.text
