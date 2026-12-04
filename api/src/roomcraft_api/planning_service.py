"""Planning service: builds the agent from real parts for one planning request (ROO-94).

The orchestrator (``plan_room``) only receives ready-made parts. This module builds them from
trusted data for one request:

- the catalogue, its Picks media and image vectors: from the PostgreSQL bundle in the API
  (``planning_routes.get_catalogue``), from the JSON files for offline evals;
- the catalogue validated now for the user's destination;
- one spend ledger shared by the agent's model calls and the style-search embeddings;
- the style search (``AgentCatalogueSearch``) and the agent's turn state from the intake profile
  and the measured room.

The model never sees this module's inputs except through the four agent tools. Placement, fit
and budget stay in the solver and checker. The result carries A's code-owned explanation facts
(``render_solve_explanation``), never model prose.

Edits are stateless: the caller passes the last verified plan back (``PreviousPlan``). Nothing
in it is trusted. Pinned items keep their product and position, with a fresh catalogue snapshot;
the other earlier products are offered to the agent again; the new plan is verified from scratch.
"""

from __future__ import annotations

import json
import logging
import tempfile
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from typing import Protocol

from roomcraft_schema import (
    CatalogueFile,
    CatalogueItem,
    CatalogueRecommendationRequest,
    OwnedRef,
    Plan,
    ProductFeedback,
    Room,
)
from roomcraft_schema.catalogue import BedAccessProfile, CatalogueValidation
from roomcraft_schema.checking import AccessSide, CheckPolicy, VerificationContext
from roomcraft_schema.commerce import FulfilmentMode
from roomcraft_schema.embeddings import EmbeddingSpace, EmbeddingVector
from roomcraft_schema.intake import WishProfile
from roomcraft_schema.media import CatalogueMedia
from roomcraft_solver.explanations import Explanation, render_solve_explanation

from .agent_tools import ToolDispatcher, TurnState, TurnStateError, turn_state_for
from .api_cost import PlanCostLedger
from .catalogue import validate_catalogue
from .catalogue_agent import AgentCatalogueSearch
from .catalogue_quotes import resolve_delivery
from .catalogue_recommendations import CatalogueRecommender
from .config import REPO_ROOT, Settings, get_settings
from .embedding_provider import EmbeddingFailure, GeminiEmbeddingProducer
from .embeddings import ImageEmbeddingCache
from .intake.catalogue_terms import catalogue_terms
from .llm_client import plan_cost_ledger
from .llm_tasks import TextGenerator
from .orchestrator import PlanningInputs, PlanningOutcome, input_status, plan_room

logger = logging.getLogger(__name__)

_SPEND_CODES = {
    "PLAN_API_SPEND_LIMIT": "PLAN_API_SPEND_LIMIT",
    "SPEND_LIMIT": "EMBEDDING_SPEND_LIMIT",
}


@dataclass(frozen=True)
class CatalogueRuntime:
    """Catalogue data shared by all requests of one process. Read-only."""

    catalogue: CatalogueFile
    media: CatalogueMedia
    recommender: CatalogueRecommender


def _resolve(path: Path) -> Path:
    return path if path.is_absolute() else REPO_ROOT / path


def load_catalogue_runtime(settings: Settings) -> CatalogueRuntime:
    """Load the catalogue, media and image vectors named in the settings."""
    catalogue = CatalogueFile.model_validate_json(_resolve(settings.catalogue_path).read_bytes())
    media = CatalogueMedia.model_validate_json(_resolve(settings.catalogue_media_path).read_bytes())
    export = json.loads(_resolve(settings.catalogue_vectors_path).read_bytes())
    space = EmbeddingSpace.model_validate(export["gemini_space"])
    vectors = {
        item["product_id"]: EmbeddingVector.model_validate(item["gemini"])
        for item in export["products"]
    }
    recommender = CatalogueRecommender(catalogue, media, space, vectors, settings=settings)
    return CatalogueRuntime(catalogue, media, recommender)


@lru_cache(maxsize=1)
def default_catalogue_runtime() -> CatalogueRuntime:
    return load_catalogue_runtime(get_settings())


