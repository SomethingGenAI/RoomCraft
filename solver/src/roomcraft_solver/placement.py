"""Bounded CP-SAT placement followed by mandatory independent verification."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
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
from .placement_precheck import entrance_conflict


def solve_layout(
    room: Room,
    selection: Plan,
    context: VerificationContext,
    limits: SolveLimits,
    *,
    previous_placements: Sequence[ItemPlacement] = (),
    product_categories: Mapping[str, str | None] | None = None,
    owned_categories: Mapping[str, str] | None = None,
) -> SolveResult:
    """Place a trusted selection; proposal positions/verification have no authority.

    Pins come from context and fixed furniture from room. Every other position is
    decided here. Timeout and candidate exhaustion are never proof of infeasibility.
    The elapsed budget includes preprocessing and verification; a single checker
    call is synchronous and additionally bounded by its grid-node policy.
    ``previous_placements`` are advisory poses for caller-matched retained identities,
    never pins or acceptance evidence. Explicit preferences outrank avoiding movement.
    ``product_categories`` comes from the validated catalogue, keyed by product ID.
    `owned_categories` comes from the room editor, keyed by owned item ID. Both
    inform only soft preferences, including after a selection changes.
    """
    started = monotonic()
    attempts = 0
    report = None
    feng_shui = None
    grid_search_attempted = False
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
            grid_search_attempted=grid_search_attempted,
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
        if all(issue.code == "GRID_LIMIT" for issue in report.input_issues):
            return outcome("search_limit", "Verification grid exceeds the configured limit.")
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
        if v.code not in {"UNPLACED_ITEM", "NO_WALKWAY", "MISSING_MUST_HAVE"}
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
    if (
        context.policy.require_walkway
        and selection.items
        and (entrance := entrance_conflict(room, context)) is not None
    ):
        conflicts = [entrance]
        if entrance.code == "NO_WALKWAY":
            return outcome(
                "infeasible", f"Entrance is {entrance.amount_cm} cm narrower than required access."
            )
        return outcome(
            "infeasible",
            f"Entrance headroom is insufficient; rounded-up shortfall {entrance.amount_cm} cm.",
        )
    width = max(p.x_cm for p in room.outline)
    depth = max(p.y_cm for p in room.outline)
    if context.policy.require_walkway:
        step = context.policy.grid_cm
        if (width // step + 1) * (depth // step + 1) > context.policy.max_grid_nodes:
            return outcome("search_limit", "Verification grid exceeds the configured limit.")
        if selection.items and context.policy.walkway_width_cm > min(width, depth):
            return outcome("infeasible", "Required access width exceeds the room bounds.")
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
    model = PlacementModel(
        room,
        selection,
        context,
        previous_placements=previous_placements,
        product_categories=product_categories,
        owned_categories=owned_categories,
    )
    if model.model.validate():
        return outcome("error", "CP-SAT rejected the constructed constraint model.")
    search_model = model.model
    grid_model = None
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
    search_deadline = deadline
    if limits.search_time_limit_s is not None:
        search_deadline = min(search_deadline, monotonic() + limits.search_time_limit_s)
    while attempts < limits.max_candidates:
        remaining = search_deadline - monotonic()
        if remaining <= 0:
            return outcome("timeout", "Placement time budget exhausted.")
        solver = cp_model.CpSolver()
        # Even with both optional trials, reserve over half the remaining search
        # time for a feasible layout. Edits retain their movement objective.
        scored_retry = (
            grid_model is not None
            and search_model is not model.model
            and search_model.has_objective()
            and not model.has_movement_preference
        )
        if remaining != inf:
            solver.parameters.max_time_in_seconds = remaining / 4 if scored_retry else remaining
        solver.parameters.num_search_workers = limits.num_workers
        solver.parameters.random_seed = limits.random_seed
        if search_model is not model.model:
            grid_search_attempted = True
        status = solver.solve(search_model)
        if status == cp_model.INFEASIBLE:
            if search_model is not model.model:
                # Relax the aisle, then the grid. Neither restriction can prove infeasibility.
                search_model = model.model if search_model is grid_model else grid_model
                continue
            return outcome(
                "infeasible", "No layout satisfies the configured constraints and access checks."
            )
        if status == cp_model.UNKNOWN:
            if scored_retry:
                grid_model.clear_objective()
                search_model = grid_model
                continue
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
        if monotonic() >= deadline:
            return outcome("timeout", "Time budget exhausted before verified completion.")
        if not report.complete:
            if report.input_issues and all(i.code == "GRID_LIMIT" for i in report.input_issues):
                return outcome("search_limit", "Verification grid exceeds the configured limit.")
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
                objective_mode=(
                    "grid_feasibility_without_soft_objective"
                    if search_model is grid_model and not search_model.has_objective()
                    else "spatial_soft_objective"
                ),
            )
            return outcome("verified", "Placement passed every independent check.", candidate)
        rejected_candidates += 1
        if first_rejection is None:
            first_rejection = report
        rejection_codes.update(v.code for v in report.violations)
        door_items = set()
        blocked_route = False
        for violation in report.violations:
            if violation.code == "NO_WALKWAY":
                blocked_route = True
            elif (
                violation.target in diagonal_doors
                and violation.items
                and violation.code in {"DOOR_SWING_BLOCKED", "CLEARANCE_BLOCKED"}
            ):
                door_items.update(violation.items)
            else:
                return outcome("error", "Solver geometry disagrees with the independent checker.")

        # Unlike route connectivity, a door collision only depends on the named item's pose.
        cuts = [
            [item.x, item.y, item.rotation]
            for key, item in model.items.items()
            if key in door_items
        ]
        for variables in cuts:
            rejected = [[solver.value(v) for v in variables]]
            model.model.add_forbidden_assignments(variables, rejected)
            if grid_model is not None:
                grid_model.add_forbidden_assignments(variables, rejected)
        if blocked_route:
            variables = model.assignment_variables()
            rejected = [[solver.value(v) for v in variables]]
            model.model.add_forbidden_assignments(variables, rejected)
            if grid_model is None:
                grid_model = model.grid_trial(set(positions), context.policy.grid_cm)
                search_model = grid_model
            elif search_model is grid_model:
                grid_model.add_forbidden_assignments(variables, rejected)
                if grid_model.has_objective() and not model.has_movement_preference:
                    # Try a different route once before falling back to grid feasibility.
                    search_model = model.entrance_aisle_trial(grid_model, room, context)
                    grid_model.clear_objective()
            elif search_model is not model.model:
                # Keep the aisle trial's cuts out of the ordinary grid search.
                grid_model.add_forbidden_assignments(variables, rejected)
                search_model = grid_model
    reason = "Candidate limit reached while checking reachable access."
    if diagonal_doors:
        reason = "Candidate limit reached while checking door swings or reachable access."
    return outcome("search_limit", reason)
