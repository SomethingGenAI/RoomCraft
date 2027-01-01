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
from roomcraft_schema.alternatives import AlternativeAttempt, AlternativeSearchLimits
from roomcraft_schema.catalogue import BedAccessProfile, CatalogueValidation
from roomcraft_schema.checking import AccessSide, CheckPolicy, VerificationContext
from roomcraft_schema.commerce import FulfilmentMode
from roomcraft_schema.embeddings import EmbeddingSpace, EmbeddingVector
from roomcraft_schema.intake import WishProfile
from roomcraft_schema.media import CatalogueMedia
from roomcraft_schema.planning import PlanPipeline
from roomcraft_solver.explanations import (
    Explanation,
    render_solve_explanation,
    render_verification_explanation,
)
from roomcraft_solver.placement import solve_layout

from .agent_selection import (
    check_product_exclusions,
    must_have_minimum,
    required_products_for,
)
from .agent_tools import ToolDispatcher, TurnState, TurnStateError, turn_state_for
from .ai_only import AiOnlyDispatcher, plan_room_ai_only
from .api_cost import PlanCostLedger
from .catalogue import validate_catalogue
from .catalogue_agent import AgentCatalogueSearch
from .catalogue_edits import (
    SelectionEdit,
    UnclearEdit,
    check_swap_category,
    edit_signal,
    selection_edit,
)
from .catalogue_quotes import resolve_delivery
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
from .llm_tasks import (
    EditDecision,
    LLMOutputError,
    PlanContext,
    TextGenerator,
    bind_request_ledger,
    interpret_edit,
)
from .orchestrator import (
    REQUEST_DEADLINE,
    PlanningInputs,
    PlanningOutcome,
    build_context,
    input_status,
    log_planning_request,
    plan_room,
)

_CHEAPER_EDIT = re.compile(
    r"\b(?:cheaper|less expensive|lower[- ](?:priced?|cost)|more affordable|less costly)\b",
    re.IGNORECASE,
)
_EDIT_CLAUSE = re.compile(r"[.;!?,]|\b(?:but|however|while)\b|\b(?:and )?keep\b", re.IGNORECASE)
_OTHER_EDIT = re.compile(
    r"\b(?:add|remove|move|rotate|pin|unpin|delete|reposition|another|also)\b", re.IGNORECASE
)
_NEGATED_CHEAPER = re.compile(
    r"\b(?:not|never|don't|do not|no|without|avoid|instead of)\b", re.IGNORECASE
)
_KEEP_CLAUSE = re.compile(r"\b(?:and )?keep\b[^.;!?]*", re.IGNORECASE)


