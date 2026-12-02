"""Sound selection diagnostics. The independent checker does not import this module."""

from fractions import Fraction
from itertools import combinations

from roomcraft_schema import DoorOpening, Room, VerificationContext, Violation


def entrance_conflict(room: Room, context: VerificationContext) -> Violation | None:
    """Prove inadequate doorway width or standing height without furniture placement.

    For axis-aligned entrances, maximise a conservative roof-height bound over every
    continuous threshold position. Ignoring obstacles and partially covering roof bands
    can only overestimate headroom. Diagonal entrances retain the full checker path.
    """
    door = next(
        o for o in room.openings if isinstance(o, DoorOpening) and o.id == context.entrance_id
    )
    width = context.policy.walkway_width_cm
    if door.width_cm < width:
        return Violation(code="NO_WALKWAY", target=door.id, amount_cm=width - door.width_cm)
    height = context.policy.standing_headroom_cm
    if height is None:
        return None
    if room.ceiling_height_cm < height:
        return Violation(
            code="CEILING_TOO_LOW", target=door.id, amount_cm=height - room.ceiling_height_cm
        )
    a, b = room.walls()[door.wall]
    if a.x_cm != b.x_cm and a.y_cm != b.y_cm:
        return None
    ex, ey = _axis(a.x_cm, a.y_cm, b.x_cm, b.y_cm)
    half = Fraction(width, 2)
    # The centre lies half a walkway inside the wall, with t measured along it.
    cx, cy = Fraction(a.x_cm) - ey * half, Fraction(a.y_cm) + ex * half
    lo, hi = Fraction(door.offset_cm) + half, Fraction(door.offset_cm + door.width_cm) - half
    lines: list[tuple[Fraction, Fraction]] = []
    for zone in room.sloped_zones:
        za, zb = room.walls()[zone.wall]
        zx, zy = _axis(za.x_cm, za.y_cm, zb.x_cm, zb.y_cm)
        # Only use bands whose full longitudinal span covers every possible square.
        along0 = (cx - za.x_cm) * zx + (cy - za.y_cm) * zy
        along_rate = ex * zx + ey * zy
        endpoints = [along0 + along_rate * t for t in (lo, hi)]
        length = abs(zb.x_cm - za.x_cm) + abs(zb.y_cm - za.y_cm)
        if min(endpoints) - half < 0 or max(endpoints) + half > length:
            continue
        nearest = -(cx - za.x_cm) * zy + (cy - za.y_cm) * zx - half
        rate = -ex * zy + ey * zx
        if min(nearest + rate * t for t in (lo, hi)) < 0:
            # A concave outline may also have interior floor behind another wall.
            # That wall's roof band cannot be extrapolated into the other region.
            continue
        rise = Fraction(room.ceiling_height_cm - zone.low_height_cm, zone.full_height_at_cm)
        lines.append((rise * rate, Fraction(zone.low_height_cm) + rise * nearest))
    if not lines:
        return None
    # Each included band is affine, capped at full height. Its nearest edge is
    # nonnegative throughout the interval, so no knee-height clipping is needed.
    candidates = {lo, hi}
    for rate, intercept in lines:
        if rate:
            candidates.add((room.ceiling_height_cm - intercept) / rate)
    for (ar, ai), (br, bi) in combinations(lines, 2):
        if ar != br:
            candidates.add((bi - ai) / (ar - br))
    best = max(
        min(Fraction(room.ceiling_height_cm), *(rate * t + intercept for rate, intercept in lines))
        for t in candidates
        if lo <= t <= hi
    )
    if best >= height:
        return None
    shortfall = Fraction(height) - best
    return Violation(
        code="CEILING_TOO_LOW",
        target=door.id,
        amount_cm=-(-shortfall.numerator // shortfall.denominator),
    )


def _axis(ax: int, ay: int, bx: int, by: int) -> tuple[int, int]:
    return (1 if bx > ax else -1 if bx < ax else 0, 1 if by > ay else -1 if by < ay else 0)