@dataclass(frozen=True)
class Destination:
    """Where the products go; it decides delivery fees and which products are eligible."""

    postal_code: str
    fulfilment_mode: FulfilmentMode = "delivery"
    pickup_store_id: str | None = None
    bed_access_profile: BedAccessProfile = "catalogue_default"


@dataclass(frozen=True)
class PreviousPlan:
    """An edit request's earlier plan (untrusted, from the caller) and the items to pin."""

    plan: Plan
    pinned_item_ids: frozenset[str] = frozenset()


class EditRejected(ValueError):
    """The earlier plan cannot be used as it is; the user must unpin or start again."""

    def __init__(self, status: str, reason: str, ids: list[str]) -> None:
        super().__init__(reason)
        self.status = status
        self.reason = reason
        self.ids = ids


@dataclass
class PlanRequestData:
    """One planning request, from trusted backend data (validated room, intake profile).

    ``user_wish`` and ``style_text`` are user text: they reach the model only inside prompt
    delimiters and the embedding template. ``budget_cents`` is the user's, never the model's.
    ``policy`` is the check policy the plan is verified against (walkway width, clearances).
    ``owned_item_categories`` maps measured retained owned items to a confirmed category;
    ``owned_access_sides`` gives their access sides. Both come from the user, not the model.
    """

    room: Room
    profile: WishProfile
    user_wish: str
    style_text: str
    budget_cents: int
    policy: CheckPolicy
    entrance_id: str
    destination: Destination
    plan_id: str = "plan"
    feedback: list[ProductFeedback] = field(default_factory=list)
    owned_item_categories: Mapping[str, str] = field(default_factory=dict)
    owned_access_sides: Mapping[str, list[AccessSide]] = field(default_factory=dict)
    previous: PreviousPlan | None = None


@dataclass
class PlanningResult:
    """What the caller may show. ``outcome.plan`` is set only for a verified plan."""

    outcome: PlanningOutcome
    explanation: Explanation | None
    ledger_eur: Decimal
    elapsed_s: float


class EmbeddingProducer(Protocol):
    def embed_text(self, text: str) -> EmbeddingVector: ...

    def __enter__(self) -> EmbeddingProducer: ...

    def __exit__(self, *args: object) -> None: ...


ProducerFactory = Callable[[Settings, PlanCostLedger], EmbeddingProducer]


def gemini_producer(
    settings: Settings,
    ledger: PlanCostLedger,
    *,
    space: EmbeddingSpace | None = None,
    deadline: float | None = None,
) -> EmbeddingProducer:
    # Style queries are never cached or stored; the image cache is unused on this path.
    cache = ImageEmbeddingCache(Path(tempfile.gettempdir()) / "roomcraft-unused-image-cache")
    if space is not None:
        settings = Settings.model_validate(
            {
                **settings.model_dump(),
                "embedding_model": space.model,
                "embedding_model_revision": space.model_revision,
                "embedding_dimensions": space.dimensions,
            }
        )
    options = {} if space is None else {"recipe_id": space.recipe_id}
    return GeminiEmbeddingProducer(settings, cache, ledger=ledger, deadline=deadline, **options)


