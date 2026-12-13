"""Bounded CP-SAT placement followed by mandatory independent verification."""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from math import inf
from time import monotonic

from ortools.sat.python import cp_model
from pydantic import ValidationError

from roomcraft_schema import (
    CatalogueItem,
    DoorOpening,
    ItemPlacement,
    Plan,
    Room,
    SolveLimits,
    SolveResult,
    Verification,
    VerificationContext,
    Violation,
    check_plan_against_room,
)
from roomcraft_schema.solving import SolveStatus

from .checker import report_is_current, verify_plan
from .costing import DeliveryConstraintError, quote_delivery
from .feng_shui import score_feng_shui
from .placement_model import PlacementModel


def solve_layout(
    room: Room,
    selection: Plan,
    context: VerificationContext,
    limits: SolveLimits,
    *,
    previous_placements: Sequence[ItemPlacement] = (),
) -> SolveResult:
    """Place a trusted selection; proposal positions/verification have no authority.

    Pins come from context and fixed furniture from room. Every other position is
    decided here. Timeout and candidate exhaustion are never proof of infeasibility.
    The elapsed budget includes preprocessing and verification; a single checker
    call is synchronous. A search-only limit still allows the checker to verify an incumbent
    returned by CP-SAT before the overall deadline.
    ``previous_placements`` are advisory poses for caller-matched retained identities,
    never pins or acceptance evidence. Explicit preferences outrank avoiding movement.
    """
    started = monotonic()
    attempts = 0
    report = None
    feng_shui = None
    rejected_candidates = 0
    first_rejection = None
    rejection_codes: Counter[str] = Counter()
    conflicts: list[Violation] = []

    def outcome(status: SolveStatus, reason: str, plan: Plan | None = None) -> SolveResult:
        return SolveResult(
            status=status,
            reason=reason,
            conflicts=conflicts if status == "infeasible" else [],
            plan=plan,
            report=report,
            feng_shui=feng_shui,
            attempts=attempts,
            elapsed_s=monotonic() - started,
            rejected_candidates=rejected_candidates,
            first_candidate_rejection=first_rejection,
            candidate_rejection_codes=dict(rejection_codes),
        )

    try:
        limits = SolveLimits.model_validate(limits.model_dump())
        room = Room.model_validate(room.model_dump())
        context = VerificationContext.model_validate(context.model_dump())
        # Do not parse a candidate-supplied verification or proposed placement.
        data = selection.model_dump(exclude={"verification", "placements", "delivery"})
        data["placements"] = []
        selection = Plan.model_validate(data)
        previous_placements = [
            ItemPlacement.model_validate(p.model_dump()) for p in previous_placements
        ]
    except ValidationError:
        return outcome("invalid_input", "Input does not conform to the shared schema.")
    owned = {o.id: o for o in room.owned_items}
    known = {i.id for i in selection.items}
    positions = {p.item: p for p in context.pinned_placements if p.item in known}
    for item in selection.items:
        if not isinstance(item, CatalogueItem):
            original = owned.get(item.owned_item_id)
            if original is not None and original.mode == "fixed":
                positions[item.id] = ItemPlacement(item=item.id, **original.placement.model_dump())
    selection.placements = list(positions.values())
    try:
        selection.delivery = quote_delivery(selection, context)
    except DeliveryConstraintError:
        return outcome(
            "infeasible", "Selection exceeds the validated package or order delivery limits."
        )
    except ValueError:
        return outcome("invalid_input", "Delivery cannot be quoted from the trusted catalogue.")
    if check_plan_against_room(selection, room):
        return outcome("invalid_input", "Selection references do not match the room.")
    report = verify_plan(room, selection, context)
    if report.input_issues:
        return outcome("invalid_input", "Selection conflicts with trusted requirements.")
    conflicts = [
        v
        for v in report.violations
        if not v.items and v.code in {"DOOR_SWING_BLOCKED", "WINDOW_BLOCKED"}
    ]
    if conflicts:
        return outcome(
            "infeasible", "A fixed part of the room blocks an inward door or window swing."
        )
    conflicts = [v for v in report.violations if v.code == "OVER_BUDGET"]
    if conflicts:
        return outcome("infeasible", "Selection exceeds the trusted budget, including delivery.")
    fixed = set(positions)
    conflicts = [
        v
        for v in report.violations
        if v.code not in {"UNPLACED_ITEM", "MISSING_MUST_HAVE"}
        and v.items
        and set(v.items) <= fixed
        and (v.target not in known or v.target in fixed)
    ]
    if conflicts:
        first = conflicts[0]
        detail = f"Fixed placement violates {first.code}"
        if first.amount_cm is not None:
            detail += f" by {first.amount_cm} cm"
        return outcome("infeasible", detail + ".")
    width = max(p.x_cm for p in room.outline)
    depth = max(p.y_cm for p in room.outline)
    for item in selection.items:
        facts = (
            context.products[item.product_id]
            if isinstance(item, CatalogueItem)
            else owned[item.owned_item_id]
        )
        local_width = facts.w_cm + facts.left_clearance_cm + facts.right_clearance_cm
        local_depth = facts.d_cm + facts.front_clearance_cm + facts.back_clearance_cm
        extents = [
            (local_depth, local_width) if angle in (90, 270) else (local_width, local_depth)
            for angle in context.policy.allowed_rotations
        ]
        if facts.height_cm > room.ceiling_height_cm:
            conflicts = [
                Violation(
                    code="CEILING_TOO_LOW",
                    items=[item.id],
                    amount_cm=facts.height_cm - room.ceiling_height_cm,
                )
            ]
            return outcome("infeasible", f"Item {item.id} exceeds the ceiling height.")
        if not any(w <= width and d <= depth for w, d in extents):
            # A bounding box gives a necessary condition, not a placement in the room.
            shortage = min(max(w - width, d - depth) for w, d in extents)
            conflicts = [Violation(code="OUT_OF_ROOM", items=[item.id], amount_cm=shortage)]
            return outcome(
                "infeasible", f"Item {item.id} and its clearances exceed the room bounds."
            )
    if selection.items and any(o.kind == "radiator" for o in room.obstacles):
        if context.policy.radiator_clearance_cm > max(width, depth):
            return outcome("infeasible", "Radiator clearance covers the entire room.")
    model = PlacementModel(room, selection, context, previous_placements=previous_placements)
    if model.model.validate():
        return outcome("error", "CP-SAT rejected the constructed constraint model.")
    walls = room.walls()
    diagonal_doors = {
        door.id
        for door in room.openings
        if isinstance(door, DoorOpening)
        and door.swing == "inward"
        and walls[door.wall][0].x_cm != walls[door.wall][1].x_cm
        and walls[door.wall][0].y_cm != walls[door.wall][1].y_cm
    }
    deadline = started + limits.time_limit_s if limits.time_limit_s is not None else inf
    if limits.search_time_limit_s is not None:
        deadline = min(deadline, monotonic() + limits.search_time_limit_s)
    while attempts < limits.max_candidates:
        remaining = deadline - monotonic()
        if remaining <= 0:
            return outcome("timeout", "Placement search time budget exhausted.")
        solver = cp_model.CpSolver()
        if remaining != inf:
            solver.parameters.max_time_in_seconds = remaining
        solver.parameters.num_search_workers = limits.num_workers
        solver.parameters.random_seed = limits.random_seed
        status = solver.solve(model.model)
        if status == cp_model.INFEASIBLE:
            return outcome("infeasible", "No layout satisfies the configured constraints.")
        if status == cp_model.UNKNOWN:
            return outcome("timeout", "CP-SAT did not resolve feasibility within the time budget.")
        if status not in (cp_model.FEASIBLE, cp_model.OPTIMAL):
            return outcome("error", "CP-SAT could not evaluate the constraint model.")
        attempts += 1
        data = selection.model_dump(exclude={"verification"})
        data["placements"] = [
            ItemPlacement(
                item=key,
                x_cm=solver.value(v.x),
                y_cm=solver.value(v.y),
                rotation=solver.value(v.rotation),
            )
            for key, v in model.items.items()
        ]
        candidate = Plan.model_validate(data)
        report = verify_plan(room, candidate, context)
        if limits.time_limit_s is not None and monotonic() - started >= limits.time_limit_s:
            return outcome("timeout", "Time budget exhausted before verified completion.")
        if not report.complete:
            return outcome("error", "Independent verification could not complete.")
        if not report_is_current(report, room, candidate, context):
            return outcome("error", "Independent report does not match the candidate inputs.")
        if report.passed:
            candidate.verification = Verification(
                passed=True,
                checker_version=report.checker_version,
                checked_at=report.checked_at,
                input_hash=report.input_hash,
                context_hash=report.context_hash,
                total_cents=report.total_cents,
                violations=[],
            )
            feng_shui = score_feng_shui(
                room,
                candidate,
                context,
                report,
                objective_mode="spatial_soft_objective",
            )
            return outcome("verified", "Placement passed every independent check.", candidate)
        rejected_candidates += 1
        if first_rejection is None:
            first_rejection = report
        rejection_codes.update(v.code for v in report.violations)
        door_items = set()
        for violation in report.violations:
            if (
                violation.target in diagonal_doors
                and violation.items
                and violation.code in {"DOOR_SWING_BLOCKED", "CLEARANCE_BLOCKED"}
            ):
                door_items.update(violation.items)
            else:
                return outcome("error", "Solver geometry disagrees with the independent checker.")

        # A door collision depends only on the affected item's pose.
        for key, item in model.items.items():
            if key not in door_items:
                continue
            variables = [item.x, item.y, item.rotation]
            model.model.add_forbidden_assignments(variables, [[solver.value(v) for v in variables]])
    return outcome("search_limit", "Candidate limit reached while checking door swings.")
