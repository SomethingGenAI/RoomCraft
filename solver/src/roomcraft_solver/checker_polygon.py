"""Independent exact checks for diagonal polygons and wall-aligned opening strips.

Consumes raw schema coordinates, never solver triangles or geometry helpers.
Fractions also cover diagonal entrance threshold sweeps between grid centres.
"""

from dataclasses import dataclass
from fractions import Fraction
from typing import Literal

from roomcraft_schema import DoorOpening, Room, WindowOpening

Scalar = int | float | Fraction
Rect = tuple[Scalar, Scalar, Scalar, Scalar]


def compare_root_product(value: Scalar, squared: int, other: Scalar) -> int:
    """Compare value * sqrt(squared) with other without approximating the root."""
    left, right = Fraction(value), Fraction(other)
    if left < 0 <= right or left <= 0 < right:
        return -1
    if right < 0 <= left or right <= 0 < left:
        return 1
    difference = left * left * squared - right * right
    sign = (difference > 0) - (difference < 0)
    return -sign if left < 0 else sign


def inside_polygon(room: Room, rectangle: Rect) -> bool:
    """No boundary crosses the open box, whose centre has odd ray parity."""
    x0, y0, x1, y1 = (Fraction(value) for value in rectangle)
    if x0 >= x1 or y0 >= y1:
        return False
    edges = list(zip(room.outline, room.outline[1:] + room.outline[:1], strict=True))
    for a, b in edges:
        if (
            max(a.x_cm, b.x_cm) <= x0
            or min(a.x_cm, b.x_cm) >= x1
            or max(a.y_cm, b.y_cm) <= y0
            or min(a.y_cm, b.y_cm) >= y1
        ):
            continue
        nx, ny = a.y_cm - b.y_cm, b.x_cm - a.x_cm
        values = [nx * x + ny * y for x in (x0, x1) for y in (y0, y1)]
        wall = nx * a.x_cm + ny * a.y_cm
        if min(values) < wall < max(values):
            return False
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    crossings = 0
    for a, b in edges:
        if (a.y_cm <= cy < b.y_cm) or (b.y_cm <= cy < a.y_cm):
            intersection = a.x_cm + (cy - a.y_cm) * Fraction(b.x_cm - a.x_cm, b.y_cm - a.y_cm)
            if intersection > cx:
                crossings += 1
    return bool(crossings % 2)


def opening_overlaps(
    room: Room, rect: Rect, wall: int, offset: int, width: int, depth: int
) -> bool:
    """Positive-area intersection with the actual oriented opening reservation."""
    a, b = room.outline[wall], room.outline[(wall + 1) % len(room.outline)]
    dx, dy = b.x_cm - a.x_cm, b.y_cm - a.y_cm
    squared = dx * dx + dy * dy
    corners = [(Fraction(x), Fraction(y)) for x in (rect[0], rect[2]) for y in (rect[1], rect[3])]
    # Every strip vertex is A + (along * tangent + inward * normal) / sqrt(squared).
    numerators = [
        (s * dx - t * dy, s * dy + t * dx) for s in (offset, offset + width) for t in (0, depth)
    ]
    for nx, ny in ((1, 0), (0, 1), (-dy, dx), (dx, dy)):
        projection = [nx * (x - a.x_cm) + ny * (y - a.y_cm) for x, y in corners]
        strip = [nx * vx + ny * vy for vx, vy in numerators]
        if (
            compare_root_product(max(projection), squared, min(strip)) <= 0
            or compare_root_product(min(projection), squared, max(strip)) >= 0
        ):
            return False
    return True


# In the door's coordinate frame, the hinge offset introduces sqrt(wall length²).
# Keep projections exact so contact at the edge of the swing is allowed.
Radical = tuple[Fraction, Fraction]


def _radical_compare(left: Radical, right: Radical, squared: int) -> int:
    return compare_root_product(left[1] - right[1], squared, right[0] - left[0])


