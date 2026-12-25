"""Independent verifier for raw room/plan inputs.

No CP-SAT, solver preprocessing or schema geometry helpers are used here. All geometry
is reconstructed from the raw schema fields. The solver may consume the resulting
report, but must not import these predicates when constructing its constraints.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import UTC, datetime
from fractions import Fraction
from itertools import combinations
from typing import Literal

from roomcraft_schema import (
    CatalogueItem,
    CheckReport,
    DoorOpening,
    InputIssue,
    ItemPlacement,
    Plan,
    Room,
    VerificationContext,
    Violation,
    WindowOpening,
    compute_input_hash,
)
from roomcraft_schema.checking import context_hash

# Fraction coordinates also cover diagonal entrance threshold sweeps.
from .checker_polygon import (
    Rect,
    door_sweep_crosses_wall,
    inside_polygon,
    inward_sweep_overlaps,
    opening_overlaps,
)

CHECKER_VERSION = "independent-0.7.4"


@dataclass(frozen=True)
class _Item:
    id: str
    rect: Rect
    height: int
    clearances: tuple[int, int, int, int]
    rotation: int
    occupied: Rect
    anchored: bool
    installation_height: int


def report_is_current(
    report: CheckReport, room: Room, plan: Plan, context: VerificationContext
) -> bool:
    """Check identities, not authenticity: only use reports created by the backend."""
    return (
        report.checker_version == CHECKER_VERSION
        and report.input_hash == compute_input_hash(plan, room)
        and report.context_hash == context_hash(context)
    )


def preview_placement(
    room: Room, plan: Plan, context: VerificationContext, proposed: ItemPlacement
) -> tuple[Plan, CheckReport]:
    """Check a drag/rotation without mutating or accepting the existing plan.

    The caller commits only a current, successful report for this exact candidate.
    User confirmation/unpinning belongs to the trusted input flow; this function
    does not move protected items or relax the constraints to accommodate a drag.
    """
    proposed = ItemPlacement.model_validate(proposed.model_dump())
    if proposed.item not in {item.id for item in plan.items}:
        raise ValueError("cannot move an item that is not in the selection")
    data = plan.model_dump(exclude={"verification"})
    data["placements"] = [p.model_dump() for p in plan.placements if p.item != proposed.item] + [
        proposed.model_dump()
    ]
    candidate = Plan.model_validate(data)
    return candidate, verify_plan(room, candidate, context)


def verify_plan(room: Room, plan: Plan, context: VerificationContext) -> CheckReport:
    """Verify against trusted input; never trust an existing plan.verification.

    Malformed structures raise Pydantic validation errors. Input mismatches and
    geometric failures return structured findings. Neither can release a plan.
    Catalogue eligibility/fulfilment must be established before building context.
    """
    room = Room.model_validate(room.model_dump())
    plan = Plan.model_validate(plan.model_dump(exclude={"verification"}))
    context = VerificationContext.model_validate(context.model_dump())
    issues = _check_trusted_inputs(room, plan, context)
    from .checker_budget import check_budget_inputs

    total, budget_issues = check_budget_inputs(plan, context)
    issues.extend(budget_issues)
    violations: list[Violation] = []
    placed = {p.item: p for p in plan.placements}
    owned = {o.id: o for o in room.owned_items}
    items: list[_Item] = []
    for selection in plan.items:
        if isinstance(selection, CatalogueItem):
            data = context.products.get(selection.product_id)
            if data is None:
                continue
        else:
            data = owned.get(selection.owned_item_id)
            if data is None or data.mode == "replace":
                continue
        placement = placed.get(selection.id)
        if placement is None:
            violations.append(Violation(code="UNPLACED_ITEM", items=[selection.id]))
            continue
        width, depth = data.w_cm, data.d_cm
        if placement.rotation in (90, 270):
            width, depth = depth, width
        x, y = placement.x_cm, placement.y_cm
        rect = (x, y, x + width, y + depth)
        occupied = rect
        height = data.height_cm
        if data.wall_anchoring is not None:
            from .checker_installation import anchoring_envelope

            permissions = [
                p
                for p in room.wall_anchor_permissions
                if (
                    p.product_id == selection.product_id
                    if isinstance(selection, CatalogueItem)
                    else p.owned_item_id == selection.owned_item_id
                )
            ]
            envelope = anchoring_envelope(
                room, rect, placement.rotation, data.wall_anchoring, permissions
            )
            if envelope is None:
                violations.append(Violation(code="ANCHOR_WALL_UNAVAILABLE", items=[selection.id]))
            else:
                occupied = envelope
            if data.wall_anchoring.clearance_above_cm is not None:
                height += data.wall_anchoring.clearance_above_cm
        items.append(
            _Item(
                selection.id,
                rect,
                data.height_cm,
                (
                    data.front_clearance_cm,
                    data.left_clearance_cm,
                    data.back_clearance_cm,
                    data.right_clearance_cm,
                ),
                placement.rotation,
                occupied,
                data.wall_anchoring is not None,
                height,
            )
        )

    if total is not None and total > context.budget_cents:
        violations.append(Violation(code="OVER_BUDGET", amount_cents=total - context.budget_cents))
    _check_fixed_door_conflicts(room, violations)
    _check_fixed_window_conflicts(room, violations)
    _check_geometry(room, items, context, violations)
    complete = not issues and len(items) == len(plan.items)
    if complete and context.policy.require_walkway:
        # This module shares only checker-private geometry, never solver geometry.
        from .checker_walkway import check_access

        access_issues, unreachable = check_access(room, items, context)
        issues.extend(access_issues)
        violations.extend(Violation(code="NO_WALKWAY", items=[item]) for item in unreachable)
        complete = not access_issues
    return CheckReport(
        checker_version=CHECKER_VERSION,
        checked_at=datetime.now(UTC),
        input_hash=compute_input_hash(plan, room),
        context_hash=context_hash(context),
        complete=complete,
        passed=complete and not violations and not issues,
        total_cents=total,
        input_issues=issues,
        violations=violations,
    )


def _check_trusted_inputs(room: Room, plan: Plan, context: VerificationContext) -> list[InputIssue]:
    issues: list[InputIssue] = []
    if (plan.room_id, plan.room_revision) != (room.id, room.revision):
        issues.append(InputIssue(code="ROOM_MISMATCH", detail="Room identity/revision differs."))
    if plan.budget_cents != context.budget_cents:
        issues.append(InputIssue(code="BUDGET_CHANGED", detail="Budget differs from user input."))
    if plan.catalogue_snapshot != context.catalogue_snapshot:
        issues.append(InputIssue(code="CATALOGUE_MISMATCH", detail="Catalogue snapshot differs."))
    selections = {i.id: i for i in plan.items}
    for item in context.required_item_ids:
        if item not in selections:
            issues.append(
                InputIssue(code="MISSING_REQUIRED_ITEM", item=item, detail="Required item omitted.")
            )
    pins = {p.item: p for p in context.pinned_placements}
    placements = {p.item: p for p in plan.placements}
    for item, pin in pins.items():
        selection = selections.get(item)
        if isinstance(selection, CatalogueItem):
            original_parts = context.pinned_assemblies.get(item, [])
            if sorted((p.product_id, p.quantity) for p in original_parts) != sorted(
                (p.product_id, p.quantity) for p in selection.snapshot.purchase_lines
            ):
                issues.append(
                    InputIssue(
                        code="PIN_CHANGED",
                        item=item,
                        detail="Pinned purchases changed or the original assembly is unknown.",
                    )
                )
        if (
            not isinstance(selection, CatalogueItem)
            or not selection.pinned
            or selection.product_id != context.pinned_product_ids[item]
            or placements.get(item) != pin
        ):
            issues.append(InputIssue(code="PIN_CHANGED", item=item, detail="Original pin changed."))
    refs = {i.owned_item_id: i.id for i in plan.items if not isinstance(i, CatalogueItem)}
    owned = {o.id: o for o in room.owned_items}
    for key in refs.keys() - owned.keys():
        issues.append(
            InputIssue(code="OWNED_ITEM_CHANGED", item=refs[key], detail="Unknown owned furniture.")
        )
    for original in room.owned_items:
        item = refs.get(original.id)
        if (original.mode == "replace") != (item is None):
            issues.append(
                InputIssue(
                    code="OWNED_ITEM_CHANGED", item=item, detail="Owned keep/replace state differs."
                )
            )
        if original.mode == "fixed" and item is not None:
            position = placements.get(item)
            fixed = original.placement
            if (
                position is None
                or fixed is None
                or (position.x_cm, position.y_cm, position.rotation)
                != (fixed.x_cm, fixed.y_cm, fixed.rotation)
            ):
                issues.append(
                    InputIssue(
                        code="OWNED_ITEM_CHANGED",
                        item=item,
                        detail="Fixed furniture moved or missing.",
                    )
                )
    for item in plan.items:
        facts = (
            context.products.get(item.product_id)
            if isinstance(item, CatalogueItem)
            else owned.get(item.owned_item_id)
        )
        if facts is not None and facts.wall_anchoring is not None:
            if not any(
                p.product_id == item.product_id
                if isinstance(item, CatalogueItem)
                else p.owned_item_id == item.owned_item_id
                for p in room.wall_anchor_permissions
            ):
                issues.append(
                    InputIssue(
                        code="MISSING_ANCHOR_PERMISSION",
                        item=item.id,
                        detail="Wall suitability/permission for this furniture is unconfirmed.",
                    )
                )
        if isinstance(item, CatalogueItem):
            trusted = context.products.get(item.product_id)
            if trusted is None:
                issues.append(
                    InputIssue(
                        code="UNKNOWN_PRODUCT",
                        item=item.id,
                        detail="Product is not in trusted input.",
                    )
                )
            elif item.snapshot != trusted:
                issues.append(
                    InputIssue(
                        code="PRODUCT_CHANGED", item=item.id, detail="Product facts were altered."
                    )
                )
            if item.pinned and item.id not in pins:
                issues.append(
                    InputIssue(
                        code="PIN_CHANGED",
                        item=item.id,
                        detail="Pinned item has no original position.",
                    )
                )
        if item.id not in context.access_sides:
            issues.append(
                InputIssue(
                    code="MISSING_ACCESS_SIDE", item=item.id, detail="Required access is unknown."
                )
            )
    for position in plan.placements:
        if position.rotation not in context.policy.allowed_rotations:
            issues.append(
                InputIssue(
                    code="ROTATION_NOT_ALLOWED",
                    item=position.item,
                    detail="Rotation violates policy.",
                )
            )
    if not any(isinstance(o, DoorOpening) and o.id == context.entrance_id for o in room.openings):
        issues.append(InputIssue(code="INVALID_ENTRANCE", detail="Entrance must identify a door."))
    return issues


def _inside(room: Room, rect: Rect) -> bool:
    """Independent rectangle containment, preserving the orthogonal scan-line path."""
    if any(
        a.x_cm != b.x_cm and a.y_cm != b.y_cm
        for a, b in zip(room.outline, room.outline[1:] + room.outline[:1], strict=True)
    ):
        return inside_polygon(room, rect)
    x0, y0, x1, y1 = rect
    if x0 >= x1 or y0 >= y1:
        return False
    points = [(p.x_cm, p.y_cm) for p in room.outline]
    levels = sorted({y0, y1, *(y for _, y in points if y0 < y < y1)})
    for low, high in zip(levels, levels[1:], strict=False):
        middle = (low + high) / 2
        crossings = sorted(
            a[0]
            for a, b in zip(points, points[1:] + points[:1], strict=True)
            if a[0] == b[0] and min(a[1], b[1]) < middle < max(a[1], b[1])
        )
        if not any(
            left <= x0 and x1 <= right
            for left, right in zip(crossings[::2], crossings[1::2], strict=True)
        ):
            return False
    return True


def _overlap(a: Rect, b: Rect) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def _penetration(a: Rect, b: Rect) -> int:
    """Smallest axis-aligned translation separating intersecting rectangles, in cm."""
    return math.ceil(min(a[2] - b[0], b[2] - a[0], a[3] - b[1], b[3] - a[1]))


def _wall_basis(room: Room, wall: int) -> tuple[int, int, int, int]:
    a, b = room.outline[wall], room.outline[(wall + 1) % len(room.outline)]
    ex = (b.x_cm > a.x_cm) - (b.x_cm < a.x_cm)
    ey = (b.y_cm > a.y_cm) - (b.y_cm < a.y_cm)
    return a.x_cm, a.y_cm, ex, ey


def _wall_strip(room: Room, wall: int, offset: int, width: int, depth: int) -> Rect:
    x, y, ex, ey = _wall_basis(room, wall)
    ax, ay = x + offset * ex, y + offset * ey
    bx, by = ax + width * ex - depth * ey, ay + width * ey + depth * ex
    return min(ax, bx), min(ay, by), max(ax, bx), max(ay, by)


def _operating_clearances(item: _Item, sides: set[int] | None = None) -> list[Rect]:
    """Reconstruct every local side independently; the canonical front does not change."""
    x0, y0, x1, y1 = item.rect
    rectangles = []
    for local, distance in enumerate(item.clearances):
        if distance == 0 or (sides is not None and local not in sides):
            continue
        direction = (item.rotation + local * 90) % 360
        rectangles.append(
            {
                0: (x0, y1, x1, y1 + distance),
                90: (x0 - distance, y0, x0, y1),
                180: (x0, y0 - distance, x1, y0),
                270: (x1, y0, x1 + distance, y1),
            }[direction]
        )
    return rectangles


def _headroom_deficits(room: Room, rect: Rect, height: int) -> list[tuple[str | None, int]]:
    """Exact worst height across each intersecting roof band, in doubled centimetres.

    Roof height is linear along the wall normal, so its minimum is at the nearest
    edge of the rectangle/band intersection, including bands wholly inside a sweep.
    This checker-only calculation is independent of CP-SAT roof exclusion bands.
    """
    deficits: list[tuple[str | None, int]] = []
    if height > room.ceiling_height_cm:
        deficits.append((None, height - room.ceiling_height_cm))
    for slope in room.sloped_zones:
        a, b = room.outline[slope.wall], room.outline[(slope.wall + 1) % len(room.outline)]
        length = abs(a.x_cm - b.x_cm) + abs(a.y_cm - b.y_cm)
        band = _wall_strip(room, slope.wall, 0, length, slope.full_height_at_cm)
        if not _overlap(rect, band):
            continue
        x, y, ex, ey = _wall_basis(room, slope.wall)
        distance_twice = max(
            0,
            min(
                -(2 * px - 2 * x) * ey + (2 * py - 2 * y) * ex
                for px in (rect[0], rect[2])
                for py in (rect[1], rect[3])
            ),
        )
        deficit = (
            2 * (height - slope.low_height_cm) * slope.full_height_at_cm
            - (room.ceiling_height_cm - slope.low_height_cm) * distance_twice
        )
        if deficit > 0:
            divisor = 2 * slope.full_height_at_cm
            deficits.append((slope.id, math.ceil(Fraction(deficit) / divisor)))
    return deficits


def _door_swing_violation(
    room: Room,
    door: DoorOpening,
    rect: Rect,
    code: Literal["DOOR_SWING_BLOCKED", "CLEARANCE_BLOCKED"],
    items: list[str],
) -> Violation | None:
    a, b = room.walls()[door.wall]
    if a.x_cm != b.x_cm and a.y_cm != b.y_cm:
        if inward_sweep_overlaps(room, door, door.hinge, rect):
            return Violation(code=code, items=items, target=door.id)
        return None

    bounds = _wall_strip(room, door.wall, door.offset_cm, door.width_cm, door.width_cm)
    if not _overlap(rect, bounds):
        return None
    x, y, ex, ey = _wall_basis(room, door.wall)
    offset = door.offset_cm + (door.width_cm if door.hinge == "end" else 0)
    hx, hy = x + ex * offset, y + ey * offset
    near_x = rect[0] - hx if hx == bounds[0] else hx - rect[2]
    near_y = rect[1] - hy if hy == bounds[1] else hy - rect[3]
    dx, dy = max(0, near_x), max(0, near_y)
    squared = door.width_cm**2
    if dx * dx + dy * dy >= squared:
        return None
    separation = min(
        _penetration(rect, bounds),
        math.ceil(math.sqrt(squared - dy * dy) - near_x),
        math.ceil(math.sqrt(squared - dx * dx) - near_y),
    )
    return Violation(code=code, items=items, target=door.id, amount_cm=separation)


def _check_fixed_door_conflicts(room: Room, violations: list[Violation]) -> None:
    for door in room.openings:
        if not isinstance(door, DoorOpening) or door.swing != "inward":
            continue
        a, b = room.walls()[door.wall]
        diagonal = a.x_cm != b.x_cm and a.y_cm != b.y_cm
        swing = _wall_strip(room, door.wall, door.offset_cm, door.width_cm, door.width_cm)
        if (diagonal or not _inside(room, swing)) and door_sweep_crosses_wall(room, door):
            violations.append(Violation(code="DOOR_SWING_BLOCKED", target=door.id))
        for obstacle in room.obstacles:
            x, y = obstacle.x_cm, obstacle.y_cm
            rect = (x, y, x + obstacle.w_cm, y + obstacle.d_cm)
            conflict = _door_swing_violation(room, door, rect, "DOOR_SWING_BLOCKED", [])
            if conflict is not None:
                violations.append(conflict)


def _check_fixed_window_conflicts(room: Room, violations: list[Violation]) -> None:
    for window in room.openings:
        if not isinstance(window, WindowOpening):
            continue
        operation = window.operation
        if operation is None or operation.kind != "inward":
            continue
        for obstacle in room.obstacles:
            if obstacle.height_cm <= window.sill_height_cm:
                continue
            x, y = obstacle.x_cm, obstacle.y_cm
            rect = (x, y, x + obstacle.w_cm, y + obstacle.d_cm)
            if inward_sweep_overlaps(room, window, operation.hinge, rect):
                violations.append(Violation(code="WINDOW_BLOCKED", target=window.id))


def _check_geometry(
    room: Room, items: list[_Item], context: VerificationContext, violations: list[Violation]
) -> None:
    obstacles: list[tuple[str, Rect]] = []
    for obstacle in room.obstacles:
        margin = context.policy.radiator_clearance_cm if obstacle.kind == "radiator" else 0
        obstacles.append(
            (
                obstacle.id,
                (
                    obstacle.x_cm - margin,
                    obstacle.y_cm - margin,
                    obstacle.x_cm + obstacle.w_cm + margin,
                    obstacle.y_cm + obstacle.d_cm + margin,
                ),
            )
        )
    for item in items:
        if not _inside(room, item.occupied):
            violations.append(Violation(code="OUT_OF_ROOM", items=[item.id]))
        if item.installation_height > room.ceiling_height_cm:
            violations.append(
                Violation(
                    code=("INSTALLATION_CLEARANCE_BLOCKED" if item.anchored else "CEILING_TOO_LOW"),
                    items=[item.id],
                    amount_cm=item.installation_height - room.ceiling_height_cm,
                )
            )
        for key, rect in obstacles:
            if _overlap(item.occupied, rect):
                violations.append(
                    Violation(
                        code="OBSTACLE_OVERLAP",
                        items=[item.id],
                        target=key,
                        amount_cm=_penetration(item.occupied, rect),
                    )
                )
        for zone in room.keep_free_zones:
            rect = (zone.x_cm, zone.y_cm, zone.x_cm + zone.w_cm, zone.y_cm + zone.d_cm)
            if _overlap(item.occupied, rect):
                violations.append(
                    Violation(
                        code="KEEP_FREE_BLOCKED",
                        items=[item.id],
                        target=zone.id,
                        amount_cm=_penetration(item.occupied, rect),
                    )
                )
        opening_blockers = []
        diagonal_openings = []
        door_swings = []
        for opening in room.openings:
            if isinstance(opening, DoorOpening):
                if opening.swing == "inward":
                    door_swings.append(opening)
                    conflict = _door_swing_violation(
                        room, opening, item.occupied, "DOOR_SWING_BLOCKED", [item.id]
                    )
                    if conflict is not None:
                        violations.append(conflict)
                continue
            if item.height <= opening.sill_height_cm:
                continue
            depth, code = context.policy.window_clearance_cm, "WINDOW_BLOCKED"
            a = room.outline[opening.wall]
            b = room.outline[(opening.wall + 1) % len(room.outline)]
            if a.x_cm != b.x_cm and a.y_cm != b.y_cm:
                diagonal_openings.append((opening, depth))
                if opening_overlaps(
                    room, item.occupied, opening.wall, opening.offset_cm, opening.width_cm, depth
                ):
                    violations.append(Violation(code=code, items=[item.id], target=opening.id))
                continue
            rect = _wall_strip(room, opening.wall, opening.offset_cm, opening.width_cm, depth)
            opening_blockers.append((opening.id, rect))
            if _overlap(item.occupied, rect):
                violations.append(
                    Violation(
                        code=code,
                        items=[item.id],
                        target=opening.id,
                        amount_cm=_penetration(item.occupied, rect),
                    )
                )
        operating = _operating_clearances(item)
        standing_height = context.policy.standing_headroom_cm
        if standing_height is not None:
            standing_sides = {
                {"front": 0, "left": 1, "back": 2, "right": 3}[side]
                for side in context.access_sides.get(item.id, [])
            }
            for reserved in _operating_clearances(item, standing_sides):
                for target, amount in _headroom_deficits(room, reserved, standing_height):
                    violations.append(
                        Violation(
                            code="CLEARANCE_BLOCKED",
                            items=[item.id],
                            target=target,
                            amount_cm=amount,
                        )
                    )
        roof_envelopes = [
            (
                item.occupied,
                item.installation_height,
                "INSTALLATION_CLEARANCE_BLOCKED" if item.anchored else "CEILING_TOO_LOW",
            )
        ]
        for reserved in operating:
            # No separate operation-height fact exists. Reserve the full assembled height
            # across the operating rectangle; installation overhead applies only to the body.
            roof_envelopes.append((reserved, item.height, "CLEARANCE_BLOCKED"))
        for slope in room.sloped_zones:
            a, b = room.outline[slope.wall], room.outline[(slope.wall + 1) % len(room.outline)]
            length = abs(a.x_cm - b.x_cm) + abs(a.y_cm - b.y_cm)
            band = _wall_strip(room, slope.wall, 0, length, slope.full_height_at_cm)
            x, y, ex, ey = _wall_basis(room, slope.wall)
            for rect, height, code in roof_envelopes:
                if not _overlap(rect, band):
                    continue
                distance = max(
                    0,
                    min(
                        -(px - x) * ey + (py - y) * ex
                        for px in (rect[0], rect[2])
                        for py in (rect[1], rect[3])
                    ),
                )
                deficit = (height - slope.low_height_cm) * slope.full_height_at_cm - (
                    room.ceiling_height_cm - slope.low_height_cm
                ) * distance
                if deficit > 0:
                    violations.append(
                        Violation(
                            code=code,
                            items=[item.id],
                            target=slope.id,
                            amount_cm=math.ceil(deficit / slope.full_height_at_cm),
                        )
                    )
        for reserved in operating:
            if not _inside(room, reserved):
                violations.append(Violation(code="CLEARANCE_BLOCKED", items=[item.id]))
            if _overlap(reserved, item.occupied):
                violations.append(Violation(code="CLEARANCE_BLOCKED", items=[item.id]))
            for opening, depth in diagonal_openings:
                if opening_overlaps(
                    room, reserved, opening.wall, opening.offset_cm, opening.width_cm, depth
                ):
                    violations.append(
                        Violation(code="CLEARANCE_BLOCKED", items=[item.id], target=opening.id)
                    )
            for door in door_swings:
                conflict = _door_swing_violation(
                    room, door, reserved, "CLEARANCE_BLOCKED", [item.id]
                )
                if conflict is not None:
                    violations.append(conflict)
            blockers = (
                obstacles
                + opening_blockers
                + [(other.id, other.occupied) for other in items if other.id != item.id]
            )
            for key, rect in blockers:
                if _overlap(reserved, rect):
                    violations.append(
                        Violation(
                            code="CLEARANCE_BLOCKED",
                            items=[item.id],
                            target=key,
                            amount_cm=_penetration(reserved, rect),
                        )
                    )
    for a, b in combinations(items, 2):
        if _overlap(a.occupied, b.occupied):
            violations.append(
                Violation(
                    code="ITEM_OVERLAP",
                    items=[a.id, b.id],
                    amount_cm=_penetration(a.occupied, b.occupied),
                )
            )
