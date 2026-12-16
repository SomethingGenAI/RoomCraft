"""``POST /api/plans``: one planning request (ROO-94).

Thin HTTP layer over ``planning_service.run_planning``. Every answer has HTTP 200 and a
``status``; only ``verified`` carries a plan. 503 means the server is not configured (model
key, cost settings) or the catalogue is unavailable; 422 means the request is malformed.

Stateless: nothing is stored, so no consent step is needed. An edit sends the last verified
plan back in ``previous``; the server trusts none of it (see ``PreviousPlan``) and verifies the
new plan from scratch. A first plan gets ``PLAN_TIME_LIMIT_S``, an edit
``PLAN_EDIT_TIME_LIMIT_S`` (K6). Each request has its own spend ledger
(``SESSION_SPEND_CAP_EUR``); there is no allowance shared across requests and no 409 for
simultaneous requests (recorded limitation).
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path
from threading import Lock
from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request

from roomcraft_schema import CatalogueItem, ManualPlanRequest, Plan, PlanRequest, PlanResponse
from roomcraft_schema.catalogue import BedAccessProfile
from roomcraft_schema.checking import CheckPolicy
from roomcraft_schema.planning import ExplanationFactOut, PlanExplanation, ShoppingLine

from .catalogue_profiles import requested_bed_access
from .catalogue_recommendations import CatalogueRecommender
from .catalogue_routes import CatalogueData, get_current_catalogue
from .config import Settings, get_settings
from .llm_client import llm_configured, make_llm_client
from .llm_tasks import TextGenerator
from .manual_planning import check_manual_plan
from .planning_service import (
    CatalogueRuntime,
    Destination,
    PlanningResult,
    PlanRequestData,
    PreviousPlan,
    ProducerFactory,
    gemini_producer,
    run_planning,
)

router = APIRouter(prefix="/plans", tags=["planning"])
POLICY_FILE = Path(__file__).resolve().parent / "policies" / "check_policy.v1.json"
# Protect first access and shutdown, not generation: each request retains its own ledger.
_plan_client_lock = Lock()


@lru_cache(maxsize=1)
def check_policy() -> CheckPolicy:
    data = json.loads(POLICY_FILE.read_text())
    data.pop("_note", None)
    return CheckPolicy.model_validate(data)


def get_plan_client(
    request: Request,
    settings: Annotated[Settings, Depends(get_settings)],
) -> TextGenerator:
    """Reuse this app's lazy transport/cooldown; run_planning binds the request ledger."""
    # Planning needs the text model and Gemini style embeddings (catalogue search).
    gemini_key = settings.gemini_api_key
    if not llm_configured(settings) or gemini_key is None or not gemini_key.get_secret_value():
        raise HTTPException(503, "The language model is not configured.")
    if settings.llm_attempt_reserve_eur is None or settings.api_usd_to_eur is None:
        raise HTTPException(503, "API cost limits are not configured.")
    with _plan_client_lock:
        client = getattr(request.app.state, "planning_client", None)
        if client is None:
            client = make_llm_client(settings.model_copy(deep=True))
            request.app.state.planning_client = client
        elif client.settings != settings:
            # Never mix an existing client's tariff/key with a different request config.
            raise HTTPException(503, "Language-model configuration changed; restart the API.")
        return client


def close_plan_client(app: FastAPI) -> None:
    """Release this app's transport at shutdown without constructing an unused SDK."""
    with _plan_client_lock:
        client = getattr(app.state, "planning_client", None)
        app.state.planning_client = None
        if client is not None:
            client.close()


