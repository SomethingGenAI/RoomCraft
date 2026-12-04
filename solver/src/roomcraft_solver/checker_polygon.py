"""Independent exact checks for diagonal polygons and wall-aligned opening strips.

Consumes raw schema coordinates, never solver triangles or geometry helpers.
Fractions also cover diagonal entrance threshold sweeps between grid centres.
"""

from fractions import Fraction

from roomcraft_schema import Room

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