def _single_cheaper_request(message: str) -> bool:
    """Conservative shortcut routing, not a general language-intent classifier.

    Additional actions, conjunctions and negation use B's existing agent loop. Explicit
    keep clauses are compatible with one swap; typed interpretation still checks the
    target and operation. Unclear targets remain clarifications in that shortcut.
    """
    if len(_CHEAPER_EDIT.findall(message)) != 1 or _OTHER_EDIT.search(message):
        return False
    swap_text = _KEEP_CLAUSE.sub("", message)
    clauses = [c.strip() for c in _EDIT_CLAUSE.split(swap_text) if c.strip()]
    if len(clauses) != 1 or re.search(r"\b(?:and|or|plus)\b", clauses[0], re.IGNORECASE):
        return False
    match = _CHEAPER_EDIT.search(clauses[0])
    return match is not None and not _NEGATED_CHEAPER.search(clauses[0][: match.start()])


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
    ``policy`` is the check policy the plan is verified against (including clearances).
    ``owned_item_categories`` maps measured retained owned items to a confirmed category;
    ``owned_access_sides`` gives their access sides. Both come from the user, not the model.
    """

    room: Room
    profile: WishProfile
    user_wish: str
    style_text: str
    budget_cents: int
    policy: CheckPolicy
    entrance_id: str | None
    destination: Destination
    plan_id: str = "plan"
    feedback: list[ProductFeedback] = field(default_factory=list)
    owned_item_categories: Mapping[str, str] = field(default_factory=dict)
    owned_access_sides: Mapping[str, list[AccessSide]] = field(default_factory=dict)
    previous: PreviousPlan | None = None
    retained_product_ids: tuple[str, ...] = ()
    pipeline: PlanPipeline = "roomcraft"

    @property
    def movement_reference(self) -> Plan | None:
        """A redesign keeps pins through start_plan, without preferring the other old poses."""
        if self.previous is None:
            return None
        if (
            self.previous.pinned_item_ids
            and not self.previous.change_request
            and not self.retained_product_ids
        ):
            return None
        return self.previous.plan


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
    """Seed retained owned furniture, required catalogue choices and pins.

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
    eligible = {a.product_id: a.snapshot for a in validation.assessments if a.eligible}
    previous = data.previous
    if previous is not None:
        if (previous.plan.room_id, previous.plan.room_revision) != (
            data.room.id,
            data.room.revision,
        ):
            raise EditRejected("invalid_input", "previous_plan_other_room", [])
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
    if gone := sorted(set(data.retained_product_ids) - eligible.keys()):
        raise EditRejected("user_action_required", "retained_product_unavailable", gone)
    pinned_products = {item.product_id for item in items if isinstance(item, CatalogueItem)}
    retained_products = list(dict.fromkeys(data.retained_product_ids))
    for priority, product_id in enumerate(retained_products, start=len(pinned_products) + 1):
        if product_id in pinned_products:
            continue
        if any(item.id == product_id for item in items):
            raise EditRejected("invalid_input", "retained_product_id_conflict", [product_id])
        items.append(
            CatalogueItem(
                id=product_id,
                source="catalogue",
                product_id=product_id,
                snapshot=eligible[product_id],
                role="must_have",
                priority=priority,
                pinned=False,
            )
        )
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


# Conflicts between the current plan and the user's current requirements.
_CURRENT_PLAN_CONFLICTS = frozenset(
    {"missing_must_have", "passed_product_selected", "disliked_attribute_selected"}
)


def input_problem(data: PlanRequestData, catalogue: CatalogueFile) -> tuple[str, list[str]] | None:
    """Request input that would otherwise only fail after paid model or embedding calls.

    Returns ``(reason, ids)`` for the first problem, else None. Checked before any paid call:
    - feedback has one vote per product (the style search refuses duplicates);
    - feedback names catalogue products with their exact variant (as Picks requires);
    - every retained owned item has access sides (the fit check needs them);
    - the AI-only comparison makes first plans, not edits.
    """
    if data.pipeline == "ai_only" and data.previous is not None:
        return "ai_only_first_plan_only", []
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


def _read_edit(
    client: TextGenerator,
    message: str,
    categories: dict[str, str],
    data: PlanRequestData,
    previous: PreviousPlan,
    runtime: CatalogueRuntime,
    deadline: float | None,
) -> tuple[EditDecision, LLMResult] | PlanningOutcome:
    try:
        return interpret_edit(
            client,
            message,
            PlanContext(
                categories,
                data.owned_item_categories,
                previous.pinned_item_ids,
                addable_categories=runtime.recommender.catalogue_categories,
            ),
            deadline=deadline,
        )
    except LLMSpendLimitError as exc:
        return PlanningOutcome(
            "spend_limit", "PLAN_API_SPEND_LIMIT", failed_interpretation_requests=exc.requests_sent
        )
    except LLMDeadlineError as exc:
        return PlanningOutcome(
            "agent_incomplete", "time_limit", failed_interpretation_requests=exc.requests_sent
        )
    except LLMOutputError as exc:
        return PlanningOutcome(
            "agent_incomplete",
            "time_limit"
            if exc.reason == "time_limit"
            else "The item edit was incomplete. Please try again.",
            interpretation_results=[exc.result] if exc.result is not None else [],
        )
    except (LLMConfigError, LLMRequestError, LLMUnavailableError) as exc:
        return PlanningOutcome(
            "agent_unavailable",
            "Could not interpret the item edit.",
            failed_interpretation_requests=getattr(exc, "requests_sent", 0),
        )


