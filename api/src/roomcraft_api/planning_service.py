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
import re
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
    SolveLimits,
)
from roomcraft_schema.alternatives import AlternativeSearchLimits
from roomcraft_schema.catalogue import BedAccessProfile, CatalogueValidation
from roomcraft_schema.checking import AccessSide, CheckPolicy
from roomcraft_schema.commerce import FulfilmentMode
from roomcraft_schema.embeddings import EmbeddingSpace, EmbeddingVector
from roomcraft_schema.intake import WishProfile
from roomcraft_schema.media import CatalogueMedia
from roomcraft_solver.explanations import (
    Explanation,
    render_solve_explanation,
    render_verification_explanation,
)

from .agent_selection import check_product_exclusions, required_products_for
from .agent_tools import ToolDispatcher, TurnState, TurnStateError, turn_state_for
from .api_cost import PlanCostLedger
from .catalogue import validate_catalogue
from .catalogue_agent import AgentCatalogueSearch
from .catalogue_recommendations import CatalogueRecommender
from .config import REPO_ROOT, Settings, get_settings
from .embedding_provider import EmbeddingFailure, GeminiEmbeddingProducer
from .embeddings import ImageEmbeddingCache
from .intake.catalogue_terms import catalogue_terms
from .llm_client import (
    LLMConfigError,
    LLMDeadlineError,
    LLMRequestError,
    LLMResult,
    LLMSpendLimitError,
    LLMUnavailableError,
    plan_cost_ledger,
)
from .llm_tasks import LLMOutputError, PlanContext, TextGenerator, interpret_edit
from .orchestrator import (
    REQUEST_DEADLINE,
    PlanningInputs,
    PlanningOutcome,
    PlanningStatus,
    build_context,
    input_status,
    log_planning_outcome,
    plan_room,
)

_CHEAPER_EDIT = re.compile(
    r"\b(?:cheaper|less expensive|lower[- ](?:priced?|cost)|more affordable|less costly)\b",
    re.IGNORECASE,
)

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
    change_request: str | None = None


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


class ProducerFactory(Protocol):
    """Builds the request's style-embedding producer. ``deadline`` (``time.monotonic()``) is
    the request's time budget; every embedding call must end by then."""

    def __call__(
        self, settings: Settings, ledger: PlanCostLedger, *, deadline: float | None
    ) -> EmbeddingProducer: ...


def gemini_producer(
    settings: Settings, ledger: PlanCostLedger, *, deadline: float | None = None
) -> EmbeddingProducer:
    # Style queries are never cached or stored; the image cache is unused on this path.
    cache = ImageEmbeddingCache(Path(tempfile.gettempdir()) / "roomcraft-unused-image-cache")
    return GeminiEmbeddingProducer(settings, cache, ledger=ledger, deadline=deadline)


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


def input_problem(data: PlanRequestData, catalogue: CatalogueFile) -> tuple[str, list[str]] | None:
    """Request input that would otherwise only fail after paid model or embedding calls.

    Returns ``(reason, ids)`` for the first problem, else None. Checked before any paid call:
    - feedback has one vote per product (the style search refuses duplicates);
    - feedback names catalogue products with their exact variant (as Picks requires);
    - every retained owned item has access sides (the fit check needs them).
    """
    counts: dict[str, int] = {}
    for vote in data.feedback:
        counts[vote.product_id] = counts.get(vote.product_id, 0) + 1
    if duplicates := sorted(key for key, count in counts.items() if count > 1):
        return "duplicate_feedback", duplicates
    variants = {p.id: p.variant_id for p in catalogue.products}
    if unknown := sorted(
        {f.product_id for f in data.feedback if variants.get(f.product_id) != f.variant_id}
    ):
        return "unknown_feedback_product", unknown
    if missing := sorted(
        item.id
        for item in data.room.owned_items
        if item.mode != "replace" and not data.owned_access_sides.get(item.id)
    ):
        return "owned_item_without_access_sides", missing
    return None