def start_plan(data: PlanRequestData, validation: CatalogueValidation) -> Plan:
    """The trusted starting plan: the user's budget, retained owned furniture and, for an edit,
    the pinned products with their earlier positions. No other products.

    Owned plan items reuse the room's owned item IDs, so ``owned_access_sides`` keys match.
    Pinned items get the current catalogue snapshot (price, size), never the caller's copy;
    their positions only become solver constraints and are checked again.
    """
    items: list[OwnedRef | CatalogueItem] = [
        OwnedRef(id=item.id, source="owned", owned_item_id=item.id)
        for item in data.room.owned_items
        if item.mode != "replace"
    ]
    placements = []
    previous = data.previous
    if previous is not None:
        if (previous.plan.room_id, previous.plan.room_revision) != (
            data.room.id,
            data.room.revision,
        ):
            raise EditRejected("invalid_input", "previous_plan_other_room", [])
        eligible = {a.product_id: a.snapshot for a in validation.assessments if a.eligible}
        placed = {p.item: p for p in previous.plan.placements}
        earlier = {i.id: i for i in previous.plan.items if isinstance(i, CatalogueItem)}
        if bad := sorted(previous.pinned_item_ids - (earlier.keys() & placed.keys())):
            raise EditRejected("invalid_input", "pinned_item_not_placed", bad)
        if overlap := sorted(previous.pinned_item_ids & {item.id for item in items}):
            raise EditRejected("invalid_input", "pinned_owned_id_conflict", overlap)
        pins = sorted(previous.pinned_item_ids, key=lambda key: earlier[key].priority)
        if gone := [
            earlier[key].product_id for key in pins if earlier[key].product_id not in eligible
        ]:
            # Sold out, expired price or no longer deliverable: only the user can unpin it.
            raise EditRejected("user_action_required", "pinned_product_unavailable", gone)
        for rank, key in enumerate(pins, start=1):
            old = earlier[key]
            items.append(
                CatalogueItem(
                    id=old.id,
                    source="catalogue",
                    product_id=old.product_id,
                    snapshot=eligible[old.product_id],
                    role=old.role,
                    priority=rank,
                    pinned=True,
                )
            )
            placements.append(placed[key])
    return Plan(
        schema_version="1.0",
        id=data.plan_id,
        room_id=data.room.id,
        room_revision=data.room.revision,
        budget_cents=data.budget_cents,
        catalogue_snapshot=validation.snapshot_id,
        items=items,
        placements=placements,
    )


def offer_earlier_products(
    state: TurnState,
    data: PlanRequestData,
    catalogue: CatalogueFile,
    validation: CatalogueValidation,
) -> list[dict[str, object]]:
    """Let the agent keep earlier products without searching again (edits only).

    Offered are only products a search could return now: currently eligible for this
    destination, not excluded or passed, and without a disliked style. Anything else would
    pass the agent tool but fail ``selection_from_agent`` and end the whole edit. The agent's
    selection still goes through every eligibility, budget and fit check. Returns the agent's
    view of the offered products.
    """
    if data.previous is None:
        return []
    eligible = {a.product_id for a in validation.assessments if a.eligible}
    products = {p.id: p for p in catalogue.products if p.category and p.id in eligible}
    categories = {key: str(p.category) for key, p in products.items()}
    earlier = [
        item
        for item in data.previous.plan.items
        if isinstance(item, CatalogueItem)
        and item.id not in data.previous.pinned_item_ids
        and item.product_id in products
        and item.product_id not in state.excluded_product_ids
        and not set(products[item.product_id].style_tags) & state.disliked_attribute_tags
    ]
    pinned = [
        item
        for item in data.previous.plan.items
        if isinstance(item, CatalogueItem)
        and item.id in data.previous.pinned_item_ids
        and item.product_id in products  # start_plan already required pins to be eligible
    ]
    for item in [*earlier, *pinned]:
        state.seen_product_ids.add(item.product_id)
        state.product_categories[item.product_id] = categories[item.product_id]
        state.product_style_tags[item.product_id] = frozenset(products[item.product_id].style_tags)
    return [
        {"product_id": item.product_id, "category": categories[item.product_id], "earlier": True}
        for item in earlier
    ]


