"""Independent 5 cm-grid reachability, with a swept square for walkway width.

This is part of the independent checker, not solver preprocessing. Free vertices
alone are insufficient: every edge and final approach is checked continuously.
The grid can conservatively reject off-grid paths; it must never invent a path.
"""

from __future__ import annotations

import math
from collections import deque
from fractions import Fraction

from roomcraft_schema import DoorOpening, InputIssue, Room, VerificationContext

from .checker import Rect, _headroom_deficits, _inside, _Item, _overlap, _wall_basis, _wall_strip
from .checker_polygon import Scalar, compare_root_product

Point = tuple[Scalar, Scalar]


def check_access(
    room: Room, items: list[_Item], context: VerificationContext
) -> tuple[list[InputIssue], list[str]]:
    """Return input/resource issues and items with any required side unreachable."""
    step = context.policy.grid_cm
    width = max(p.x_cm for p in room.outline)
    depth = max(p.y_cm for p in room.outline)
    count = (width // step + 1) * (depth // step + 1)
    if count > context.policy.max_grid_nodes:
        return [InputIssue(code="GRID_LIMIT", detail="Walkway grid exceeds configured limit.")], []
    half = context.policy.walkway_width_cm / 2
    blockers = [item.occupied for item in items] + [
        (o.x_cm, o.y_cm, o.x_cm + o.w_cm, o.y_cm + o.d_cm) for o in room.obstacles
    ]

    def free(rect: Rect) -> bool:
        return (
            _inside(room, rect)
            and not any(_overlap(rect, b) for b in blockers)
            and (
                context.policy.standing_headroom_cm is None
                or not _headroom_deficits(room, rect, context.policy.standing_headroom_cm)
            )
        )

    def swept(a: Point, b: Point) -> bool:
        return free(
            (
                min(a[0], b[0]) - half,
                min(a[1], b[1]) - half,
                max(a[0], b[0]) + half,
                max(a[1], b[1]) + half,
            )
        )

    entrance = next(
        o for o in room.openings if isinstance(o, DoorOpening) and o.id == context.entrance_id
    )
    queue: deque[Point] = deque()
    visited: set[Point] = set()
    a = room.outline[entrance.wall]
    b = room.outline[(entrance.wall + 1) % len(room.outline)]
    if a.x_cm != b.x_cm and a.y_cm != b.y_cm:
        half = Fraction(context.policy.walkway_width_cm, 2)
        dx, dy = b.x_cm - a.x_cm, b.y_cm - a.y_cm
        squared = dx * dx + dy * dy
        support = Fraction(context.policy.walkway_width_cm, 2) * (abs(dx) + abs(dy))
        for px in range(0, width + 1, step):
            for py in range(0, depth + 1, step):
                along = dx * (px - a.x_cm) + dy * (py - a.y_cm)
                normal = -dy * (px - a.x_cm) + dx * (py - a.y_cm)
                if not support <= normal <= support + step * (abs(dx) + abs(dy)):
                    continue
                if (
                    compare_root_product(entrance.offset_cm, squared, along - support) > 0
                    or compare_root_product(
                        entrance.offset_cm + entrance.width_cm, squared, along + support
                    )
                    < 0
                ):
                    continue
                delta = Fraction(normal - support, squared)
                threshold = (Fraction(px) + dy * delta, Fraction(py) - dx * delta)
                if swept((px, py), threshold):
                    queue.append((px, py))
                    visited.add((px, py))
    else:
        x, y, ex, ey = _wall_basis(room, entrance.wall)
        strip = _wall_strip(
            room, entrance.wall, entrance.offset_cm, entrance.width_cm, math.ceil(half + step)
        )
        for px in range(math.ceil(strip[0] / step) * step, math.floor(strip[2]) + 1, step):
            for py in range(math.ceil(strip[1] / step) * step, math.floor(strip[3]) + 1, step):
                along = (px - x) * ex + (py - y) * ey - entrance.offset_cm
                normal = -(px - x) * ey + (py - y) * ex
                if not (
                    half <= along <= entrance.width_cm - half and half <= normal <= half + step
                ):
                    continue
                threshold = (px + (normal - half) * ey, py - (normal - half) * ex)
                if swept((px, py), threshold):
                    queue.append((px, py))
                    visited.add((px, py))
    while queue:
        point = queue.popleft()
        for dx, dy in ((step, 0), (-step, 0), (0, step), (0, -step)):
            other = point[0] + dx, point[1] + dy
            if other in visited or not (0 <= other[0] <= width and 0 <= other[1] <= depth):
                continue
            if swept(point, other):
                visited.add(other)
                queue.append(other)
    unreachable: list[str] = []
    for item in items:
        for side in context.access_sides[item.id]:
            direction = (
                item.rotation + {"front": 0, "left": 90, "back": 180, "right": 270}[side]
            ) % 360
            x0, y0, x1, y1 = item.rect
            reached = False
            for px, py in visited:
                if direction == 0:
                    aligned, gap, contact = x0 <= px <= x1, py - y1, (px, y1 + half)
                elif direction == 90:
                    aligned, gap, contact = y0 <= py <= y1, x0 - px, (x0 - half, py)
                elif direction == 180:
                    aligned, gap, contact = x0 <= px <= x1, y0 - py, (px, y0 - half)
                else:
                    aligned, gap, contact = y0 <= py <= y1, px - x1, (x1 + half, py)
                if aligned and half <= gap <= half + step and swept((px, py), contact):
                    reached = True
                    break
            if not reached:
                unreachable.append(item.id)
                break
    return [], unreachable
