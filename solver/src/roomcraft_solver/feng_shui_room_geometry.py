"""Exact geometry for soft spatial preferences.

Interprets reified CP-SAT comparisons or concrete integer measurements. This is not
part of the independent hard-fit checker and never grants fit acceptance.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import isqrt
from typing import TYPE_CHECKING

from ortools.sat.python import cp_model

from roomcraft_schema import DoorOpening, Room, WindowOpening

from .placement_polygon import _floor_root_ratio

if TYPE_CHECKING:
    from .placement_model import PlacementModel

Expr = cp_model.LinearExpr | int
Truth = cp_model.IntVar | bool
Box = tuple[Expr, Expr, Expr, Expr]
SIDE = {"front": 0, "left": 90, "back": 180, "right": 270}
VECTOR = {0: (0, 1), 90: (-1, 0), 180: (0, -1), 270: (1, 0)}


@dataclass
class _Pose:
    box: Box
    center: tuple[Expr, Expr]
    rotation: Expr


class _Logic:
    """Interpret soft comparisons; no rule satisfaction is added as a hard constraint."""

    def __init__(self, model: PlacementModel | None, bound: int) -> None:
        self.model = model
        self.bound = bound

    def truth(self, comparison: cp_model.BoundedLinearExpression | bool) -> Truth:
        if isinstance(comparison, bool):
            return (
                comparison if self.model is None else self.model.model.new_constant(int(comparison))
            )
        assert self.model is not None
        return self.model._truth(comparison)

    def all(self, terms: list[Truth]) -> Truth:
        if self.model is None:
            return all(terms)
        return self.model._all([self.truth(t) if isinstance(t, bool) else t for t in terms])

    def any(self, terms: list[Truth]) -> Truth:
        if self.model is None:
            return any(terms)
        return self.model._any([self.truth(t) if isinstance(t, bool) else t for t in terms])

    def negate(self, term: Truth) -> Truth:
        return not term if isinstance(term, bool) else term.Not()

    def maximum(self, terms: list[Expr]) -> Expr:
        if self.model is None:
            return max(terms)
        return self.model._max(terms, self.bound)


def _project(box: Box, nx: int, ny: int) -> tuple[Expr, Expr]:
    return (
        nx * box[0 if nx >= 0 else 2] + ny * box[1 if ny >= 0 else 3],
        nx * box[2 if nx >= 0 else 0] + ny * box[3 if ny >= 0 else 1],
    )


def _edge(box: Box, direction: int) -> Box:
    x0, y0, x1, y1 = box
    return {
        0: (x0, y1, x1, y1),
        90: (x0, y0, x0, y1),
        180: (x0, y0, x1, y0),
        270: (x1, y0, x1, y1),
    }[direction]


def _ceil_root_multiple(value: int, squared: int) -> int:
    floor = isqrt(value * value * squared)
    return floor + (floor * floor != value * value * squared)


def _opening_hit(logic: _Logic, room: Room, box: Box, opening: object, depth: int | None) -> Truth:
    """Actual wall-aligned strip or open-box/door-line intersection. Exact SAT thresholds."""
    a = room.outline[opening.wall]
    b = room.outline[(opening.wall + 1) % len(room.outline)]
    dx, dy = b.x_cm - a.x_cm, b.y_cm - a.y_cm
    squared = dx * dx + dy * dy
    corners = [
        (2 * (s * dx - t * dy), 2 * (s * dy + t * dx))
        for s in (opening.offset_cm, opening.offset_cm + opening.width_cm)
        for t in ((0,) if depth is None else (0, depth))
    ]
    axes = ((1, 0), (0, 1), (-dy, dx)) if depth is None else ((1, 0), (0, 1), (-dy, dx), (dx, dy))
    terms = []
    for nx, ny in axes:
        low, high = _project(box, nx, ny)
        values = [nx * x + ny * y for x, y in corners]
        origin = 2 * (nx * a.x_cm + ny * a.y_cm)
        minimum_floor = origin + _floor_root_ratio(min(values), squared)
        maximum_ceil = origin - _floor_root_ratio(-max(values), squared)
        terms.extend((logic.truth(high > minimum_floor), logic.truth(low < maximum_ceil)))
    return logic.all(terms)


def _support(
    logic: _Logic, room: Room, pose: _Pose, direction: int, gap_limit: int
) -> tuple[Truth, Truth, list[int], list[str]]:
    edge = _edge(pose.box, direction)
    vx, vy = VECTOR[direction]
    supports, windows = [], []
    supported_ids, window_ids = [], []
    for wall, a in enumerate(room.outline):
        b = room.outline[(wall + 1) % len(room.outline)]
        dx, dy = b.x_cm - a.x_cm, b.y_cm - a.y_cm
        nx, ny = -dy, dx
        if vx * nx + vy * ny >= 0:
            continue
        squared = dx * dx + dy * dy
        near_low, near_high = _project(edge, nx, ny)
        near_origin = 2 * (nx * a.x_cm + ny * a.y_cm)
        near = logic.all(
            [
                logic.truth(near_low >= near_origin),
                logic.truth(near_high <= near_origin + isqrt(4 * gap_limit**2 * squared)),
            ]
        )
        along_low, along_high = _project(edge, dx, dy)
        along_origin = 2 * (dx * a.x_cm + dy * a.y_cm)
        clear = [
            near,
            logic.truth(along_low >= along_origin),
            logic.truth(along_high <= along_origin + 2 * squared),
        ]
        for opening in room.openings:
            if opening.wall != wall:
                continue
            lower = along_origin + isqrt(4 * opening.offset_cm**2 * squared)
            upper = along_origin + _ceil_root_multiple(
                2 * (opening.offset_cm + opening.width_cm), squared
            )
            overlap = logic.all([logic.truth(along_high > lower), logic.truth(along_low < upper)])
            clear.append(logic.negate(overlap))
            if isinstance(opening, WindowOpening):
                conflict = _window_edge_near(logic, room, edge, direction, opening, gap_limit)
                windows.append(conflict)
                if isinstance(conflict, bool) and conflict:
                    window_ids.append(opening.id)
        supported = logic.all(clear)
        supports.append(supported)
        if isinstance(supported, bool) and supported:
            supported_ids.append(wall)
    return logic.any(supports), logic.negate(logic.any(windows)), supported_ids, window_ids


def _window_edge_near(
    logic: _Logic,
    room: Room,
    edge: Box,
    direction: int,
    opening: WindowOpening,
    gap_limit: int,
) -> Truth:
    """Positive-length edge intersection with the window projection and support band.

    Clip the cardinal edge's free coordinate by the wall's tangent/normal bounds. Each
    inequality is coefficient*z <= integer_expression + root_multiple*sqrt(length²).
    Cross-multiply before rounding so even a small diagonal overlap stays exact.
    """
    a = room.outline[opening.wall]
    b = room.outline[(opening.wall + 1) % len(room.outline)]
    dx, dy = b.x_cm - a.x_cm, b.y_cm - a.y_cm
    squared = dx * dx + dy * dy
    nx, ny = -dy, dx
    horizontal = direction in (0, 180)
    low, high, fixed = (edge[0], edge[2], edge[1]) if horizontal else (edge[1], edge[3], edge[0])
    tangent, tangent_fixed = (dx, dy) if horizontal else (dy, dx)
    normal, normal_fixed = (nx, ny) if horizontal else (ny, nx)
    along_origin = 2 * (dx * a.x_cm + dy * a.y_cm)
    near_origin = 2 * (nx * a.x_cm + ny * a.y_cm)
    bounds: list[tuple[int, Expr, int]] = [
        (-1, -low, 0),
        (1, high, 0),
        (-tangent, tangent_fixed * fixed - along_origin, -2 * opening.offset_cm),
        (tangent, along_origin - tangent_fixed * fixed, 2 * (opening.offset_cm + opening.width_cm)),
        (-normal, normal_fixed * fixed - near_origin, 0),
        (normal, near_origin - normal_fixed * fixed, 2 * gap_limit),
    ]
    terms = [
        logic.truth(value >= -_floor_root_ratio(root * squared, squared))
        for coefficient, value, root in bounds
        if coefficient == 0
    ]
    # Every lower bound must be strictly below every upper bound: point contact does
    # not count. Constant-axis tests above retain the inclusive near-wall threshold.
    for lower, lower_value, lower_root in bounds:
        if lower >= 0:
            continue
        for upper, upper_value, upper_root in bounds:
            if upper <= 0:
                continue
            value = upper * lower_value - lower * upper_value
            root = upper * lower_root - lower * upper_root
            terms.append(logic.truth(value > _floor_root_ratio(-root * squared, squared)))
    return logic.all(terms)


def _reference(pose: _Pose, role: str, direction: int, desk_offset: int) -> tuple[Expr, Expr]:
    if role != "desk":
        return pose.center
    # Direction points inward from the confirmed use side toward the desk.
    vx, vy = VECTOR[direction]
    use_edge = _edge(pose.box, (direction + 180) % 360)
    return (
        pose.center[0] if vx == 0 else use_edge[0] - 2 * desk_offset * vx,
        pose.center[1] if vy == 0 else use_edge[1] - 2 * desk_offset * vy,
    )


def _entrance_in_front(
    logic: _Logic, room: Room, entrance: DoorOpening, reference: tuple[Expr, Expr], direction: int
) -> Truth:
    a = room.outline[entrance.wall]
    b = room.outline[(entrance.wall + 1) % len(room.outline)]
    dx, dy = b.x_cm - a.x_cm, b.y_cm - a.y_cm
    vx, vy = VECTOR[direction]
    value = (2 * a.x_cm - reference[0]) * vx + (2 * a.y_cm - reference[1]) * vy
    numerator = (2 * entrance.offset_cm + entrance.width_cm) * (vx * dx + vy * dy)
    return logic.truth(value >= -_floor_root_ratio(numerator, dx * dx + dy * dy))


def _door_line(
    logic: _Logic,
    room: Room,
    pose: _Pose,
    direction: int,
    reference: tuple[Expr, Expr] | None = None,
) -> Truth:
    x0, y0, x1, y1 = pose.box
    width = 2 * max(p.x_cm for p in room.outline) + 2
    depth = 2 * max(p.y_cm for p in room.outline) + 2
    rx, ry = reference if reference is not None else (None, None)
    strip = {
        0: (x0, ry if ry is not None else y1, x1, depth),
        90: (-2, y0, rx if rx is not None else x0, y1),
        180: (x0, -2, x1, ry if ry is not None else y0),
        270: (rx if rx is not None else x1, y0, width, y1),
    }[direction]
    hits = []
    for opening in room.openings:
        if not isinstance(opening, DoorOpening):
            continue
        a = room.outline[opening.wall]
        b = room.outline[(opening.wall + 1) % len(room.outline)]
        parallel = a.y_cm == b.y_cm if direction in (0, 180) else a.x_cm == b.x_cm
        if not parallel:
            hits.append(_opening_hit(logic, room, strip, opening, None))
            continue
        # A parallel door exactly on the front plane still has a positive-width
        # overlap. Treat that boundary explicitly, without thickening the corridor.
        horizontal = direction in (0, 180)
        delta = (b.x_cm - a.x_cm) if horizontal else (b.y_cm - a.y_cm)
        origin = a.x_cm if horizontal else a.y_cm
        sign = 1 if delta > 0 else -1
        ends = [
            2 * (origin + sign * s)
            for s in (opening.offset_cm, opening.offset_cm + opening.width_cm)
        ]
        lo, hi = (x0, x1) if horizontal else (y0, y1)
        vx, vy = VECTOR[direction]
        edge = _edge(pose.box, direction)
        fx, fy = reference if reference is not None else (edge[0], edge[1])
        forward = (2 * a.x_cm - fx) * vx + (2 * a.y_cm - fy) * vy
        hits.append(
            logic.all(
                [
                    logic.truth(lo < max(ends)),
                    logic.truth(hi > min(ends)),
                    logic.truth(forward >= 0),
                ]
            )
        )
    return logic.negate(logic.any(hits))


def side_gap(source: Box, target: Box, direction: int) -> Expr:
    """Signed edge gap along the target's outward normal, in the boxes' units."""
    return {
        0: source[1] - target[3],
        90: target[0] - source[2],
        180: target[1] - source[3],
        270: source[0] - target[2],
    }[direction]


def _side_gap(
    logic: _Logic, source: _Pose, target: _Pose, direction: int, minimum: int, maximum: int
) -> tuple[Truth, Expr]:
    a, b = source.box, target.box
    gap = side_gap(a, b, direction)
    lo, hi = (0, 2) if direction in (0, 180) else (1, 3)
    return logic.all(
        [
            logic.truth(gap >= 2 * minimum),
            logic.truth(gap <= 2 * maximum),
            logic.truth(a[lo] < b[hi]),
            logic.truth(a[hi] > b[lo]),
        ]
    ), gap