def run_planning(
    data: PlanRequestData,
    client: TextGenerator,
    *,
    runtime: CatalogueRuntime | None = None,
    settings: Settings | None = None,
    ledger: PlanCostLedger | None = None,
    producer_factory: ProducerFactory = gemini_producer,
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
    time_limit_s: float | None = None,
) -> PlanningResult:
    """Run one planning request end to end. Only a verified outcome carries a plan.

    ``client`` must offer ``with_ledger`` (``GeminiClient`` does): every agent call and every
    style embedding of this request is charged to one ledger.
    """
    settings = settings or get_settings()
    runtime = runtime or default_catalogue_runtime()
    ledger = ledger or plan_cost_ledger(settings)
    started = time.monotonic()
    deadline = started + (settings.plan_time_limit_s if time_limit_s is None else time_limit_s)
    as_of = now()

    def finish(outcome: PlanningOutcome, explanation: Explanation | None = None) -> PlanningResult:
        elapsed = time.monotonic() - started
        # Include preflight/initial embedding time and zero-call rejections. B's orchestrator
        # still logs detailed model/recovery metrics for requests that reach its loop.
        logger.info(
            "planning_service status=%s elapsed_s=%.2f ledger_eur=%s input_rejection=%s",
            outcome.status,
            elapsed,
            ledger.accounted_eur,
            (outcome.rejection or {}).get("reason"),
        )
        return PlanningResult(outcome, explanation, ledger.accounted_eur, elapsed)

    validation = validate_catalogue(
        runtime.catalogue,
        postal_code=data.destination.postal_code,
        as_of=as_of,
        fulfilment_mode=data.destination.fulfilment_mode,
        pickup_store_id=data.destination.pickup_store_id,
        bed_access_profile=data.destination.bed_access_profile,
    )
    try:
        original = start_plan(data, validation)
        state = turn_state_for(
            data.profile,
            catalogue_terms(data.profile, available=runtime.recommender.catalogue_categories),
            data.room,
            pinned_product_ids=frozenset(
                i.product_id for i in original.items if isinstance(i, CatalogueItem)
            ),
            excluded_product_ids=frozenset(v.product_id for v in data.feedback if v.vote == "pass"),
            owned_item_categories=data.owned_item_categories,
            catalogue_categories=runtime.recommender.catalogue_categories,
        )
        if rejection := ToolDispatcher(state).input_rejection():
            return finish(
                PlanningOutcome(
                    "user_action_required", str(rejection["reason"]), rejection=rejection
                )
            )
        try:
            runtime.recommender.validate_feedback(
                list(data.feedback),
                eligible_product_ids={a.product_id for a in validation.assessments if a.eligible},
            )
        except ValueError:
            return finish(
                PlanningOutcome(
                    "invalid_input",
                    "invalid_catalogue_feedback",
                    rejection={
                        "reason": "invalid_catalogue_feedback",
                        "product_ids": sorted({v.product_id for v in data.feedback}),
                        "recovery": "refresh_catalogue_and_feedback",
                    },
                )
            )
        missing_access = sorted(state.owned_item_ids - data.owned_access_sides.keys())
        if missing_access:
            return finish(
                PlanningOutcome(
                    "invalid_input",
                    "owned_access_sides_missing",
                    rejection={
                        "reason": "owned_access_sides_missing",
                        "ids": missing_access,
                        "recovery": "confirm_owned_access_sides",
                    },
                )
            )
        earlier = offer_earlier_products(state, data, runtime.catalogue, validation)
        if time.monotonic() >= deadline:
            return finish(PlanningOutcome("agent_incomplete", "time_limit"))
        # Custom offline factories retain their existing two-argument interface.
        producer_context = (
            gemini_producer(
                settings, ledger, space=runtime.recommender.embedding_space, deadline=deadline
            )
            if producer_factory is gemini_producer
            else producer_factory(settings, ledger)
        )
        with producer_context as producer:
            query = producer.embed_text(data.style_text)
            if query.input_kind != "text" or query.space != runtime.recommender.embedding_space:
                raise EmbeddingFailure("MODEL_MISMATCH")
            search = AgentCatalogueSearch(
                runtime.recommender,
                CatalogueRecommendationRequest(
                    catalogue_snapshot=runtime.media.catalogue_snapshot,
                    preference_revision=0,
                    query=query,
                    feedback=list(data.feedback),
                ),
                embed_query=producer.embed_text,
                postal_code=data.destination.postal_code,
                fulfilment_mode=data.destination.fulfilment_mode,
                pickup_store_id=data.destination.pickup_store_id,
                bed_access_profile=data.destination.bed_access_profile,
                now=now,
            )
            inputs = PlanningInputs(
                room=data.room,
                original=original,
                catalogue=runtime.catalogue,
                validation=validation,
                policy=data.policy,
                entrance_id=data.entrance_id,
                user_wish=data.user_wish,
                owned_access_sides=data.owned_access_sides,
                earlier_products=earlier,
                current_validation=lambda: validate_catalogue(
                    runtime.catalogue,
                    postal_code=data.destination.postal_code,
                    as_of=now(),
                    fulfilment_mode=data.destination.fulfilment_mode,
                    pickup_store_id=data.destination.pickup_store_id,
                    bed_access_profile=data.destination.bed_access_profile,
                ),
                previous_plan=data.previous.plan if data.previous is not None else None,
            )
            outcome = plan_room(
                client,
                ToolDispatcher(state, search=search),
                inputs,
                settings=settings,
                ledger=ledger,
                time_limit_s=max(0, deadline - time.monotonic()),
            )
    except TurnStateError as exc:
        return finish(PlanningOutcome(input_status(exc), exc.reason, rejection=exc.as_result()))
    except EditRejected as exc:
        rejection: dict[str, object] = {"reason": exc.reason, "product_ids": exc.ids}
        return finish(PlanningOutcome(exc.status, exc.reason, rejection=rejection))  # type: ignore[arg-type]
    except EmbeddingFailure as exc:
        # Before the agent ran: the style query could not be embedded.
        if exc.code in _SPEND_CODES:
            return finish(PlanningOutcome("spend_limit", _SPEND_CODES[exc.code]))
        if exc.code == "DEADLINE" and time.monotonic() >= deadline:
            return finish(PlanningOutcome("agent_incomplete", "time_limit"))
        return finish(PlanningOutcome("agent_unavailable", f"EmbeddingFailure:{exc.code}"))
    if outcome.released:
        assert outcome.plan is not None and outcome.context is not None
        try:
            require_release_eligibility(data, runtime, outcome.plan, outcome.context, now())
        except EditRejected as exc:
            outcome.status = "release_check_failed"
            outcome.reason = exc.reason
            outcome.plan = None
            outcome.report = None
            outcome.rejection = {
                "reason": exc.reason,
                "product_ids": exc.ids,
                "recovery": "refresh_catalogue_and_retry",
            }
            return finish(outcome)
    return finish(outcome, explain(data.room, outcome))