def _cheaper_edit(
    data: PlanRequestData,
    previous: PreviousPlan,
    message: str,
    client: TextGenerator,
    runtime: CatalogueRuntime,
    settings: Settings,
    deadline: float | None,
    state: TurnState,
    now: Callable[[], datetime],
    decision: EditDecision | None = None,
) -> PlanningOutcome:
    interpretations: list[LLMResult] = []
    alternative_attempts: list[AlternativeAttempt] = []
    alternative_status: str | None = None

    def done(outcome: PlanningOutcome) -> PlanningOutcome:
        outcome.interpretation_results = interpretations
        outcome.alternative_attempts = alternative_attempts
        outcome.alternative_search_status = alternative_status
        return outcome

    # #51: check the current plan against current must-haves, Passes and dislikes before
    # any paid interpretation. Requirement conflicts are the user's to resolve.
    from .manual_planning import check_manual_plan

    source = previous.plan.model_copy(
        update={
            "verification": None,
            "items": [
                item.model_copy(update={"pinned": item.id in previous.pinned_item_ids})
                if isinstance(item, CatalogueItem)
                else item
                for item in previous.plan.items
            ],
        }
    )
    current = check_manual_plan(data, source, runtime, now=now)
    if not current.outcome.released:
        outcome = current.outcome
        if outcome.status == "selection_rejected" and outcome.reason in _CURRENT_PLAN_CONFLICTS:
            outcome.status = "user_action_required"
        return done(outcome)

    products = {p.id: p for p in runtime.catalogue.products}
    categories = {
        item.id: products[item.product_id].category
        for item in previous.plan.items
        if isinstance(item, CatalogueItem) and item.product_id in products
    }
    if decision is None:
        parsed = _read_edit(client, message, categories, data, previous, runtime, deadline)
        if isinstance(parsed, PlanningOutcome):
            return parsed
        decision, interpretation = parsed
        interpretations.append(interpretation)
    ops = decision.command.operations
    if (
        not decision.accepted
        or len(ops) != 1
        or (ops[0].action, ops[0].change) != ("swap", "cheaper")
    ):
        return done(
            PlanningOutcome("user_action_required", "Name one item to replace with a cheaper one.")
        )
    target = ops[0].item_id
    if target is None or target not in categories:
        return done(PlanningOutcome("user_action_required", "Choose a catalogue item to replace."))
    cheaper_clauses = [
        clause for clause in _EDIT_CLAUSE.split(message) if _CHEAPER_EDIT.search(clause)
    ]
    try:
        for clause in cheaper_clauses:
            check_swap_category(
                clause, categories[target], {p.category for p in products.values() if p.category}
            )
    except UnclearEdit as exc:
        return done(PlanningOutcome("user_action_required", str(exc)))
    named_categories = {
        category
        for category in set(categories.values())
        if any(
            re.search(rf"\b{re.escape(category.replace('_', ' '))}\b", clause, re.IGNORECASE)
            for clause in cheaper_clauses
        )
    }
    named_items = {
        item_id
        for item_id in categories
        if any(
            re.search(rf"(?<!\w){re.escape(item_id)}(?!\w)", clause) for clause in cheaper_clauses
        )
    }
    if len(named_categories) > 1 or len(named_items) > 1:
        return done(
            PlanningOutcome("user_action_required", "Name one item to replace with a cheaper one.")
        )
    if named_items and target not in named_items:
        return done(PlanningOutcome("user_action_required", "Confirm which item to replace."))
    if len(named_categories) == 1 and categories[target] not in named_categories:
        return done(PlanningOutcome("user_action_required", "Confirm which item to replace."))
    if list(categories.values()).count(categories[target]) > 1 and target not in named_items:
        return done(PlanningOutcome("user_action_required", "Specify which item to replace."))
    if target in previous.pinned_item_ids:
        return done(PlanningOutcome("user_action_required", "Unpin the item before replacing it."))

    assert current.outcome.plan is not None and current.outcome.context is not None
    trusted = current.outcome.plan
    old_items = {item.id: item for item in source.items}
    if any(
        isinstance(item, CatalogueItem) and item.snapshot != old_items[item.id].snapshot
        for item in trusted.items
    ):
        return done(
            PlanningOutcome(
                "user_action_required", "Refresh the current plan before replacing an item."
            )
        )
    item_ids = {item.id for item in trusted.items}
    targets = (
        item_ids
        | {opening.id for opening in data.room.openings}
        | {obstacle.id for obstacle in data.room.obstacles}
    )
    if any(
        preference.item not in item_ids
        or (preference.target is not None and preference.target not in targets)
        for preference in source.preferences
    ):
        return done(
            PlanningOutcome(
                "user_action_required",
                "Refresh the current layout preferences before replacing an item.",
            )
        )
    # Like prior poses, these are bounded user-supplied soft preferences, never
    # verification authority. The alternatives path rechecks and solves this plan.
    trusted.preferences = [preference.model_copy(deep=True) for preference in source.preferences]
    trusted.verification = None
    source, context = trusted, current.outcome.context
    passed = {f.product_id for f in data.feedback if f.vote == "pass"}
    excluded = passed | {
        product.id
        for product in runtime.catalogue.products
        if set(product.style_tags) & state.disliked_attribute_tags
    }
    if not passed.isdisjoint(context.pinned_product_ids.values()):
        return done(
            PlanningOutcome("user_action_required", "Unpin the furniture you passed on first.")
        )
    remaining = deadline - time.monotonic() if deadline is not None else None
    if remaining is not None and remaining <= 0:
        return done(PlanningOutcome("not_verified", "The cheaper-item search ran out of time."))
    alternatives = runtime.recommender.cheaper_edit(
        data.room,
        source,
        context,
        AlternativeSearchLimits(
            max_results=1,
            max_products=min(len(products), 500),
            solve=SolveLimits(
                time_limit_s=remaining,
                search_time_limit_s=settings.plan_solver_search_time_limit_s,
                max_candidates=settings.plan_max_candidates,
            ),
        ),
        target_item_id=target,
        as_of=now(),
        bed_access_profile=data.destination.bed_access_profile,
        exclude_product_ids=excluded,
    )
    alternative_attempts = alternatives.attempts
    alternative_status = alternatives.status
    if alternatives.alternatives:
        option = alternatives.alternatives[0]
        # #51: the released swap must still meet the current exclusions and must-haves.
        final_ids = [i.product_id for i in option.result.plan.items if isinstance(i, CatalogueItem)]
        try:
            check_product_exclusions(state, final_ids, runtime.catalogue)
            required_products_for(state, final_ids, runtime.catalogue)
        except ValueError:
            return done(
                PlanningOutcome(
                    "release_check_failed",
                    "The replacement does not meet the current requirements.",
                )
            )
        return done(
            PlanningOutcome(
                "verified",
                "Verified a cheaper replacement.",
                plan=option.result.plan,
                report=option.result.report,
                context=option.context,
            )
        )
    if alternatives.status == "invalid_input":
        return done(
            PlanningOutcome(
                "user_action_required", "Refresh the current plan before replacing an item."
            )
        )
    if alternatives.status == "complete":
        return done(
            PlanningOutcome(
                "not_verified", "No cheaper replacement passed the fit and budget checks."
            )
        )
    return done(PlanningOutcome("not_verified", "The search did not verify a cheaper replacement."))


