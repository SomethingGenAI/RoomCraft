"""Planning service: builds the agent from real parts for one planning request (ROO-94).

The orchestrator (``plan_room``) only receives ready-made parts. This module builds them from
trusted data for one request:

- the catalogue, its Picks media and precomputed image vectors (loaded once per process);
- the catalogue validated now for the user's destination;
- one spend ledger shared by the agent's model calls and the style-search embeddings;
- the style search (``AgentCatalogueSearch``) and the agent's turn state from the intake profile
  and the measured room.

The model never sees this module's inputs except through the four agent tools. Placement, fit
and budget stay in the solver and checker. The result carries A's code-owned explanation facts
(``render_solve_explanation``), never model prose.

Not covered yet: pins from an earlier verified plan (needs the planning session) and chat edits.
"""

from __future__ import annotations

import json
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
    CatalogueRecommendationRequest,
    OwnedRef,
    Plan,
    ProductFeedback,
    Room,
)
from roomcraft_schema.catalogue import BedAccessProfile, CatalogueValidation
from roomcraft_schema.checking import AccessSide, CheckPolicy
from roomcraft_schema.commerce import FulfilmentMode
from roomcraft_schema.embeddings import EmbeddingSpace, EmbeddingVector
from roomcraft_schema.intake import WishProfile
from roomcraft_schema.media import CatalogueMedia
from roomcraft_solver.explanations import Explanation, render_solve_explanation

from .agent_tools import ToolDispatcher, TurnStateError
from .api_cost import PlanCostLedger
from .catalogue import validate_catalogue
from .catalogue_agent import AgentCatalogueSearch
from .catalogue_recommendations import CatalogueRecommender
from .config import REPO_ROOT, Settings, get_settings
from .embedding_provider import EmbeddingFailure, GeminiEmbeddingProducer
from .embeddings import ImageEmbeddingCache
from .llm_client import plan_cost_ledger
from .llm_tasks import TextGenerator
from .orchestrator import PlanningInputs, PlanningOutcome, input_status, plan_room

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


def gemini_producer(settings: Settings, ledger: PlanCostLedger) -> EmbeddingProducer:
    # Style queries are never cached or stored; the image cache is unused on this path.
    cache = ImageEmbeddingCache(Path(tempfile.gettempdir()) / "roomcraft-unused-image-cache")
    return GeminiEmbeddingProducer(settings, cache, ledger=ledger)


def start_plan(data: PlanRequestData, validation: CatalogueValidation) -> Plan:
    """The trusted starting plan: the user's budget and retained owned furniture, no products.

    Owned plan items reuse the room's owned item IDs, so ``owned_access_sides`` keys match.
    """
    owned = [
        OwnedRef(id=item.id, source="owned", owned_item_id=item.id)
        for item in data.room.owned_items
        if item.mode != "replace"
    ]
    return Plan(
        schema_version="1.0",
        id=data.plan_id,
        room_id=data.room.id,
        room_revision=data.room.revision,
        budget_cents=data.budget_cents,
        catalogue_snapshot=validation.snapshot_id,
        items=owned,
    )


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
    as_of = now()

    def finish(outcome: PlanningOutcome, explanation: Explanation | None = None) -> PlanningResult:
        return PlanningResult(
            outcome, explanation, ledger.accounted_eur, time.monotonic() - started
        )

    validation = validate_catalogue(
        runtime.catalogue,
        postal_code=data.destination.postal_code,
        as_of=as_of,
        fulfilment_mode=data.destination.fulfilment_mode,
        pickup_store_id=data.destination.pickup_store_id,
        bed_access_profile=data.destination.bed_access_profile,
    )
    try:
        with producer_factory(settings, ledger) as producer:
            query = producer.embed_text(data.style_text)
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
                now=lambda: as_of,
            )
            state = search.turn_state_for(
                data.profile, data.room, owned_item_categories=data.owned_item_categories
            )
            inputs = PlanningInputs(
                room=data.room,
                original=start_plan(data, validation),
                catalogue=runtime.catalogue,
                validation=validation,
                policy=data.policy,
                entrance_id=data.entrance_id,
                user_wish=data.user_wish,
                owned_access_sides=data.owned_access_sides,
            )
            outcome = plan_room(
                client,
                ToolDispatcher(state, search=search),
                inputs,
                settings=settings,
                ledger=ledger,
                time_limit_s=time_limit_s,
            )
    except TurnStateError as exc:
        return finish(PlanningOutcome(input_status(exc), exc.reason, rejection=exc.as_result()))
    except EmbeddingFailure as exc:
        # Before the agent ran: the style query could not be embedded.
        if exc.code in _SPEND_CODES:
            return finish(PlanningOutcome("spend_limit", _SPEND_CODES[exc.code]))
        return finish(PlanningOutcome("agent_unavailable", f"EmbeddingFailure:{exc.code}"))
    return finish(outcome, explain(data.room, outcome))


def explain(room: Room, outcome: PlanningOutcome) -> Explanation | None:
    """A's code-owned facts for the final solve attempt; None when nothing was solved."""
    if outcome.recovery is None or outcome.context is None or not outcome.recovery.attempts:
        return None
    return render_solve_explanation(room, outcome.context, outcome.recovery.attempts[-1].result)