def require_release_eligibility(
    data: PlanRequestData,
    runtime: CatalogueRuntime,
    plan: Plan,
    context: VerificationContext,
    as_of: datetime,
) -> None:
    """Reassess sources after checks; the exact verified facts must still be eligible.

    A request uses one immutable catalogue snapshot. A later assessment may remove
    expired products or delivery options, but cannot substitute facts or a new quote
    underneath the plan's existing verification. Such a change requires a new request.
    """
    validation = validate_catalogue(
        runtime.catalogue,
        postal_code=data.destination.postal_code,
        as_of=as_of,
        fulfilment_mode=data.destination.fulfilment_mode,
        pickup_store_id=data.destination.pickup_store_id,
        bed_access_profile=data.destination.bed_access_profile,
    )
    eligible = {a.product_id: a.snapshot for a in validation.assessments if a.eligible}
    selected = [item for item in plan.items if isinstance(item, CatalogueItem)]
    unavailable = sorted({item.product_id for item in selected} - eligible.keys())
    if unavailable:
        raise EditRejected(
            "release_check_failed", "catalogue_unavailable_before_release", unavailable
        )
    if (
        validation.snapshot_id != plan.catalogue_snapshot
        or validation.snapshot_id != context.catalogue_snapshot
        or any(
            item.snapshot != eligible[item.product_id]
            or context.products.get(item.product_id) != eligible[item.product_id]
            for item in selected
        )
    ):
        raise EditRejected("release_check_failed", "catalogue_changed_before_release", [])
    try:
        delivery = resolve_delivery(plan, validation)
    except ValueError as exc:
        raise EditRejected(
            "release_check_failed", "delivery_unavailable_before_release", []
        ) from exc
    if delivery != context.delivery:
        raise EditRejected("release_check_failed", "delivery_changed_before_release", [])


def explain(room: Room, outcome: PlanningOutcome) -> Explanation | None:
    """A's code-owned facts for the final solve attempt; None when nothing was solved."""
    if outcome.recovery is None or outcome.context is None or not outcome.recovery.attempts:
        return None
    final = outcome.recovery.attempts[-1].result
    if final.status == "verified" and not outcome.released:
        # Fit may pass before a later source/delivery/release check rejects the result.
        return None
    return render_solve_explanation(room, outcome.context, final)
