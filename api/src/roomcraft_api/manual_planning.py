"""Deterministic manual selection/position check; no generation or embedding path."""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from datetime import UTC, datetime
from decimal import Decimal

from roomcraft_schema import CatalogueItem, OwnedRef, Plan, Verification, can_show_plan
from roomcraft_schema.planning import ManualPlanDraft, PlanStatus
from roomcraft_solver.checker import report_is_current, verify_plan
from roomcraft_solver.costing import quote_delivery
from roomcraft_solver.explanations import Explanation, render_verification_explanation

from .agent_tools import ToolDispatcher, TurnStateError, _serves, turn_state_for
from .catalogue import validate_catalogue
from .intake.catalogue_terms import catalogue_terms
from .orchestrator import PlanningInputs, PlanningOutcome, build_context, input_status
from .planning_service import (
    CatalogueRuntime,
    EditRejected,
    PlanningResult,
    PlanRequestData,
    require_release_eligibility,
    start_plan,
)

logger = logging.getLogger(__name__)


def check_manual_plan(
    data: PlanRequestData,
    candidate: Plan | ManualPlanDraft,
    runtime: CatalogueRuntime,
    *,
    now: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> PlanningResult:
    """Rebuild authority, hold exact user positions, and release only a fresh passed check.

    This uses the independent checker already used by the solver and preview_placement.
    It performs no placement search and creates no temporary solver pins: the final context
    contains only previously declared pins and explicit new user pins from the candidate.
    """
    started = time.monotonic()

    def finish(outcome: PlanningOutcome, explanation: Explanation | None = None) -> PlanningResult:
        elapsed = time.monotonic() - started
        logger.info(
            "manual_planning status=%s elapsed_s=%.2f api_cost_eur=0", outcome.status, elapsed
        )
        return PlanningResult(outcome, explanation, Decimal(0), elapsed)

    def reject(
        status: PlanStatus,
        reason: str,
        *,
        ids: list[str] | None = None,
        categories: list[str] | None = None,
    ) -> PlanningResult:
        return finish(
            PlanningOutcome(
                status,
                reason,
                rejection={"reason": reason, "ids": ids or [], "categories": categories or []},
            )
        )

    if (candidate.room_id, candidate.room_revision) != (data.room.id, data.room.revision):
        return reject("invalid_input", "manual_room_mismatch")
    validation = validate_catalogue(
        runtime.catalogue,
        postal_code=data.destination.postal_code,
        as_of=now(),
        fulfilment_mode=data.destination.fulfilment_mode,
        pickup_store_id=data.destination.pickup_store_id,
        bed_access_profile=data.destination.bed_access_profile,
        include_catalogue_use_clearance=data.policy.include_catalogue_use_clearance,
    )
    try:
        original = start_plan(data, validation)
        proposed = {item.id: item for item in candidate.items}
        positions = {p.item: p for p in candidate.placements}
        owned = {
            item.owned_item_id: item.id for item in candidate.items if isinstance(item, OwnedRef)
        }
        retained = {item.id for item in original.items if isinstance(item, OwnedRef)}
        if set(owned) != retained or any(key != item_id for key, item_id in owned.items()):
            return reject(
                "invalid_input", "owned_retention_changed", ids=sorted(retained ^ set(owned))
            )
        declared = {item.id: item for item in original.items if isinstance(item, CatalogueItem)}
        previous_positions = {p.item: p for p in original.placements}
        for item_id, pin in declared.items():
            replacement = proposed.get(item_id)
            if (
                replacement is None
                or replacement.source != "catalogue"
                or replacement.product_id != pin.product_id
                or positions.get(item_id) != previous_positions[item_id]
            ):
                return reject("user_action_required", "pin_changed", ids=[item_id])
        selected = [item for item in candidate.items if item.source == "catalogue"]
        product_ids = {item.product_id for item in selected}
        if len(product_ids) != len(selected):
            return reject("invalid_input", "duplicate_catalogue_product")
        eligible = {a.product_id: a.snapshot for a in validation.assessments if a.eligible}
        if unavailable := sorted(product_ids - eligible.keys()):
            return reject("selection_rejected", "product_unavailable", ids=unavailable)
        actual_pins = {item.product_id for item in selected if item.pinned or item.id in declared}
        state = turn_state_for(
            data.profile,
            catalogue_terms(data.profile, available=runtime.recommender.catalogue_categories),
            data.room,
            pinned_product_ids=frozenset(actual_pins),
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
        runtime.recommender.validate_feedback(list(data.feedback))
        if passed := sorted(product_ids & state.excluded_product_ids):
            return reject("selection_rejected", "passed_product_selected", ids=passed)
        products = {product.id: product for product in runtime.catalogue.products}
        if disliked := sorted(
            key
            for key in product_ids
            if set(products[key].style_tags) & state.disliked_attribute_tags
        ):
            return reject("selection_rejected", "disliked_attribute_selected", ids=disliked)
        required = set()
        ranked = sorted(selected, key=lambda item: item.priority)
        for must in sorted(state.must_have_categories):
            serves = set(_serves(must))
            if serves & state.owned_categories:
                continue
            matches = [item.id for item in ranked if products[item.product_id].category in serves]
            if not matches:
                return reject("selection_rejected", "missing_must_have", categories=[must])
            required.add(matches[0])
        items = [
            item.model_copy(deep=True) for item in original.items if isinstance(item, OwnedRef)
        ]
        items += [
            CatalogueItem(
                id=item.id,
                source="catalogue",
                product_id=item.product_id,
                snapshot=eligible[item.product_id],
                priority=rank,
                role="must_have" if item.id in required else "optional",
                pinned=item.pinned or item.id in declared,
            )
            for rank, item in enumerate(ranked, start=1)
        ]
        trusted = Plan(
            schema_version="1.0",
            id=candidate.id,
            room_id=data.room.id,
            room_revision=data.room.revision,
            budget_cents=data.budget_cents,
            catalogue_snapshot=validation.snapshot_id,
            items=items,
            placements=list(candidate.placements),
        )
        inputs = PlanningInputs(
            data.room,
            trusted,
            runtime.catalogue,
            validation,
            data.policy,
            data.entrance_id,
            data.user_wish,
            owned_access_sides=data.owned_access_sides,
        )
        context = build_context(inputs, trusted)
        trusted.delivery = quote_delivery(trusted, context)
        report = verify_plan(data.room, trusted, context)
        explanation = render_verification_explanation(data.room, trusted, context, report)
        if not report.passed:
            status = "invalid_input" if report.input_issues else "not_verified"
            reason = (
                report.input_issues[0].code
                if report.input_issues
                else report.violations[0].code
                if report.violations
                else "manual_check_incomplete"
            )
            return finish(
                PlanningOutcome(status, reason, report=report, context=context), explanation
            )
        trusted.verification = Verification(
            passed=True,
            checker_version=report.checker_version,
            checked_at=report.checked_at,
            input_hash=report.input_hash,
            context_hash=report.context_hash,
            total_cents=report.total_cents,
            violations=[],
        )
        fresh = verify_plan(data.room, trusted, context)
        if not (
            fresh.passed
            and report_is_current(fresh, data.room, trusted, context)
            and can_show_plan(trusted, data.room, context)
        ):
            return reject("release_check_failed", "manual_release_check_failed")
        require_release_eligibility(data, runtime, trusted, context, now())
        return finish(
            PlanningOutcome(
                "verified", "all manual checks passed", plan=trusted, report=fresh, context=context
            ),
            explanation,
        )
    except TurnStateError as exc:
        return finish(PlanningOutcome(input_status(exc), exc.reason, rejection=exc.as_result()))
    except EditRejected as exc:
        return reject(exc.status, exc.reason, ids=exc.ids)
    except ValueError:
        return reject("invalid_input", "manual_input_invalid")
