"""Planning orchestrator: agent proposal -> trusted selection -> solve/verify -> release.

This is the code path AGENTS.md describes. The agent proposes products and soft preferences;
everything after that is code:

1. One agent round (``run_agent_round``) with the four whitelisted tools.
2. ``selection_from_agent`` turns the accepted proposal into an unverified ``Plan`` using only
   trusted catalogue snapshots, and keeps the budget, owned items, must-haves and pins.
3. ``build_context`` assembles the ``VerificationContext`` from trusted input only: the user's
   budget, the validated catalogue, the check policy, pins from the previous verified plan.
4. ``solve_with_recovery`` (solver, Subgroup A) places and verifies the selection. On a proven
   infeasible result it first drops the lowest-priority optional item, then asks this module's
   substitution adapter, which runs one more agent round with the structured feedback. It
   stops after three revision rounds and never relaxes constraints or the budget.
5. Release check: the final plan is verified again against a context with delivery rebuilt for
   that exact basket, and the solver's report must be current for it. Anything else releases
   no plan.

Running the solver and the checks is not an agent tool, so the model cannot skip them.
A pinned product that the user also passed on stops planning with ``user_action_required``
and the safe ``TurnStateError`` result; only the user can unpin or undo the Pass.
Limits come from settings (``PLAN_TIME_LIMIT_S``, ``PLAN_MAX_CANDIDATES``, agent limits).
API spend: the caller passes one ``PlanCostLedger`` for the request (and gives the same ledger
to the embedding producer); every agent model attempt reserves from it first. When it refuses,
planning stops with ``spend_limit`` and releases no plan. A style-search embedding that fails
(``EmbeddingFailure``) ends planning too: a spend-limit code gives ``spend_limit``, any other
code ``agent_unavailable`` with the code in the reason. It is never read as an empty catalogue.
Each request logs timing, revision rounds, who resolved each rejection (rule or agent), tool
rejection reasons and token usage (K2, K6). No wish text or other personal data is logged.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable, Mapping
from contextlib import AbstractContextManager, nullcontext
from dataclasses import dataclass, field, replace

from roomcraft_schema import (
    CatalogueFile,
    CatalogueItem,
    ItemPlacement,
    OwnedRef,
    Plan,
    Room,
    SolveLimits,
)
from roomcraft_schema.alternatives import AlternativeAttempt
from roomcraft_schema.catalogue import CatalogueValidation
from roomcraft_schema.checking import AccessSide, CheckPolicy, CheckReport, VerificationContext
from roomcraft_schema.commerce import PurchaseIdentity
from roomcraft_schema.planning import PlanStatus
from roomcraft_schema.solving import RecoveryFeedback, RecoveryResult
from roomcraft_solver.checker import report_is_current, verify_plan
from roomcraft_solver.recovery import MAX_REVISION_ROUNDS, solve_with_recovery

from .agent_loop import AgentRoundResult, run_agent_round
from .agent_selection import selection_from_agent
from .agent_tools import ToolDispatcher, TurnState, TurnStateError, _serves
from .api_cost import PlanCostLedger
from .catalogue_quotes import resolve_delivery
from .config import Settings, get_settings
from .embedding_provider import EmbeddingFailure
from .layout_review import review_verified_layout
from .llm_client import (
    LLMConfigError,
    LLMRequestError,
    LLMResult,
    LLMSpendLimitError,
    LLMUnavailableError,
)
from .llm_tasks import TextGenerator, format_eur
from .prompts import load_prompt

logger = logging.getLogger(__name__)

_LLM_ERRORS = (LLMConfigError, LLMRequestError, LLMUnavailableError)

# EmbeddingFailure codes that mean an API spend allowance is used up: the request's shared
# ledger, or the embedding producer's own ceiling.
_EMBEDDING_SPEND_REASONS = {
    "PLAN_API_SPEND_LIMIT": "PLAN_API_SPEND_LIMIT",
    "SPEND_LIMIT": "EMBEDDING_SPEND_LIMIT",
}

# Defined once in the shared schema (PlanResponse.status).
PlanningStatus = PlanStatus


@dataclass(frozen=True)
class PlanningInputs:
    """Trusted input for one planning request. Built by backend code, never by the model.

    ``original`` carries the user's budget, room identity, catalogue snapshot, owned references
    and, after an earlier verified plan, its pinned items and their placements.
    ``validation`` must be the catalogue validated now for the user's destination.
    ``owned_access_sides`` and ``owned_item_categories`` carry the user's selections in Plan.
    """

    room: Room
    original: Plan
    catalogue: CatalogueFile
    validation: CatalogueValidation
    policy: CheckPolicy
    entrance_id: str | None
    user_wish: str
    owned_access_sides: Mapping[str, list[AccessSide]] = field(default_factory=dict)
    # Edits: earlier unpinned products the agent may keep without searching (prompt data only).
    earlier_products: list[dict[str, object]] = field(default_factory=list)
    # Application-owned source reassessment; offline callers may retain a fixed dev instant.
    current_validation: Callable[[], CatalogueValidation] | None = None
    # User-supplied prior poses are advisory; no earlier facts or verification are trusted.
    previous_plan: Plan | None = None
    # Trusted provider scope; offline fixed-vector callers need not supply it.
    substitution_deadline_scope: Callable[[float], AbstractContextManager[None]] | None = None
    owned_item_categories: Mapping[str, str] = field(default_factory=dict)


@dataclass
class PlanningOutcome:
    status: PlanningStatus
    reason: str
    plan: Plan | None = None  # set only when status == "verified"
    unverified_plan: Plan | None = None  # ai_only pipeline only: the layout that failed
    report: CheckReport | None = None
    context: VerificationContext | None = None
    recovery: RecoveryResult | None = None
    agent_rounds: list[AgentRoundResult] = field(default_factory=list)
    elapsed_s: float = 0.0
    # Safe structured rejection (reason, IDs, recovery) for the caller; never raw user text.
    rejection: dict[str, object] | None = None
    # Actual non-agent work; JSON interpretation and code alternatives are not agent rounds.
    interpretation_results: list[LLMResult] = field(default_factory=list)
    failed_interpretation_requests: int = 0
    alternative_attempts: list[AlternativeAttempt] = field(default_factory=list)
    alternative_search_status: str | None = None
    reviewed_design_rationale: str | None = None

    @property
    def released(self) -> bool:
        return self.status == "verified" and self.plan is not None


def build_context(inputs: PlanningInputs, selection: Plan) -> VerificationContext:
    """Verification context from trusted input only. Raises ValueError on inconsistent input.

    Access sides are listed for every eligible product (keyed by product ID, the item ID that
    ``selection_from_agent`` gives new items), so an agent substitution during recovery is
    checked against the same context. Required items are the selection's must-haves.
    """
    eligible = {a.product_id: a for a in inputs.validation.assessments if a.eligible}
    products = {key: a.snapshot for key, a in eligible.items()}
    access: dict[str, list[AccessSide]] = {key: list(a.access_sides) for key, a in eligible.items()}
    pinned_placements = []
    pinned_product_ids: dict[str, str] = {}
    pinned_assemblies: dict[str, list[PurchaseIdentity]] = {}
    placements = {p.item: p for p in inputs.original.placements}
    for item in selection.items:
        if isinstance(item, OwnedRef):
            sides = inputs.owned_access_sides.get(item.id)
            if not sides:
                raise ValueError(f"owned item {item.id} has no access sides")
            access[item.id] = list(sides)
            continue
        assessment = eligible.get(item.product_id)
        if assessment is None:
            raise ValueError(f"item {item.id} is not currently eligible")
        access[item.id] = list(assessment.access_sides)
        if item.pinned:
            placement = placements.get(item.id)
            if placement is None:
                raise ValueError(f"pinned item {item.id} has no verified position")
            pinned_placements.append(placement)
            pinned_product_ids[item.id] = item.product_id
            if item.snapshot.purchase_lines:
                pinned_assemblies[item.id] = [
                    PurchaseIdentity(product_id=line.product_id, quantity=line.quantity)
                    for line in item.snapshot.purchase_lines
                ]
    return VerificationContext(
        policy=inputs.policy,
        budget_cents=inputs.original.budget_cents,
        catalogue_snapshot=inputs.validation.snapshot_id,
        products=products,
        delivery=resolve_delivery(selection, inputs.validation),
        required_item_ids=[
            i.id for i in selection.items if isinstance(i, CatalogueItem) and i.role == "must_have"
        ],
        pinned_placements=pinned_placements,
        pinned_product_ids=pinned_product_ids,
        pinned_assemblies=pinned_assemblies,
        access_sides=access,
        entrance_id=inputs.entrance_id,
    )


def _room_summary(inputs: PlanningInputs, *, include_geometry: bool) -> dict[str, object]:
    """Provide reference geometry for design preferences in the designer prompt."""
    room = inputs.room
    owned_items: list[dict[str, object]] = []
    for item in room.owned_items:
        if item.mode == "replace":
            continue
        entry: dict[str, object] = {"id": item.id, "label": item.label, "mode": item.mode}
        if include_geometry:
            entry.update(w_cm=item.w_cm, d_cm=item.d_cm, height_cm=item.height_cm)
            if item.placement is not None:
                entry["placement"] = item.placement.model_dump(mode="json")
            if category := inputs.owned_item_categories.get(item.id):
                entry["category"] = category
            if sides := inputs.owned_access_sides.get(item.id):
                entry["access_sides"] = sides
        owned_items.append(entry)

    summary: dict[str, object] = {
        "openings": [{"id": opening.id, "kind": opening.kind} for opening in room.openings],
        "obstacles": [{"id": obstacle.id, "kind": obstacle.kind} for obstacle in room.obstacles],
        "owned_items": owned_items,
    }
    if include_geometry:
        summary.update(
            outline=[point.model_dump(mode="json") for point in room.outline],
            ceiling_height_cm=room.ceiling_height_cm,
            entrance_id=inputs.entrance_id,
            openings=[opening.model_dump(mode="json") for opening in room.openings],
            obstacles=[
                obstacle.model_dump(mode="json", exclude={"label"}) for obstacle in room.obstacles
            ],
            keep_free_zones=[
                zone.model_dump(mode="json", exclude_none=True) for zone in room.keep_free_zones
            ],
        )
    return summary


def _requirements(state: TurnState, catalogue: CatalogueFile) -> dict[str, object]:
    """Code-known facts the agent needs to search well: which catalogue categories cover each
    must-have and which categories exist at all. Intake mapping, not model output."""
    retained_categories = {state.product_categories[key] for key in state.retained_product_ids}
    covered_categories = state.owned_categories | retained_categories
    requirements: dict[str, object] = {
        "must_have": {
            must: sorted(_serves(must))
            for must in sorted(state.must_have_categories - state.unsupported_must_have_categories)
            if not covered_categories & set(_serves(must))
        },
        "catalogue_categories": sorted({p.category for p in catalogue.products}),
    }
    if state.retained_product_ids:
        requirements["retained_product_ids"] = sorted(state.retained_product_ids)
    return requirements


def _selection_state(plan: Plan) -> list[dict[str, object]]:
    return [
        {"item": i.id, "product_id": i.product_id, "role": i.role, "pinned": i.pinned}
        if isinstance(i, CatalogueItem)
        else {"item": i.id, "owned_item_id": i.owned_item_id, "role": "owned"}
        for i in plan.items
    ]


def previous_placements(inputs: PlanningInputs, selection: Plan) -> list[ItemPlacement]:
    """Match prior poses by retained source identity; never transfer them to a swap."""
    previous = inputs.previous_plan
    if previous is None or (previous.room_id, previous.room_revision) != (
        inputs.room.id,
        inputs.room.revision,
    ):
        return []

    def identity(item: CatalogueItem | OwnedRef) -> tuple[str, str]:
        return (
            item.source,
            item.product_id if isinstance(item, CatalogueItem) else item.owned_item_id,
        )

    prior: dict[tuple[str, str], list[str]] = {}
    for item in previous.items:
        prior.setdefault(identity(item), []).append(item.id)
    poses = {p.item: p for p in previous.placements}
    result = []
    for item in selection.items:
        matches = prior.get(identity(item), [])
        if len(matches) == 1 and matches[0] in poses:
            result.append(poses[matches[0]].model_copy(update={"item": item.id}, deep=True))
    return result


def _feedback_for_agent(feedback: RecoveryFeedback) -> dict[str, object]:
    """Structured solver facts for the agent: codes and item IDs only, no measured values."""
    return {
        "violations": [{"code": v.code, "items": list(v.items)} for v in feedback.violations],
        "protected_item_ids": list(feedback.protected_item_ids),
        "removable_item_ids": list(feedback.removable_item_ids),
    }


class _Planner:
    def __init__(
        self,
        client: TextGenerator,
        dispatcher: ToolDispatcher,
        inputs: PlanningInputs,
        settings: Settings,
    ) -> None:
        self.client = client
        self.dispatcher = dispatcher
        self.inputs = inputs
        self.settings = settings
        self.rounds: list[AgentRoundResult] = []
        self.spend_limited = False
        self.spend_reason = "PLAN_API_SPEND_LIMIT"
        # time.monotonic() after which no agent model call starts (the request's time budget)
        self.deadline: float | None = None
        # Set when a substitution round failed for a reason that is not "nothing fits", so
        # plan_room reports the real cause instead of not_verified.
        self.llm_error: str | None = None
        self.input_error: TurnStateError | None = None

    def validation(self) -> CatalogueValidation:
        """Reassess the immutable request snapshot before constructing solver input."""
        current = (
            self.inputs.current_validation()
            if self.inputs.current_validation is not None
            else self.inputs.validation
        )
        if current.snapshot_id != self.inputs.validation.snapshot_id:
            raise ValueError("catalogue snapshot changed during planning")
        return current

    def agent_round(
        self, plan: Plan, revision_round: int, feedback: dict[str, object] | None
    ) -> Plan | None:
        """One agent round; returns the trusted selection, or None if it is incomplete."""
        state = self.dispatcher.state
        state.selection = None
        state.preferences = None
        if feedback is not None:
            codes = {str(v["code"]) for v in feedback["violations"]}  # type: ignore[union-attr]
            state.violation_codes = frozenset(codes)
        prompt = load_prompt("agent_system", self.settings.agent_prompt_version)
        values: dict[str, object] = {
            "room": _room_summary(self.inputs, include_geometry=prompt.version == 7),
            "selection_state": _selection_state(plan) + self.inputs.earlier_products,
            "budget": format_eur(self.inputs.original.budget_cents),
            "user_wish": self.inputs.user_wish,
            "solver_feedback": feedback,
            "revision_round": revision_round,
            "max_revision_rounds": MAX_REVISION_ROUNDS,
            "requirements": _requirements(state, self.inputs.catalogue),
        }
        # Each prompt version declares the values it uses; older versions ignore newer ones.
        system = prompt.render(
            **{key: value for key, value in values.items() if key in prompt.placeholders}  # type: ignore[arg-type]
        )
        result = run_agent_round(
            self.client,
            self.dispatcher,
            system,
            prompt_id=prompt.id,
            settings=self.settings,
            deadline=self.deadline,
        )
        self.rounds.append(result)
        if not result.complete:
            return None
        budget_retry_slots: frozenset[str] = frozenset()
        if feedback and "OVER_BUDGET" in state.violation_codes:
            original_ids = {item.id for item in self.inputs.original.items}
            budget_retry_slots = frozenset(
                item.id
                for item in plan.items
                if isinstance(item, CatalogueItem)
                and item.role == "must_have"
                and item.id not in original_ids
                and not item.pinned
            )
        return selection_from_agent(
            state,
            plan,
            self.inputs.catalogue,
            self.validation(),
            budget_retry_slots=budget_retry_slots,
        )

    def substitute(self, selection: Plan, feedback: RecoveryFeedback) -> Plan | None:
        """Recovery adapter: the agent proposes a substitute; the solver decides again.

        Returns None (recovery stops with ``needs_substitution``) when the agent does not
        finish or code rejects its proposal. Late answers are discarded by the solver. A
        conflicting user input or an unreachable model is remembered, so plan_room reports
        it instead of "no plan fits".
        """
        previous_deadline = self.deadline
        if feedback.remaining_time_s is not None:
            adapter_deadline = time.monotonic() + feedback.remaining_time_s
            self.deadline = (
                adapter_deadline
                if previous_deadline is None
                else min(previous_deadline, adapter_deadline)
            )
        try:
            scope = (
                self.inputs.substitution_deadline_scope(self.deadline)
                if self.inputs.substitution_deadline_scope is not None and self.deadline is not None
                else nullcontext()
            )
            with scope:
                return self.agent_round(
                    selection, feedback.revision_round + 1, _feedback_for_agent(feedback)
                )
        except TurnStateError as exc:
            logger.info("planning_substitution_input_rejected reason=%s", exc.reason)
            self.input_error = exc
            return None
        except ValueError as exc:
            logger.info("planning_substitution_rejected reason=%s", exc)
            return None
        except LLMSpendLimitError:
            self.spend_limited = True
            return None
        except EmbeddingFailure as exc:
            if exc.code == REQUEST_DEADLINE:
                # The request's time budget is used up; recovery ends on its own time limit.
                logger.info("planning_substitution_time_limit")
                return None
            if not self.embedding_spend_limit(exc):
                logger.warning("planning_substitution_unavailable error=%s", _reason(exc))
                self.llm_error = _reason(exc)
            return None
        except _LLM_ERRORS as exc:
            logger.warning("planning_substitution_unavailable error=%s", type(exc).__name__)
            self.llm_error = type(exc).__name__
            return None
        finally:
            self.deadline = previous_deadline

    def embedding_spend_limit(self, exc: EmbeddingFailure) -> bool:
        """Record a spend-limit embedding failure; False for any other failure code."""
        if exc.code not in _EMBEDDING_SPEND_REASONS:
            return False
        self.spend_limited = True
        self.spend_reason = _EMBEDDING_SPEND_REASONS[exc.code]
        return True


REQUEST_DEADLINE = "REQUEST_DEADLINE"  # EmbeddingFailure code: the request's time budget ran out


def _reason(exc: EmbeddingFailure) -> str:
    return f"EmbeddingFailure:{exc.code}"


def plan_room(
    client: TextGenerator,
    dispatcher: ToolDispatcher,
    inputs: PlanningInputs,
    *,
    settings: Settings | None = None,
    ledger: PlanCostLedger | None = None,
    time_limit_s: float | None = None,
    ledger_bound: bool = False,
    log_request: bool = True,
) -> PlanningOutcome:
    """Run one planning request. Only a ``verified`` outcome carries a plan.

    ``time_limit_s`` is the request's whole time budget (agent rounds, solve, checks); it
    defaults to ``plan_time_limit_s`` (a first plan). Edits pass ``plan_edit_time_limit_s``.

    ``dispatcher`` must be built by the caller from the intake profile and the measured room
    (e.g. ``AgentCatalogueSearch.turn_state_for``), with its search adapter attached.
    ``ledger`` is this request's API spend allowance (``plan_cost_ledger``); the caller gives
    the same one to the embedding producer. ``client`` must then offer ``with_ledger``.
    """
    settings = settings or get_settings()
    started = time.monotonic()
    # The service binds once before embeddings. Only trusted callers that have already
    # bound this same ledger may use ledger_bound; standalone callers retain the default.
    if ledger is not None and not ledger_bound:
        bind = getattr(client, "with_ledger", None)
        if bind is None:
            raise TypeError("plan_room: a ledger needs a client with with_ledger()")
        client = bind(ledger)
    planner = _Planner(client, dispatcher, inputs, settings)
    limit = settings.plan_time_limit_s if time_limit_s is None else time_limit_s
    planner.deadline = None if settings.preview_disable_time_limits else started + limit

    def done(status: PlanningStatus, reason: str, **values: object) -> PlanningOutcome:
        if planner.spend_limited and status != "verified":
            status, reason = "spend_limit", planner.spend_reason
        outcome = PlanningOutcome(
            status, reason, agent_rounds=planner.rounds, elapsed_s=time.monotonic() - started
        )
        for key, value in values.items():
            setattr(outcome, key, value)
        if log_request:
            log_planning_request(outcome, ledger)
        return outcome

    try:
        candidate = planner.agent_round(inputs.original, 0, None)
    except TurnStateError as exc:
        return done(input_status(exc), exc.reason, rejection=exc.as_result())
    except ValueError as exc:
        return done("selection_rejected", str(exc))
    except LLMSpendLimitError:
        planner.spend_limited = True
        return done("spend_limit", "PLAN_API_SPEND_LIMIT")
    except EmbeddingFailure as exc:
        if exc.code == REQUEST_DEADLINE:
            # A search embedding ran into the request's time budget, like a model call would.
            return done("agent_incomplete", "time_limit")
        if planner.embedding_spend_limit(exc):
            return done("spend_limit", planner.spend_reason)
        return done("agent_unavailable", _reason(exc))
    except _LLM_ERRORS as exc:
        return done("agent_unavailable", type(exc).__name__)
    if candidate is None:
        if rejection := dispatcher.input_rejection():
            return done("user_action_required", str(rejection["reason"]), rejection=rejection)
        return done("agent_incomplete", planner.rounds[-1].stop_reason)
    try:
        context = build_context(replace(inputs, validation=planner.validation()), candidate)
    except ValueError as exc:
        return done("invalid_input", str(exc))

    remaining = planner.deadline - time.monotonic() if planner.deadline is not None else None
    if remaining is not None and remaining <= 0:
        return done("not_verified", "time budget used up by the agent round", context=context)
    recovery = solve_with_recovery(
        inputs.room,
        candidate,
        context,
        SolveLimits(
            time_limit_s=remaining,
            search_time_limit_s=settings.plan_solver_search_time_limit_s,
            max_candidates=settings.plan_max_candidates,
            max_recovery_candidates=settings.plan_max_recovery_candidates,
            recovery_round_candidates=settings.plan_recovery_round_candidates,
        ),
        substitute=planner.substitute,
        delivery_resolver=lambda plan, _remaining: resolve_delivery(plan, planner.validation()),
        previous_placements=previous_placements(inputs, candidate),
        product_categories={p.id: p.category for p in inputs.catalogue.products},
        owned_categories=inputs.owned_item_categories,
    )
    final = recovery.attempts[-1].result
    if recovery.status != "verified" or final.plan is None or final.report is None:
        if planner.input_error is not None:
            return done(
                input_status(planner.input_error),
                planner.input_error.reason,
                rejection=planner.input_error.as_result(),
                context=context,
                recovery=recovery,
            )
        if planner.llm_error is not None:
            # An outage is an unknown outcome, not proof that nothing fits.
            return done("agent_unavailable", planner.llm_error, context=context, recovery=recovery)
        return done("not_verified", final.reason, context=context, recovery=recovery)

    # Release check: delivery rebuilt for this exact basket, fresh verification, current report.
    try:
        release_context = context.model_copy(
            update={"delivery": resolve_delivery(final.plan, planner.validation())}
        )
    except ValueError as exc:
        return done("release_check_failed", str(exc), context=context, recovery=recovery)
    fresh = verify_plan(inputs.room, final.plan, release_context)
    current = report_is_current(final.report, inputs.room, final.plan, release_context)
    if not (final.report.passed and fresh.passed and current):
        return done(
            "release_check_failed",
            "independent re-check did not pass for the final plan",
            report=fresh,
            context=release_context,
            recovery=recovery,
        )
    released_plan = final.plan
    review_values: dict[str, object] = {}
    if settings.preview_review_layout and settings.agent_prompt_version == 7:
        review = review_verified_layout(
            client,
            inputs.room,
            _room_summary(inputs, include_geometry=True),
            inputs.user_wish,
            inputs.catalogue,
            released_plan,
            fresh,
            release_context,
            SolveLimits(
                time_limit_s=None,
                search_time_limit_s=settings.plan_solver_search_time_limit_s or 12,
                max_candidates=settings.plan_max_candidates,
            ),
            deadline=planner.deadline,
        )
        released_plan, fresh = review.plan, review.report
        review_values = {
            "reviewed_design_rationale": review.rationale,
            "interpretation_results": [review.generation] if review.generation is not None else [],
            "failed_interpretation_requests": review.failed_requests,
        }
    return done(
        "verified",
        "all checks passed",
        plan=released_plan,
        report=fresh,
        context=release_context,
        recovery=recovery,
        **review_values,
    )


def input_status(exc: TurnStateError) -> PlanningStatus:
    """Status for invalid caller context: a pin/Pass conflict needs the user, the rest is input."""
    return "user_action_required" if exc.reason == "pin_pass_conflict" else "invalid_input"


def log_planning_request(outcome: PlanningOutcome, ledger: PlanCostLedger | None = None) -> None:
    """One K2/K6 final request record of actual calls/attempts; never model content.

    llm_calls retains its answered-call meaning. llm_requests also counts failed provider
    attempts, whose unknown usage remains conservatively charged to the ledger. Invalid
    or late JSON answers still count as answered calls, never as agent rounds.
    """
    attempts = outcome.recovery.attempts if outcome.recovery else []
    alternatives = outcome.alternative_attempts
    llm = [r for a in outcome.agent_rounds for r in a.llm_results] + outcome.interpretation_results
    failed = (
        sum(len(r.failed_attempts) for r in llm)
        + sum(a.failed_llm_requests for a in outcome.agent_rounds)
        + outcome.failed_interpretation_requests
    )
    logger.info(
        "planning status=%s elapsed_s=%.2f agent_rounds=%d revision_rounds=%d resolved_by=%s "
        "solve_statuses=%s solve_candidates=%s solve_candidate_budget=%s "
        "alternative_search_status=%s "
        "tool_rejections=%s input_rejection=%s llm_calls=%d llm_requests=%d fallback_calls=%d "
        "failed_llm_requests=%d prompt_tokens=%d output_tokens=%d thinking_tokens=%d "
        "cached_tokens=%d tool_use_prompt_tokens=%d ledger_eur=%s prompt=%s",
        outcome.status,
        outcome.elapsed_s,
        len(outcome.agent_rounds),
        max(0, len(attempts) - 1),
        [a.resolved_by for a in attempts] + ["code" for _ in alternatives],
        [a.result.status for a in attempts] + [a.outcome for a in alternatives],
        [a.result.attempts for a in attempts] + [a.solver_candidates for a in alternatives],
        (sum(a.result.attempts for a in attempts) + outcome.recovery.feedback.remaining_candidates)
        if outcome.recovery
        else None,
        outcome.alternative_search_status,
        [reason for a in outcome.agent_rounds for reason in a.rejections],
        outcome.rejection["reason"] if outcome.rejection else None,
        len(llm),
        len(llm) + failed,
        sum(r.used_fallback for r in llm),
        # Busy retries and fallback attempts before an answer: sent, but without usage, so
        # the token sums cover answered calls only (the ledger keeps their reservation).
        # A call cut off by the time budget has no result; its round counts its requests.
        failed,
        sum(r.usage.prompt_tokens for r in llm),
        sum(r.usage.output_tokens for r in llm),
        sum(r.usage.thinking_tokens for r in llm),
        sum(r.usage.cached_tokens for r in llm),
        sum(r.usage.tool_use_prompt_tokens for r in llm),
        None if ledger is None else ledger.accounted_eur,
        outcome.agent_rounds[-1].prompt_id if outcome.agent_rounds else None,
    )
