"""Independent wall-restraint geometry under the suitable-fixing planning assumption."""

from roomcraft_schema import Room, WallAnchoring

from .checker import Rect, _inside, _wall_basis


def anchoring_envelope(
    room: Room,
    rect: Rect,
    rotation: int,
    requirement: WallAnchoring,
) -> Rect | None:
    """Reserve a full wall-to-item envelope on an ordinary solid wall section."""
    angle = (rotation + {"front": 0, "left": 90, "back": 180, "right": 270}[requirement.side]) % 360
    ux, uy = {0: (0, 1), 90: (-1, 0), 180: (0, -1), 270: (1, 0)}[angle]
    corners = [(x, y) for x in (rect[0], rect[2]) for y in (rect[1], rect[3])]
    for wall, (a, b) in enumerate(room.walls()):
        if a.x_cm != b.x_cm and a.y_cm != b.y_cm:
            continue  # Floor-standing attachment still requires an axis-aligned wall.
        x, y, ex, ey = _wall_basis(room, wall)
        if ux * -ey + uy * ex != -1:
            continue  # Attachment side must face outwards towards this wall.
        along = [(px - x) * ex + (py - y) * ey for px, py in corners]
        lo, hi = min(along), max(along)
        gap = min(-(px - x) * ey + (py - y) * ex for px, py in corners)
        if not (requirement.min_gap_cm <= gap <= requirement.max_gap_cm):
            continue
        length = abs(b.x_cm - a.x_cm) + abs(b.y_cm - a.y_cm)
        if lo < 0 or hi > length:
            continue
        if any(
            o.wall == wall and lo < o.offset_cm + o.width_cm and o.offset_cm < hi
            for o in room.openings
        ):
            continue
        envelope = (
            rect[0] + min(0, ux * gap),
            rect[1] + min(0, uy * gap),
            rect[2] + max(0, ux * gap),
            rect[3] + max(0, uy * gap),
        )
        if _inside(room, envelope):
            return envelope
    return None