def get_catalogue(
    data: Annotated[CatalogueData, Depends(get_current_catalogue)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> CatalogueRuntime:
    """The current catalogue bundle from PostgreSQL (same source as Picks), with no file
    fallback; an unavailable database is 503. Offline evals still use the JSON files."""
    catalogue, bundle = data
    recommender = CatalogueRecommender(
        catalogue, bundle.media, bundle.space, bundle.vectors, settings=settings
    )
    return CatalogueRuntime(catalogue, bundle.media, recommender)


def get_producer_factory() -> ProducerFactory:
    """Style-embedding producer; tests override it with a fake."""
    return gemini_producer


def get_clock() -> Callable[[], datetime]:
    """Catalogue validity is checked at this time; tests pin it to the catalogue's date."""
    return lambda: datetime.now(UTC)


def _bed_profiles(request: PlanRequest) -> tuple[BedAccessProfile, ...]:
    if "bed_access_profile" in request.destination.model_fields_set:
        return (request.destination.bed_access_profile,)
    wishes = list(request.wishes)
    if request.previous and request.previous.change_request:
        wishes.append(request.previous.change_request)
    return requested_bed_access(wishes)


def request_data(request: PlanRequest, policy: CheckPolicy) -> PlanRequestData:
    """Trusted planning input. The model later sees only the wishes, inside delimiters."""
    previous = request.previous
    profiles = _bed_profiles(request)
    wish = "\n".join(request.wishes)
    if previous is not None and previous.change_request:
        wish += "\nChange to the current plan: " + previous.change_request
    entrance = request.entrance_id or next(o.id for o in request.room.openings if o.kind == "door")
    style = request.style if request.style != "no_preference" else ""
    style_text = style or " ".join(request.profile.style_tags) or "simple furniture"
    return PlanRequestData(
        room=request.room,
        profile=request.profile,
        user_wish=wish,
        style_text=style_text,
        budget_cents=request.budget_cents,
        policy=policy,
        entrance_id=entrance,
        destination=Destination(
            request.destination.postal_code,
            request.destination.fulfilment_mode,
            request.destination.pickup_store_id,
            profiles[0],
        ),
        feedback=list(request.feedback),
        owned_item_categories={k: v.category for k, v in request.owned_items.items()},
        owned_access_sides={k: list(v.access_sides) for k, v in request.owned_items.items()},
        plan_id=previous.plan.id if previous is not None else "plan",
        previous=(
            PreviousPlan(
                previous.plan, frozenset(previous.pinned_item_ids), previous.change_request
            )
            if previous is not None
            else None
        ),
    )


def shopping_list(plan: Plan, runtime: CatalogueRuntime) -> list[ShoppingLine]:
    """Every purchase of the verified plan, from its trusted snapshots and the catalogue."""
    products = {p.id: p for p in runtime.catalogue.products}
    lines = []
    for item in plan.items:
        if not isinstance(item, CatalogueItem):
            continue
        if item.snapshot.purchase_lines:
            lines += [
                ShoppingLine(
                    item_id=item.id,
                    product_id=line.product_id,
                    title=line.title,
                    product_url=line.product_url,
                    quantity=line.quantity,
                    unit_price_cents=line.unit_price_cents,
                    price_checked_at=line.price_checked_at,
                )
                for line in item.snapshot.purchase_lines
            ]
        else:
            product = products[item.product_id]
            lines.append(
                ShoppingLine(
                    item_id=item.id,
                    product_id=item.product_id,
                    title=product.title,
                    product_url=product.product_url,
                    quantity=1,
                    unit_price_cents=item.snapshot.price_cents,
                    price_checked_at=item.snapshot.price_checked_at,
                )
            )
    return lines


def response(
    request: PlanRequest, result: PlanningResult, runtime: CatalogueRuntime
) -> PlanResponse:
    """Numbers come from the verified plan and catalogue data, never from the model."""
    outcome = result.outcome
    plan = outcome.plan if outcome.released else None
    shopping = shopping_list(plan, runtime) if plan is not None else []
    explanation = None
    if result.explanation is not None:
        explanation = PlanExplanation(
            state=result.explanation.state,
            message=result.explanation.message,
            facts=[
                ExplanationFactOut(
                    text=f.text, code=f.code, items=list(f.items), value=f.value, unit=f.unit
                )
                for f in result.explanation.facts
            ],
        )
    total = plan.total_cents() if plan is not None else None
    rejection = outcome.rejection or {}
    ids = rejection.get("product_ids") or rejection.get("ids") or []
    return PlanResponse(
        status=outcome.status,
        reason=outcome.reason,
        plan=plan,
        verified_against=request.room if plan is not None else None,
        shopping_list=shopping,
        delivery_cents=(
            total - sum(line.quantity * line.unit_price_cents for line in shopping)
            if total is not None
            else None
        ),
        total_cents=total,
        explanation=explanation,
        rejection_reason=str(rejection["reason"]) if "reason" in rejection else None,
        rejection_ids=[str(i) for i in ids],  # type: ignore[union-attr]
        rejection_categories=[str(c) for c in rejection.get("categories") or []],  # type: ignore[union-attr]
    )


@router.post("/check")
def check_manual_candidate(
    body: ManualPlanRequest,
    runtime: Annotated[CatalogueRuntime, Depends(get_catalogue)],
    clock: Annotated[Callable[[], datetime], Depends(get_clock)],
) -> PlanResponse:
    """Check exact manual positions against fresh source facts, with no model dependency."""
    data = request_data(body.request, check_policy())
    result = check_manual_plan(data, body.candidate, runtime, now=clock)
    # A manual pose cannot rotate. Rebuild and independently check the other
    # approved side only when the user explicitly allowed either.
    if result.outcome.status == "not_verified":
        for profile in _bed_profiles(body.request):
            if profile != data.destination.bed_access_profile:
                destination = replace(data.destination, bed_access_profile=profile)
                result = check_manual_plan(
                    replace(data, destination=destination), body.candidate, runtime, now=clock
                )
    return response(body.request, result, runtime)


@router.post("")
def create_plan(
    request: PlanRequest,
    client: Annotated[TextGenerator, Depends(get_plan_client)],
    runtime: Annotated[CatalogueRuntime, Depends(get_catalogue)],
    settings: Annotated[Settings, Depends(get_settings)],
    producer_factory: Annotated[ProducerFactory, Depends(get_producer_factory)],
    clock: Annotated[Callable[[], datetime], Depends(get_clock)],
) -> PlanResponse:
    """Plan a room. Only ``status == "verified"`` releases a plan; the budget is never changed."""
    data = request_data(request, check_policy())
    # Cheaper edits recheck the existing pose before solving, even for unpinned
    # beds. Use its side only as a hint when either is allowed. Rebuild all facts.
    if request.previous and len(_bed_profiles(request)) == 2:
        beds = {p.id for p in runtime.catalogue.products if p.category == "bed"}
        if any(
            isinstance(i, CatalogueItem)
            and i.product_id in beds
            and i.snapshot.right_clearance_cm
            and not i.snapshot.left_clearance_cm
            for i in request.previous.plan.items
        ):
            data.destination = replace(data.destination, bed_access_profile="single_right")
    result = run_planning(
        data,
        client,
        runtime=runtime,
        settings=settings,
        producer_factory=producer_factory,
        now=clock,
        time_limit_s=(
            settings.plan_edit_time_limit_s
            if request.previous is not None
            else settings.plan_time_limit_s
        ),
    )
    return response(request, result, runtime)