def _swing_intersects_segment(
    along: Radical, inward: int, step_along: int, step_inward: int, squared: int, radius: int
) -> bool:
    """Clip the segment to the open quadrant and check its nearest point to the hinge."""
    zero = (Fraction(0), Fraction(0))
    low, high = zero, (Fraction(1), Fraction(0))
    for origin, step in ((along, step_along), ((Fraction(inward), Fraction(0)), step_inward)):
        if step == 0:
            if _radical_compare(origin, zero, squared) <= 0:
                return False
            continue
        boundary = (-origin[0] / step, -origin[1] / step)
        if step > 0 and _radical_compare(boundary, low, squared) > 0:
            low = boundary
        elif step < 0 and _radical_compare(boundary, high, squared) < 0:
            high = boundary

    if _radical_compare(low, high, squared) >= 0:
        return False

    norm = step_along**2 + step_inward**2
    nearest = (
        -(along[0] * step_along + inward * step_inward) / norm,
        -along[1] * step_along / norm,
    )
    if _radical_compare(nearest, low, squared) < 0:
        nearest = low
    elif _radical_compare(nearest, high, squared) > 0:
        nearest = high

    u, su = along[0] + nearest[0] * step_along, along[1] + nearest[1] * step_along
    v, sv = inward + nearest[0] * step_inward, nearest[1] * step_inward
    distance_squared = (u * u + v * v + squared * (su * su + sv * sv), 2 * (u * su + v * sv))
    return (
        _radical_compare(distance_squared, (Fraction(radius**2 * squared), Fraction(0)), squared)
        < 0
    )


@dataclass(frozen=True)
class _InwardSwing:
    origin: tuple[int, int]
    tangent: tuple[int, int]
    squared: int
    direction: int
    hinge_offset: int
    width: int

    @classmethod
    def from_opening(
        cls, room: Room, opening: DoorOpening | WindowOpening, hinge: Literal["start", "end"]
    ) -> "_InwardSwing":
        a, b = room.walls()[opening.wall]
        dx, dy = b.x_cm - a.x_cm, b.y_cm - a.y_cm
        at_start = hinge == "start"
        return cls(
            (a.x_cm, a.y_cm),
            (dx, dy),
            dx * dx + dy * dy,
            1 if at_start else -1,
            opening.offset_cm if at_start else opening.offset_cm + opening.width_cm,
            opening.width_cm,
        )

    def intersects_segment(self, start: tuple[int, int], end: tuple[int, int]) -> bool:
        dx, dy = self.tangent
        px, py = start[0] - self.origin[0], start[1] - self.origin[1]
        qx, qy = end[0] - start[0], end[1] - start[1]
        return _swing_intersects_segment(
            (
                Fraction(self.direction * (px * dx + py * dy)),
                Fraction(-self.direction * self.hinge_offset),
            ),
            -px * dy + py * dx,
            self.direction * (qx * dx + qy * dy),
            -qx * dy + qy * dx,
            self.squared,
            self.width,
        )

    def contains_sample_in(self, rect: tuple[int, int, int, int]) -> bool:
        # Handles a rectangle enclosing the entire sector: its edges can miss the swing.
        dx, dy = self.tangent
        inward = Fraction(self.width, 4)
        along = self.hinge_offset + self.direction * inward
        sample = (
            (Fraction(self.origin[0]), (along * dx - inward * dy) / self.squared),
            (Fraction(self.origin[1]), (along * dy + inward * dx) / self.squared),
        )
        return all(
            _radical_compare(point, (Fraction(lower), Fraction(0)), self.squared) > 0
            and _radical_compare(point, (Fraction(upper), Fraction(0)), self.squared) < 0
            for point, lower, upper in zip(sample, rect[:2], rect[2:], strict=True)
        )


def door_sweep_crosses_wall(room: Room, door: DoorOpening) -> bool:
    """Check the physical 90-degree swing against the room perimeter."""
    swing = _InwardSwing.from_opening(room, door, door.hinge)
    return any(
        swing.intersects_segment((p.x_cm, p.y_cm), (q.x_cm, q.y_cm))
        for wall, (p, q) in enumerate(room.walls())
        if wall != door.wall
    )


def inward_sweep_overlaps(
    room: Room,
    opening: DoorOpening | WindowOpening,
    hinge: Literal["start", "end"],
    rect: tuple[int, int, int, int],
) -> bool:
    """Check positive-area intersection with a 90-degree inward swing."""
    swing = _InwardSwing.from_opening(room, opening, hinge)
    x0, y0, x1, y1 = rect
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    return any(
        swing.intersects_segment(start, end)
        for start, end in zip(corners, corners[1:] + corners[:1], strict=True)
    ) or swing.contains_sample_in(rect)
