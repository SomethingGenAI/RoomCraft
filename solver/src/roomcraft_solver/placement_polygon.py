"""Exact CP-SAT containment and diagonal opening reservations. Solver-private geometry.

Integer polygon vertices, integer furniture edges, and doubled access-square edges
remain exact. Irrational wall lengths only occur in static opening thresholds; floor
and ceiling are calculated with integer square roots, never a floating tolerance.
"""

from __future__ import annotations

from math import isqrt

from ortools.sat.python import cp_model

from roomcraft_schema import Point, Room

Expr = cp_model.LinearExpr | int
Box = tuple[Expr, Expr, Expr, Expr]
Vertex = tuple[int, int]


def _cross(a: Vertex, b: Vertex, c: Vertex) -> int:
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def convex_corners(room: Room) -> list[Point]:
    """Clockwise screen-coordinate outlines turn right at usable room corners."""
    points = [(p.x_cm, p.y_cm) for p in room.outline]
    return [
        corner
        for i, corner in enumerate(room.outline)
        if _cross(points[i - 1], points[i], points[(i + 1) % len(points)]) > 0
    ]


def _triangles(points: list[Vertex]) -> list[tuple[Vertex, Vertex, Vertex]]:
    remaining = list(points)
    result = []
    while len(remaining) > 3:
        for index, b in enumerate(remaining):
            a, c = remaining[index - 1], remaining[(index + 1) % len(remaining)]
            if _cross(a, b, c) <= 0:
                continue
            if any(
                p not in (a, b, c)
                and _cross(a, b, p) >= 0
                and _cross(b, c, p) >= 0
                and _cross(c, a, p) >= 0
                for p in remaining
            ):
                continue
            result.append((a, b, c))
            del remaining[index]
            break
        else:
            raise ValueError("simple polygon could not be triangulated")
    result.append(tuple(remaining))
    return result


def _floor_root_ratio(numerator: int, squared_length: int) -> int:
    """floor(numerator / sqrt(squared_length)) with exact signs/boundaries."""
    magnitude = abs(numerator)
    lower = isqrt(magnitude * magnitude // squared_length)
    if numerator >= 0:
        return lower
    return -lower if lower * lower * squared_length == magnitude * magnitude else -lower - 1


def _projection(box: Box, nx: int, ny: int) -> tuple[Expr, Expr]:
    low = nx * box[0 if nx >= 0 else 2] + ny * box[1 if ny >= 0 else 3]
    high = nx * box[2 if nx >= 0 else 0] + ny * box[3 if ny >= 0 else 1]
    return low, high


class PolygonPlacement:
    """Additional constraints only for rooms containing diagonal walls."""

    def __init__(self, model: cp_model.CpModel, room: Room) -> None:
        self.model = model
        self.points = [(p.x_cm, p.y_cm) for p in room.outline]
        self.triangles = _triangles(self.points)
        self.serial = 0

    def _choice(self) -> cp_model.IntVar:
        self.serial += 1
        return self.model.new_bool_var(f"polygon_{self.serial}")

    def _one_separation(self, comparisons: list[cp_model.BoundedLinearExpression | bool]) -> None:
        choices = []
        for comparison in comparisons:
            active = self._choice()
            self.model.add(comparison).only_enforce_if(active)
            choices.append(active)
        self.model.add_bool_or(choices)

    def contain(self, box: Box, scale: int = 1) -> None:
        """A rectangle centre is inside and no wall crosses its open interior."""
        cx, cy = box[0] + box[2], box[1] + box[3]
        choices = []
        for triangle in self.triangles:
            active = self._choice()
            choices.append(active)
            for a, b in zip(triangle, triangle[1:] + triangle[:1], strict=True):
                expression = (b[0] - a[0]) * (cy - 2 * scale * a[1]) - (b[1] - a[1]) * (
                    cx - 2 * scale * a[0]
                )
                self.model.add(expression >= 0).only_enforce_if(active)
        self.model.add_bool_or(choices)
        for a, b in zip(self.points, self.points[1:] + self.points[:1], strict=True):
            nx, ny = a[1] - b[1], b[0] - a[0]
            low, high = _projection(box, nx, ny)
            wall = scale * (nx * a[0] + ny * a[1])
            self._one_separation(
                [
                    box[2] <= scale * min(a[0], b[0]),
                    box[0] >= scale * max(a[0], b[0]),
                    box[3] <= scale * min(a[1], b[1]),
                    box[1] >= scale * max(a[1], b[1]),
                    high <= wall,
                    low >= wall,
                ]
            )

    def exclude_opening(self, box: Box, wall: int, offset: int, width: int, depth: int) -> None:
        """Separate an axis-aligned box from the true wall-aligned opening rectangle."""
        a, b = self.points[wall], self.points[(wall + 1) % len(self.points)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        squared = dx * dx + dy * dy
        comparisons = []
        for nx, ny in ((1, 0), (0, 1), (dx, dy), (-dy, dx)):
            low, high = _projection(box, nx, ny)
            along, inward = nx * dx + ny * dy, -nx * dy + ny * dx
            lo_num = along * (offset if along >= 0 else offset + width) + min(0, inward * depth)
            hi_num = along * (offset + width if along >= 0 else offset) + max(0, inward * depth)
            origin = nx * a[0] + ny * a[1]
            minimum = origin + _floor_root_ratio(lo_num, squared)
            maximum = origin - _floor_root_ratio(-hi_num, squared)
            comparisons.extend((high <= minimum, low >= maximum))
        self._one_separation(comparisons)

    def opening_target(self, wall: int, offset: int, width: int) -> tuple[int, int]:
        """Rounded doubled centre for a SOFT preference only; never a fit predicate."""
        a, b = self.points[wall], self.points[(wall + 1) % len(self.points)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        squared = dx * dx + dy * dy
        along_twice = 2 * offset + width
        return (
            2 * a[0] + _floor_root_ratio(along_twice * dx, squared),
            2 * a[1] + _floor_root_ratio(along_twice * dy, squared),
        )