def _solve_owned_only(
    data: PlanRequestData,
    original: Plan,
    state: TurnState,
    runtime: CatalogueRuntime,
    validation: CatalogueValidation,
    settings: Settings,
    deadline: float | None,
    now: Callable[[], datetime],
) -> PlanningOutcome:
    from .manual_planning import check_manual_plan

    try:
        required_products_for(state, [], runtime.catalogue)
    except ValueError:
        return PlanningOutcome("user_action_required", "The removal would leave a must-have unmet.")
    inputs = PlanningInputs(
        data.room,
        original,
        runtime.catalogue,
        validation,
        data.policy,
        data.entrance_id,
        data.user_wish,
        owned_access_sides=data.owned_access_sides,
        owned_item_categories=data.owned_item_categories,
    )
    context = build_context(inputs, original)
    remaining = deadline - time.monotonic() if deadline is not None else None
    if remaining is not None and remaining <= 0:
        return PlanningOutcome("agent_incomplete", "time_limit")
    solved = solve_layout(
        data.room,
        original,
        context,
        SolveLimits(
            time_limit_s=remaining,
            search_time_limit_s=settings.plan_solver_search_time_limit_s,
            max_candidates=settings.plan_max_candidates,
        ),
    )
    if solved.status != "verified" or solved.plan is None:
        return PlanningOutcome("not_verified", "The remaining layout could not be verified.")
    return check_manual_plan(data, solved.plan, runtime, now=now).outcome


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

    ``client`` must offer ``with_ledger`` (``LLMClient`` does): every agent call and every
    style embedding of this request is charged to one ledger.

    ``time_limit_s`` (default ``plan_time_limit_s``) starts here and covers every model and
    embedding call; ``plan_room`` gets only the time left after the style embedding.
    """
    settings = settings or get_settings()
    runtime = runtime or default_catalogue_runtime()
    ledger = ledger or plan_cost_ledger(settings)
    started = time.monotonic()
    # A full redesign carries the previous plan only to enforce pins. It still
    # selects a whole room. Use the same distinction as the movement objective.
    default_limit = (
        settings.plan_edit_time_limit_s
        if data.movement_reference is not None
        else settings.plan_time_limit_s
    )
    limit = default_limit if time_limit_s is None else time_limit_s
    deadline = None if settings.preview_disable_time_limits else started + limit
    as_of = now()

    edit: SelectionEdit | None = None
    interpretation: LLMResult | None = None
    # A failed optional interpretation before falling back to the planner; its calls still count.
    skipped: PlanningOutcome | None = None

    def finish(outcome: PlanningOutcome, explanation: Explanation | None = None) -> PlanningResult:
        if interpretation is not None:
            outcome.interpretation_results.append(interpretation)
        if skipped is not None:
            outcome.interpretation_results[:0] = skipped.interpretation_results
            outcome.failed_interpretation_requests += skipped.failed_interpretation_requests
        # A plan verified after the deadline is still verified; only the edit itself is checked.
        if edit is not None and outcome.released:
            ids = [i.product_id for i in outcome.plan.items if isinstance(i, CatalogueItem)]
            if not edit.matches(ids):
                outcome.status = "not_verified"
                outcome.reason = "The verified plan did not apply the requested edit."
                outcome.plan = outcome.report = outcome.context = None
                explanation = None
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
                explanation = None
        elapsed = time.monotonic() - started
        # One authoritative record after the final release reassessment, including
        # preflight/embedding time. Standalone plan_room retains its default logging.
        outcome.elapsed_s = elapsed
        log_planning_request(outcome, ledger)
        return PlanningResult(outcome, explanation, ledger.accounted_eur, elapsed)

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
        include_catalogue_use_clearance=data.policy.include_catalogue_use_clearance,
    )
    try:
        original = start_plan(data, validation)
        state = turn_state_for(
            data.profile,
            catalogue_terms(data.profile, available=runtime.recommender.catalogue_categories),
            data.room,
            pinned_product_ids=frozenset(
                i.product_id for i in original.items if isinstance(i, CatalogueItem) and i.pinned
            ),
            excluded_product_ids=frozenset(v.product_id for v in data.feedback if v.vote == "pass"),
            owned_item_categories=data.owned_item_categories,
            catalogue_categories=runtime.recommender.catalogue_categories,
        )
        state.retained_product_ids = frozenset(data.retained_product_ids)
        for product in runtime.catalogue.products:
            if product.id in state.retained_product_ids:
                state.seen_product_ids.add(product.id)
                state.product_categories[product.id] = str(product.category)
                state.product_style_tags[product.id] = frozenset(product.style_tags)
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
        # Intake has already established the requirements. After input checks,
        # reject only proven shortfalls before planning, embeddings or search.
        minimum, priced = must_have_minimum(state, original, runtime.catalogue, validation)
        if data.budget_cents < minimum:
            reason = "budget_below_must_have_minimum"
            return finish(
                PlanningOutcome(
                    "user_action_required",
                    reason,
                    rejection={
                        "reason": reason,
                        "categories": priced,
                        "minimum_cents": minimum,
                        "recovery": "raise_budget_or_remove_must_have",
                    },
                )
            )
        if deadline is not None and time.monotonic() >= deadline:
            return finish(PlanningOutcome("agent_incomplete", "time_limit"))
        try:
            bound_client = bind_request_ledger(client, ledger)
        except LLMConfigError:
            return finish(
                PlanningOutcome("agent_unavailable", "planning_ledger_binding_unavailable")
            )
        previous = data.previous
        if (
            previous is not None
            and previous.change_request
            and _single_cheaper_request(previous.change_request)
        ):
            outcome = _cheaper_edit(
                data,
                previous,
                previous.change_request,
                bound_client,
                runtime,
                settings,
                deadline,
                state,
                now,
            )
            return finish(outcome, explain(data.room, outcome))
        if previous is not None and previous.change_request:
            categories = {p.id: p.category for p in runtime.catalogue.products if p.category}
            by_item = {
                i.id: categories[i.product_id]
                for i in previous.plan.items
                if isinstance(i, CatalogueItem) and i.product_id in categories
            }
            signal = edit_signal(
                previous.change_request,
                set(by_item.values()) | set(data.owned_item_categories.values()),
                set(runtime.recommender.catalogue_categories),
            )
            # Layout/taste edits go straight to the planner: no interpreter call to pay for or fail.
            parsed = (
                _read_edit(
                    bound_client,
                    previous.change_request,
                    by_item,
                    data,
                    previous,
                    runtime,
                    deadline,
                )
                if signal != "none"
                else None
            )
            decision = None
            if isinstance(parsed, PlanningOutcome):
                # An explicit selection change must never become an unchecked replan.
                if (
                    signal == "strong"
                    or parsed.status == "spend_limit"
                    or parsed.reason == "time_limit"
                ):
                    return finish(parsed)
                skipped = parsed
            elif parsed is not None:
                decision, interpretation = parsed
            if decision is not None and (decision.command.operations or signal == "strong"):
                disliked = {
                    p.id
                    for p in runtime.catalogue.products
                    if set(p.style_tags) & state.disliked_attribute_tags
                }
                try:
                    edit = selection_edit(
                        decision,
                        previous.change_request,
                        previous.plan,
                        previous.pinned_item_ids,
                        runtime.catalogue,
                        validation,
                        state.excluded_product_ids | disliked,
                    )
                except UnclearEdit as exc:
                    return finish(PlanningOutcome("user_action_required", str(exc)))
                ops = decision.command.operations
                if (
                    len(ops) == 1
                    and ops[0].action == "swap"
                    and ops[0].change == "cheaper"
                    and not re.search(
                        r"\b(move|position|place|rotate|near|face|layout)\b",
                        previous.change_request,
                        re.I,
                    )
                ):
                    outcome = _cheaper_edit(
                        data,
                        previous,
                        previous.change_request,
                        bound_client,
                        runtime,
                        settings,
                        deadline,
                        state,
                        now,
                        decision,
                    )
                    return finish(outcome, explain(data.room, outcome))
                allowed = edit.retained.union(*edit.choices)
                if not allowed:
                    # No catalogue products remain for the agent to propose.
                    outcome = _solve_owned_only(
                        data, original, state, runtime, validation, settings, deadline, now
                    )
                    return finish(outcome, explain(data.room, outcome))
                excluded = state.excluded_product_ids | (categories.keys() - allowed)
                # The catalogue query accepts at most 500 exclusions. The proposal and
                # final checks enforce the exact same edit for larger catalogues too.
                if len(excluded) <= 500:
                    state.excluded_product_ids = frozenset(excluded)
        earlier = offer_earlier_products(state, data, runtime.catalogue, validation)
        # Existing SKUs are already offered above. Reserve search hits for new
        # candidates when an edit asks for another piece from the same category.
        search_exclusions = []
        if edit is not None and len(state.excluded_product_ids | edit.retained) <= 500:
            search_exclusions = sorted(edit.retained)
        if deadline is not None and time.monotonic() >= deadline:
            return finish(PlanningOutcome("agent_incomplete", "time_limit"))
        # #57: every factory receives the request deadline; the live producer also gets
        # the catalogue's exact embedding space.
        producer_context = (
            gemini_producer(
                settings, ledger, space=runtime.recommender.embedding_space, deadline=deadline
            )
            if producer_factory is gemini_producer
            else producer_factory(settings, ledger, deadline=deadline)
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
                    exclude_product_ids=search_exclusions,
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
                substitution_deadline_scope=(
                    producer.deadline_scope
                    if isinstance(producer, GeminiEmbeddingProducer)
                    else None
                ),
                owned_access_sides=data.owned_access_sides,
                owned_item_categories=data.owned_item_categories,
                earlier_products=earlier,
                current_validation=lambda: validate_catalogue(
                    runtime.catalogue,
                    postal_code=data.destination.postal_code,
                    as_of=now(),
                    fulfilment_mode=data.destination.fulfilment_mode,
                    pickup_store_id=data.destination.pickup_store_id,
                    bed_access_profile=data.destination.bed_access_profile,
                    include_catalogue_use_clearance=data.policy.include_catalogue_use_clearance,
                ),
                previous_plan=data.movement_reference,
            )
            if data.pipeline == "ai_only":
                outcome = plan_room_ai_only(
                    bound_client,
                    AiOnlyDispatcher(
                        state,
                        search=search,
                        validation=validation,
                        movable_owned_ids=frozenset(
                            i.id for i in inputs.room.owned_items if i.mode == "place_anywhere"
                        ),
                    ),
                    inputs,
                    settings=settings,
                    deadline=deadline,
                )
            else:
                outcome = plan_room(
                    bound_client,
                    ToolDispatcher(
                        state, search=search, selection_check=edit.matches if edit else None
                    ),
                    inputs,
                    settings=settings,
                    ledger=ledger,
                    time_limit_s=(
                        max(0, deadline - time.monotonic()) if deadline is not None else None
                    ),
                    ledger_bound=True,
                    log_request=False,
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
        if exc.code == "DEADLINE" and deadline is not None and time.monotonic() >= deadline:
            return finish(PlanningOutcome("agent_incomplete", "time_limit"))
        return finish(PlanningOutcome("agent_unavailable", f"EmbeddingFailure:{exc.code}"))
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
        include_catalogue_use_clearance=data.policy.include_catalogue_use_clearance,
    )
    eligible = {a.product_id: a.snapshot for a in validation.assessments if a.eligible}
    selected = [item for item in plan.items if isinstance(item, CatalogueItem)]
    selected_products = {item.product_id for item in selected}
    if missing := sorted(set(data.retained_product_ids) - selected_products):
        raise EditRejected("release_check_failed", "retained_product_missing", missing)
    unavailable = sorted(selected_products - eligible.keys())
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
    plan = outcome.plan if outcome.released else outcome.unverified_plan
    if plan is not None and outcome.context is not None:
        return render_verification_explanation(room, plan, outcome.context, outcome.report)
    if outcome.recovery is None or outcome.context is None or not outcome.recovery.attempts:
        return None
    final = outcome.recovery.attempts[-1].result
    if final.status == "verified" and not outcome.released:
        # Fit may pass before a later source/delivery/release check rejects the result.
        return None
    return render_solve_explanation(room, outcome.context, final)