def _cheaper_edit(
    data: PlanRequestData,
    previous: PreviousPlan,
    message: str,
    client: TextGenerator,
    runtime: CatalogueRuntime,
    validation: CatalogueValidation,
    ledger: PlanCostLedger,
    settings: Settings,
    as_of: datetime,
    deadline: float,
) -> PlanningOutcome:
    llm_results: list[LLMResult] = []
    failed_requests = 0
    solve_statuses: list[str] = []

    def done(status: PlanningStatus, reason: str, **values: object) -> PlanningOutcome:
        return PlanningOutcome(
            status,
            reason,
            llm_results=llm_results,
            failed_llm_requests=failed_requests,
            solve_statuses=solve_statuses,
            **values,
        )

    if time.monotonic() >= deadline:
        return done("not_verified", "The cheaper-item search ran out of time.")
    products = {p.id: p for p in runtime.catalogue.products}
    passed = {f.product_id for f in data.feedback if f.vote == "pass"}
    try:
        original = start_plan(data, validation)
        state = turn_state_for(
            data.profile,
            catalogue_terms(data.profile, available=runtime.recommender.catalogue_categories),
            data.room,
            pinned_product_ids=frozenset(
                i.product_id for i in original.items if isinstance(i, CatalogueItem)
            ),
            excluded_product_ids=frozenset(passed),
            owned_item_categories=data.owned_item_categories,
            catalogue_categories=runtime.recommender.catalogue_categories,
        )
    except TurnStateError as exc:
        return done(input_status(exc), exc.reason, rejection=exc.as_result())
    except EditRejected as exc:
        return done(
            exc.status, exc.reason, rejection={"reason": exc.reason, "product_ids": exc.ids}
        )
    if rejection := ToolDispatcher(state).input_rejection():
        return done("user_action_required", str(rejection["reason"]), rejection=rejection)
    source_products = [
        item.product_id
        for item in sorted(
            (i for i in previous.plan.items if isinstance(i, CatalogueItem)),
            key=lambda item: item.priority,
        )
    ]
    try:
        required = required_products_for(state, source_products, runtime.catalogue)
    except ValueError:
        return done(
            "user_action_required",
            "Update the current plan to include all must-have furniture.",
            rejection={
                "reason": "missing_must_have",
                "categories": sorted(state.must_have_categories),
            },
        )
    categories = {
        item.id: products[item.product_id].category
        for item in previous.plan.items
        if isinstance(item, CatalogueItem) and item.product_id in products
    }
    try:
        # The model names the target. Catalogue facts and the solver decide the replacement.
        if time.monotonic() >= deadline:
            return done("not_verified", "The cheaper-item search ran out of time.")
        decision, llm = interpret_edit(
            client.with_ledger(ledger),  # type: ignore[attr-defined]
            message,
            PlanContext(
                categories,
                data.owned_item_categories,
                previous.pinned_item_ids,
                frozenset(categories.values()),
            ),
            deadline=deadline,
        )
        llm_results.append(llm)
    except LLMDeadlineError as exc:
        failed_requests = exc.requests_sent
        return done("not_verified", "The cheaper-item search ran out of time.")
    except LLMSpendLimitError as exc:
        failed_requests = exc.requests_sent
        return done("spend_limit", "PLAN_API_SPEND_LIMIT")
    except (LLMRequestError, LLMUnavailableError) as exc:
        failed_requests = exc.requests_sent
        return done("agent_unavailable", "Could not interpret the cheaper-item edit.")
    except LLMOutputError as exc:
        if exc.result is not None:
            llm_results.append(exc.result)
        return done("agent_unavailable", "Could not interpret the cheaper-item edit.")
    except LLMConfigError:
        return done("agent_unavailable", "Could not interpret the cheaper-item edit.")
    ops = decision.command.operations
    if (
        not decision.accepted
        or len(ops) != 1
        or (ops[0].action, ops[0].change) != ("swap", "cheaper")
    ):
        return done("user_action_required", "Name one item to replace with a cheaper one.")
    target = ops[0].item_id
    if target is None or target not in categories:
        return done("user_action_required", "Choose a catalogue item to replace.")
    named_categories = {
        category
        for category in set(categories.values())
        if re.search(rf"\b{re.escape(category.replace('_', ' '))}\b", message, re.IGNORECASE)
    }
    if len(named_categories) == 1 and categories[target] not in named_categories:
        return done("user_action_required", "Confirm which item to replace.")
    if list(categories.values()).count(categories[target]) > 1 and target not in message.split():
        return done("user_action_required", "Specify which item to replace.")
    if target in previous.pinned_item_ids:
        return done("user_action_required", "Unpin the item before replacing it.")

    try:
        check_product_exclusions(
            state,
            [
                i.product_id
                for i in previous.plan.items
                if isinstance(i, CatalogueItem) and i.id != target
            ],
            runtime.catalogue,
        )
    except ValueError:
        return done(
            "user_action_required",
            "Resolve excluded furniture in the current plan first.",
            rejection={"reason": "retained_product_excluded"},
        )

    source = previous.plan.model_copy(
        update={
            "verification": None,
            "items": [
                item.model_copy(
                    update={
                        "pinned": item.id in previous.pinned_item_ids,
                        "role": "must_have" if item.product_id in required else item.role,
                    }
                )
                if isinstance(item, CatalogueItem)
                else item
                for item in previous.plan.items
            ],
        }
    )
    try:
        context = build_context(
            PlanningInputs(
                data.room,
                original,
                runtime.catalogue,
                validation,
                data.policy,
                data.entrance_id,
                data.user_wish,
                data.owned_access_sides,
            ),
            source,
        )
    except ValueError:
        return done("user_action_required", "Refresh the current plan before replacing an item.")
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        return done("not_verified", "The cheaper-item search ran out of time.")
    exclusions = passed | {
        p.id
        for p in runtime.catalogue.products
        if set(p.style_tags) & state.disliked_attribute_tags
    }
    alternatives = runtime.recommender.cheaper_edit(
        data.room,
        source,
        context,
        AlternativeSearchLimits(
            max_results=1,
            max_products=min(len(products), 500),
            solve=SolveLimits(time_limit_s=remaining, max_candidates=settings.plan_max_candidates),
        ),
        target_item_id=target,
        as_of=as_of,
        bed_access_profile=data.destination.bed_access_profile,
        exclude_product_ids=exclusions,
    )
    solve_statuses.extend(attempt.outcome for attempt in alternatives.attempts)
    if alternatives.alternatives:
        option = alternatives.alternatives[0]
        final_ids = [i.product_id for i in option.result.plan.items if isinstance(i, CatalogueItem)]
        try:
            check_product_exclusions(state, final_ids, runtime.catalogue)
            required_products_for(state, final_ids, runtime.catalogue)
        except ValueError:
            return done(
                "release_check_failed", "The replacement does not meet the current requirements."
            )
        return done(
            "verified",
            "Verified a cheaper replacement.",
            plan=option.result.plan,
            report=option.result.report,
            context=option.context,
        )
    if alternatives.status == "invalid_input":
        return done("user_action_required", "Refresh the current plan before replacing an item.")
    if alternatives.status == "complete":
        return done("not_verified", "No cheaper replacement passed the fit and budget checks.")
    return done("not_verified", "The search did not verify a cheaper replacement.")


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

    ``time_limit_s`` (default ``plan_time_limit_s``) starts here and covers every model and
    embedding call; ``plan_room`` gets only the time left after the style embedding.
    """
    settings = settings or get_settings()
    runtime = runtime or default_catalogue_runtime()
    ledger = ledger or plan_cost_ledger(settings)
    started = time.monotonic()
    # One time budget for the whole request (K6): the style embedding, the agent's search
    # embeddings and plan_room all end by this deadline.
    deadline = started + (settings.plan_time_limit_s if time_limit_s is None else time_limit_s)
    as_of = now()
    previous = data.previous
    cheaper_edit = bool(
        previous and previous.change_request and _CHEAPER_EDIT.search(previous.change_request)
    )

    def finish(outcome: PlanningOutcome, explanation: Explanation | None = None) -> PlanningResult:
        if cheaper_edit:
            outcome.elapsed_s = time.monotonic() - started
            log_planning_outcome(outcome, ledger)
        return PlanningResult(
            outcome, explanation, ledger.accounted_eur, time.monotonic() - started
        )

    if problem := input_problem(data, runtime.catalogue):
        reason, ids = problem
        refused: dict[str, object] = {"reason": reason, "ids": ids}
        return finish(PlanningOutcome("invalid_input", reason, rejection=refused))
    validation = validate_catalogue(
        runtime.catalogue,
        postal_code=data.destination.postal_code,
        as_of=as_of,
        fulfilment_mode=data.destination.fulfilment_mode,
        pickup_store_id=data.destination.pickup_store_id,
        bed_access_profile=data.destination.bed_access_profile,
    )
    if cheaper_edit:
        assert previous is not None and previous.change_request is not None
        limit = settings.plan_edit_time_limit_s if time_limit_s is None else time_limit_s
        outcome = _cheaper_edit(
            data,
            previous,
            previous.change_request,
            client,
            runtime,
            validation,
            ledger,
            settings,
            as_of,
            started + limit,
        )
        return finish(outcome, explain(data.room, outcome))
    try:
        with producer_factory(settings, ledger, deadline=deadline) as producer:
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
            original = start_plan(data, validation)
            state = search.turn_state_for(
                data.profile,
                data.room,
                pinned_product_ids=frozenset(
                    i.product_id for i in original.items if isinstance(i, CatalogueItem)
                ),
                owned_item_categories=data.owned_item_categories,
            )
            earlier = offer_earlier_products(state, data, runtime.catalogue, validation)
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
            )
            outcome = plan_room(
                client,
                ToolDispatcher(state, search=search),
                inputs,
                settings=settings,
                ledger=ledger,
                time_limit_s=deadline - time.monotonic(),
            )
    except TurnStateError as exc:
        return finish(PlanningOutcome(input_status(exc), exc.reason, rejection=exc.as_result()))
    except EditRejected as exc:
        rejection: dict[str, object] = {"reason": exc.reason, "product_ids": exc.ids}
        return finish(PlanningOutcome(exc.status, exc.reason, rejection=rejection))  # type: ignore[arg-type]
    except EmbeddingFailure as exc:
        # Before the agent ran: the style query could not be embedded.
        if exc.code == REQUEST_DEADLINE:
            return finish(PlanningOutcome("agent_incomplete", "time_limit"))
        if exc.code in _SPEND_CODES:
            return finish(PlanningOutcome("spend_limit", _SPEND_CODES[exc.code]))
        return finish(PlanningOutcome("agent_unavailable", f"EmbeddingFailure:{exc.code}"))
    return finish(outcome, explain(data.room, outcome))


def explain(room: Room, outcome: PlanningOutcome) -> Explanation | None:
    """A's code-owned facts for the final solve attempt; None when nothing was solved."""
    if outcome.plan is not None and outcome.context is not None and outcome.recovery is None:
        return render_verification_explanation(room, outcome.plan, outcome.context, outcome.report)
    if outcome.recovery is None or outcome.context is None or not outcome.recovery.attempts:
        return None
    return render_solve_explanation(room, outcome.context, outcome.recovery.attempts[-1].result)
