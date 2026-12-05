"""Independent wall-restraint reconstruction from raw coordinates and confirmations."""

from roomcraft_schema import Room, WallAnchoring, WallAnchorPermission

from .checker import Rect, _inside, _wall_basis


def anchoring_envelope(
    room: Room,
    rect: Rect,
    rotation: int,
    requirement: WallAnchoring,
    permissions: list[WallAnchorPermission],
) -> Rect | None:
    """Return a full solid wall-to-item envelope, or no valid confirmed attachment."""
    angle = (rotation + {"front": 0, "left": 90, "back": 180, "right": 270}[requirement.side]) % 360
    ux, uy = {0: (0, 1), 90: (-1, 0), 180: (0, -1), 270: (1, 0)}[angle]
    corners = [(x, y) for x in (rect[0], rect[2]) for y in (rect[1], rect[3])]
    for permission in permissions:
        x, y, ex, ey = _wall_basis(room, permission.wall)
        if ux * -ey + uy * ex != -1:
            continue  # Attachment side must face outwards towards this wall.
        along = [(px - x) * ex + (py - y) * ey for px, py in corners]
        lo, hi = min(along), max(along)
        gap = min(-(px - x) * ey + (py - y) * ex for px, py in corners)
        if not (requirement.min_gap_cm <= gap <= requirement.max_gap_cm):
            continue
        if lo < permission.offset_cm or hi > permission.offset_cm + permission.width_cm:
            continue
        if any(
            o.wall == permission.wall and lo < o.offset_cm + o.width_cm and o.offset_cm < hi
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
