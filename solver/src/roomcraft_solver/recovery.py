"""Bounded rule-first recovery. Model access belongs to Subgroup B's backend adapter."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from math import inf
from time import monotonic

from pydantic import ValidationError

from roomcraft_schema import (
    CatalogueItem,
    ItemPlacement,
    OwnedRef,
    Plan,
    Room,
    SolveLimits,
    VerificationContext,
)
from roomcraft_schema.commerce import DeliveryContext
from roomcraft_schema.solving import (
    RecoveryFeedback,
    RecoveryResult,
    RevisionAttempt,
    SolveResult,
)

Substitute = Callable[[Plan, RecoveryFeedback], Plan | None]
DeliveryResolver = Callable[[Plan, float], DeliveryContext]
MAX_REVISION_ROUNDS = 3  # Accepted product policy; initial attempt is round zero.


def solve_with_recovery(
    room: Room,
    selection: Plan,
    context: VerificationContext,
    limits: SolveLimits,
    *,
    substitute: Substitute | None = None,
    delivery_resolver: DeliveryResolver | None = None,
    previous_placements: Sequence[ItemPlacement] = (),
    product_categories: Mapping[str, str | None] | None = None,
    owned_categories: Mapping[str, str] | None = None,
) -> RecoveryResult:
    """Initial attempt plus at most three revisions, sharing time/candidate limits.

    A backend adapter may supply a proposed selection, never acceptance. Before each
    adapter call, code first tries one optional removal when possible. Unresolved searches may
    also try a simpler selection, without claiming infeasibility. Malformed inputs
    and errors stop. The initial solve receives max_candidates; revisions share all
    remaining candidates plus the explicit max_recovery_candidates allowance.
    Exhaustion stops recovery; the overall time and total candidate budgets never reset.
    An optional round schedule caps each revision and divides the remaining solve time
    across the remaining rounds. Substitution then gets half the remaining time,
    preserving work for a new solve; late adapter results are discarded.
    Without an adapter, code can remove up to three optional items after failures.

    The adapter must enforce its own network timeout/cancellation and API spend cap
    using feedback.remaining_time_s and backend configuration. It is synchronous;
    an over-deadline response is discarded. This library never calls an LLM itself.

    The optional delivery resolver is trusted backend code, never an agent tool. It
    receives a cloned selection and remaining seconds, and may return only delivery
    authority for that basket. Destination, fulfilment mode and pickup-store choice
    remain fixed, as does every other context field. The backend
    must reconstruct current catalogue delivery for the final selection before its
    independent release check; the initial context may describe a different basket.
    """
    from .placement import solve_layout

    started = monotonic()
    limits = SolveLimits.model_validate(limits.model_dump())
    room = Room.model_validate(room.model_dump())
    context = VerificationContext.model_validate(context.model_dump())
    selection = Plan.model_validate(
        selection.model_dump(exclude={"verification", "placements", "delivery"})
    )
    original = selection.model_copy(deep=True)
    protected = set(context.required_item_ids) | {p.item for p in context.pinned_placements}
    protected |= {
        i.id for i in original.items if isinstance(i, OwnedRef) or i.role == "must_have" or i.pinned
    }
    attempts: list[RevisionAttempt] = []
    used_candidates = 0
    total_candidates = limits.max_candidates + limits.max_recovery_candidates
    deadline = started + limits.time_limit_s if limits.time_limit_s is not None else inf

    def feedback(reason: str | None = None) -> RecoveryFeedback:
        result = attempts[-1].result
        report = result.report
        reason = result.reason if reason is None else reason
        if result.status in ("search_limit", "timeout"):
            reason = f"Feasibility is unknown ({result.status}): {reason}"
        return RecoveryFeedback(
            revision_round=len(attempts) - 1,
            reason=reason,
            violations=result.conflicts or (report.violations if report else []),
            input_issues=report.input_issues if report else [],
            protected_item_ids=sorted(protected),
            removable_item_ids=[i.id for i in _optional(selection, protected)],
            remaining_time_s=max(0, deadline - monotonic()) if deadline != inf else None,
            remaining_candidates=max(0, total_candidates - used_candidates),
        )

    def finish(status: str, reason: str | None = None) -> RecoveryResult:
        return RecoveryResult(
            status=status,
            attempts=attempts,
            feedback=feedback(reason),
            elapsed_s=monotonic() - started,
        )

    rule_due = True
    source = "initial"
    removed = None
    for revision in range(MAX_REVISION_ROUNDS + 1):
        remaining = deadline - monotonic()
        candidates = (
            limits.max_candidates if revision == 0 else total_candidates
        ) - used_candidates
        if revision and limits.recovery_round_candidates is not None:
            candidates = min(candidates, limits.recovery_round_candidates[revision - 1])
        if remaining <= 0 or candidates <= 0:
            result = SolveResult(
                status="timeout" if remaining <= 0 else "search_limit",
                reason="Request resource budget exhausted.",
                attempts=0,
                elapsed_s=0,
            )
        elif not _protected_unchanged(original, selection, protected):
            result = SolveResult(
                status="invalid_input",
                reason="Protected selection was changed.",
                attempts=0,
                elapsed_s=0,
            )
        else:
            attempt_context = context
            failure = None
            if delivery_resolver is not None:
                delivery, failure = _resolve_delivery(
                    selection,
                    delivery_resolver,
                    remaining,
                    deadline,
                    context.delivery,
                )
                if failure is None:
                    attempt_context = context.model_copy(deep=True)
                    attempt_context.delivery = delivery
                    remaining = deadline - monotonic()
            if failure is not None:
                result = failure
            elif remaining <= 0:
                result = SolveResult(
                    status="timeout",
                    reason="Delivery resolution exceeded the time budget.",
                    attempts=0,
                    elapsed_s=0,
                )
            else:
                solve_time = remaining if deadline != inf else None
                if solve_time is not None and limits.recovery_round_candidates is not None:
                    solve_time /= MAX_REVISION_ROUNDS - revision + 1
                # Preserve the initial candidate allowance; scheduled rounds share
                # time and revisions cannot consume candidates reserved for later rounds.
                per_attempt = SolveLimits.model_validate(
                    {
                        **limits.model_dump(),
                        "time_limit_s": solve_time,
                        "max_candidates": candidates,
                        "max_recovery_candidates": 0,
                        "recovery_round_candidates": None,
                    }
                )
                # Advisory poses belong only to the same retained selection identity.
                originals = {item.id: item for item in original.items}
                unchanged = {
                    item.id
                    for item in selection.items
                    if item.id in originals
                    and item.source == originals[item.id].source
                    and (
                        item.product_id == originals[item.id].product_id
                        if isinstance(item, CatalogueItem)
                        else item.owned_item_id == originals[item.id].owned_item_id
                    )
                }
                advisory = [pose for pose in previous_placements if pose.item in unchanged]
                result = (
                    solve_layout(
                        room,
                        selection,
                        attempt_context,
                        per_attempt,
                        previous_placements=advisory,
                        product_categories=product_categories,
                        owned_categories=owned_categories,
                    )
                    if advisory or product_categories or owned_categories
                    else solve_layout(room, selection, attempt_context, per_attempt)
                )
        used_candidates += result.attempts
        attempts.append(
            RevisionAttempt(
                revision_round=revision, resolved_by=source, removed_item_id=removed, result=result
            )
        )
        if result.status == "verified":
            return finish("verified")
        if result.status not in ("infeasible", "search_limit", "timeout"):
            return finish("stopped")
        if any(
            not v.items and v.code in {"DOOR_SWING_BLOCKED", "WINDOW_BLOCKED"}
            for v in result.conflicts
        ):
            return finish("stopped", result.reason)
        if monotonic() >= deadline or used_candidates >= total_candidates:
            return finish("stopped", "Request resource budget exhausted before revision.")
        if revision == MAX_REVISION_ROUNDS:
            return finish("revision_limit")
        choices = _optional(selection, protected)
        if choices and (rule_due or substitute is None):
            removed = choices[0].id
            selection = _without(selection, removed)
            rule_due, source = False, "rule"
        else:
            if substitute is None:
                return finish("needs_substitution" if result.status == "infeasible" else "stopped")
            facts = feedback()
            if monotonic() >= deadline or facts.remaining_candidates <= 0:
                return finish("stopped", "Request resource budget exhausted before substitution.")
            if limits.recovery_round_candidates is not None:
                if facts.remaining_time_s is not None:
                    facts.remaining_time_s /= 2
                facts.remaining_candidates = min(
                    facts.remaining_candidates, limits.recovery_round_candidates[revision]
                )
            substitution_deadline = (
                monotonic() + facts.remaining_time_s if facts.remaining_time_s is not None else inf
            )
            proposed = substitute(selection.model_copy(deep=True), facts.model_copy(deep=True))
            if monotonic() >= min(deadline, substitution_deadline):
                late = SolveResult(
                    status="timeout",
                    reason="Substitution exceeded its time allowance.",
                    attempts=0,
                    elapsed_s=0,
                )
                attempts.append(
                    RevisionAttempt(revision_round=revision + 1, resolved_by="agent", result=late)
                )
                return finish("stopped")
            if proposed is None:
                return finish("needs_substitution" if result.status == "infeasible" else "stopped")
            try:
                selection = Plan.model_validate(
                    proposed.model_dump(exclude={"verification", "placements", "delivery"})
                )
            except ValidationError:
                invalid = SolveResult(
                    status="invalid_input",
                    reason="Invalid substitution schema.",
                    attempts=0,
                    elapsed_s=0,
                )
                attempts.append(
                    RevisionAttempt(
                        revision_round=revision + 1, resolved_by="agent", result=invalid
                    )
                )
                return finish("stopped")
            rule_due, source, removed = True, "agent", None
    raise AssertionError("bounded revision loop did not return")


def _resolve_delivery(
    selection: Plan,
    resolver: DeliveryResolver,
    remaining: float,
    deadline: float,
    original_delivery: DeliveryContext | None,
) -> tuple[DeliveryContext | None, SolveResult | None]:
    started = monotonic()
    proposal = selection.model_copy(deep=True)
    delivery, status, reason = None, None, None
    try:
        returned = resolver(proposal, remaining)
        if not isinstance(returned, DeliveryContext):
            raise ValueError("delivery context required")
        delivery = DeliveryContext.model_validate(returned.model_dump())
        if original_delivery is not None and (
            delivery.postal_code,
            delivery.fulfilment_mode,
            delivery.pickup_store_id,
        ) != (
            original_delivery.postal_code,
            original_delivery.fulfilment_mode,
            original_delivery.pickup_store_id,
        ):
            raise ValueError("user fulfilment choice changed")
    except ValueError:
        status, reason = (
            "invalid_input",
            "Delivery resolver has no valid quotation for this selection.",
        )
    except Exception:
        status, reason = "error", "Delivery resolver failed."
    if proposal != selection:
        status, reason = "error", "Delivery resolver mutated its selection input."
    if monotonic() >= deadline:
        status, reason = "timeout", "Delivery resolution exceeded the time budget."
    if status is not None:
        return None, SolveResult(
            status=status, reason=reason, attempts=0, elapsed_s=monotonic() - started
        )
    return delivery, None


def _optional(selection: Plan, protected: set[str]) -> list[CatalogueItem]:
    return sorted(
        (
            i
            for i in selection.items
            if isinstance(i, CatalogueItem)
            and i.role == "optional"
            and not i.pinned
            and i.id not in protected
        ),
        key=lambda i: i.priority,
        reverse=True,
    )


def _without(selection: Plan, item_id: str) -> Plan:
    data = selection.model_dump(exclude={"verification", "placements", "delivery"})
    data["items"] = [i.model_dump() for i in selection.items if i.id != item_id]
    data["preferences"] = [
        p.model_dump() for p in selection.preferences if p.item != item_id and p.target != item_id
    ]
    return Plan.model_validate(data)


def _protected_unchanged(original: Plan, selection: Plan, protected: set[str]) -> bool:
    selected = {i.id: i for i in selection.items}
    if not protected.issubset(selected):
        return False
    for item in original.items:
        if item.id not in protected:
            continue
        other = selected[item.id]
        if isinstance(item, OwnedRef):
            if other != item:
                return False
        elif (
            not isinstance(other, CatalogueItem)
            or (item.role == "must_have" and other.role != "must_have")
            or (item.pinned and (not other.pinned or item.product_id != other.product_id))
        ):
            return False
    return True
