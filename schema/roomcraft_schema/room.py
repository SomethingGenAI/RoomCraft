"""Room schema v1: what the floor-plan editor produces and the solver consumes.

Structural checks live here (units, IDs, references, simple polygon outline,
openings fit on their wall). Whether furniture fits is NOT checked here; that
is the job of the solver and the independent checker (ROO-19).
"""

from __future__ import annotations

import math
from fractions import Fraction
from typing import Annotated, Literal

from pydantic import Field, SerializerFunctionWrapHandler, model_serializer, model_validator

from .common import (
    Cm,
    Id,
    Placement,
    Point,
    PositiveCm,
    SchemaVersion,
    StrictInt,
    StrictModel,
    footprint,
)
from .installation import WallAnchoring, WallAnchorPermission

# --- Openings ------------------------------------------------------------------


class _OpeningBase(StrictModel):
    id: Id
    wall: Annotated[
        StrictInt,
        Field(ge=0, description="Index of the wall: wall i runs from outline[i] to outline[i+1]."),
    ]
    offset_cm: Cm = Field(
        description="Physical distance along the wall from its start corner to the opening."
    )
    width_cm: PositiveCm


class DoorOpening(_OpeningBase):
    kind: Literal["door"]
    hinge: Literal["start", "end"] = Field(
        description="Which end of the opening the hinge is on, seen along the wall's direction."
    )
    swing: Literal["inward", "outward"] = Field(
        description=(
            "Inward doors reserve a 90-degree swing inside the room; "
            "outward doors reserve no indoor swing."
        )
    )


class HingedWindow(StrictModel):
    kind: Literal["inward", "outward"]
    hinge: Literal["start", "end"] = Field(
        description="Hinge end measured along the wall. A single leaf uses the full opening width."
    )


class NonSwingingWindow(StrictModel):
    kind: Literal["sliding", "fixed"]


class WindowOpening(_OpeningBase):
    kind: Literal["window"]
    sill_height_cm: Cm
    operation: Annotated[HingedWindow | NonSwingingWindow, Field(discriminator="kind")] | None = (
        Field(
            default=None,
            description="Measured operation. If omitted, the actual swing remains unknown.",
        )
    )

    @model_serializer(mode="wrap")
    def _preserve_untyped_window(self, handler: SerializerFunctionWrapHandler) -> dict:
        value = handler(self)
        if value.get("operation") is None:
            value.pop("operation", None)
        return value


Opening = Annotated[DoorOpening | WindowOpening, Field(discriminator="kind")]

# --- Other room content --------------------------------------------------------


class Obstacle(StrictModel):
    """Axis-aligned fixed obstacle, e.g. a radiator or a pillar."""

    id: Id
    kind: Literal["radiator", "pillar", "built_in", "other"]
    label: str | None = None
    x_cm: Cm
    y_cm: Cm
    w_cm: PositiveCm = Field(description="Extent along x.")
    d_cm: PositiveCm = Field(description="Extent along y.")
    height_cm: PositiveCm


class KeepFreeZone(StrictModel):
    """Area the user wants kept free of furniture, e.g. a yoga mat spot or in front of a balcony door.

    Not a physical object (unlike an obstacle): no furniture footprint may overlap it, but door
    and drawer clearances and the walkway may pass through it.
    """  # noqa: E501 (docstring is the JSON Schema description)

    id: Id
    label: str | None = Field(default=None, max_length=80)
    x_cm: Cm
    y_cm: Cm
    w_cm: PositiveCm = Field(description="Extent along x.")
    d_cm: PositiveCm = Field(description="Extent along y.")


class SlopedZone(StrictModel):
    """Sloped ceiling along one horizontal or vertical wall, rising linearly inward."""

    id: Id
    wall: Annotated[StrictInt, Field(ge=0)]
    low_height_cm: PositiveCm = Field(
        description="Ceiling height directly at the wall (knee wall)."
    )
    full_height_at_cm: PositiveCm = Field(
        description="Distance from the wall at which the ceiling reaches ceiling_height_cm."
    )


class OwnedItem(StrictModel):
    """Furniture the user already owns. The editor is the source of truth for its size and position."""  # noqa: E501 (docstring is the JSON Schema description)

    id: Id
    label: str = Field(min_length=1, max_length=80)
    w_cm: PositiveCm = Field(description="Width in the item's own frame (along its front).")
    d_cm: PositiveCm = Field(description="Depth in the item's own frame (front to back).")
    height_cm: PositiveCm
    wall_anchoring: WallAnchoring | None = None
    front_clearance_cm: Cm = Field(
        default=0, description="Free space needed in front, e.g. for wardrobe doors or drawers."
    )
    left_clearance_cm: Cm = Field(
        default=0, description="Operating space outside the local left edge."
    )
    back_clearance_cm: Cm = Field(
        default=0, description="Operating space behind the true local front."
    )
    right_clearance_cm: Cm = Field(
        default=0, description="Operating space outside the local right edge."
    )
    mode: Literal["fixed", "place_anywhere", "replace"] = Field(
        description=(
            "fixed: stays where it is; place_anywhere: solver places it; replace: not in the plan."
        )
    )
    placement: Placement | None = Field(default=None, description="Required when mode is 'fixed'.")

    @model_validator(mode="after")
    def _placement_matches_mode(self) -> OwnedItem:
        if self.mode == "fixed" and self.placement is None:
            raise ValueError(f"owned item '{self.id}': mode 'fixed' needs a placement")
        return self


# --- Room ----------------------------------------------------------------------


class Room(StrictModel):
    schema_version: SchemaVersion
    id: Id
    revision: Annotated[
        StrictInt,
        Field(
            ge=1,
            description="Incremented on every edit; plans store the revision they were made for.",
        ),
    ]
    name: str | None = Field(default=None, max_length=120)
    ceiling_height_cm: PositiveCm
    outline: list[Point] = Field(
        min_length=3,
        description=(
            "Simple polygon corners in clockwise order on screen, without repeating the "
            "closing corner. Diagonal walls are supported. Bounding box starts at (0, 0)."
        ),
    )
    openings: list[Opening] = Field(default_factory=list)
    obstacles: list[Obstacle] = Field(default_factory=list)
    sloped_zones: list[SlopedZone] = Field(default_factory=list)
    keep_free_zones: list[KeepFreeZone] = Field(
        default_factory=list, description="User-drawn areas where no furniture may stand."
    )
    owned_items: list[OwnedItem] = Field(default_factory=list)
    wall_anchor_permissions: list[WallAnchorPermission] = Field(default_factory=list)

    # -- geometry helpers (also used by the validators) --

    def walls(self) -> list[tuple[Point, Point]]:
        n = len(self.outline)
        return [(self.outline[i], self.outline[(i + 1) % n]) for i in range(n)]

    def wall_length_squared_cm2(self, index: int) -> int:
        a, b = self.walls()[index]
        return (b.x_cm - a.x_cm) ** 2 + (b.y_cm - a.y_cm) ** 2

    def wall_length_cm(self, index: int) -> int | float:
        """Display length; structural comparisons use exact squared integer lengths."""
        squared = self.wall_length_squared_cm2(index)
        whole = math.isqrt(squared)
        return whole if whole * whole == squared else math.sqrt(squared)

    def bounding_box(self) -> tuple[int, int]:
        return max(p.x_cm for p in self.outline), max(p.y_cm for p in self.outline)

    def contains_rect(self, x_cm: int, y_cm: int, dx_cm: int, dy_cm: int) -> bool:
        """True if the rectangle lies inside the outline (touching a wall counts as inside).

        Uses exact rational segment clipping for arbitrary simple polygon outlines.
        """
        x0, y0, x1, y1 = x_cm, y_cm, x_cm + dx_cm, y_cm + dy_cm
        if dx_cm <= 0 or dy_cm <= 0:
            return False
        # A wall crossing the open rectangle makes complete containment impossible.
        for a, b in self.walls():
            lo, hi = Fraction(0), Fraction(1)
            for start, change, minimum, maximum in (
                (a.x_cm, b.x_cm - a.x_cm, x0, x1),
                (a.y_cm, b.y_cm - a.y_cm, y0, y1),
            ):
                if change == 0:
                    if not minimum < start < maximum:
                        hi = lo
                        break
                else:
                    entry, leave = sorted(
                        (Fraction(minimum - start, change), Fraction(maximum - start, change))
                    )
                    lo, hi = max(lo, entry), min(hi, leave)
            if lo < hi:
                return False
        # ... so the interior is wholly inside or wholly outside; its centre decides.
        # Doubled coordinates keep the centre an integer. Ray cast towards +x.
        cx2, cy2 = x0 + x1, y0 + y1
        crossings = 0
        for a, b in self.walls():
            lo, hi = sorted((a.y_cm, b.y_cm))
            if 2 * lo <= cy2 < 2 * hi:
                crossing2 = 2 * a.x_cm + Fraction(
                    (cy2 - 2 * a.y_cm) * (b.x_cm - a.x_cm), b.y_cm - a.y_cm
                )
                if crossing2 > cx2:
                    crossings += 1
        return crossings % 2 == 1

    def all_ids(self) -> list[str]:
        return [
            *(o.id for o in self.openings),
            *(o.id for o in self.obstacles),
            *(z.id for z in self.sloped_zones),
            *(z.id for z in self.keep_free_zones),
            *(i.id for i in self.owned_items),
            *(p.id for p in self.wall_anchor_permissions),
        ]

    # -- validators --

    @model_validator(mode="after")
    def _anchor_permissions(self) -> Room:
        owned = {item.id for item in self.owned_items}
        for permission in self.wall_anchor_permissions:
            if permission.wall >= len(self.outline):
                raise ValueError("wall permission references an unknown wall")
            a, b = self.walls()[permission.wall]
            if a.x_cm != b.x_cm and a.y_cm != b.y_cm:
                raise ValueError("full-side anchoring requires a horizontal or vertical wall")
            if (permission.offset_cm + permission.width_cm) ** 2 > self.wall_length_squared_cm2(
                permission.wall
            ):
                raise ValueError("wall permission exceeds its wall span")
            if permission.owned_item_id is not None and permission.owned_item_id not in owned:
                raise ValueError("wall permission references an unknown owned item")
        return self

    @model_validator(mode="after")
    def _check_outline(self) -> Room:
        pts = self.outline
        n = len(pts)
        walls = self.walls()

        for i, (a, b) in enumerate(walls):
            if a == b:
                raise ValueError(f"wall {i} has zero length")

        for i in range(n):
            a, b = walls[i]
            _, c = walls[(i + 1) % n]
            if _orientation(a, b, c) == 0:
                raise ValueError(
                    f"corner {(i + 1) % n} is not a corner "
                    f"(walls {i} and {(i + 1) % n} are collinear)"
                )

        if min(p.x_cm for p in pts) != 0 or min(p.y_cm for p in pts) != 0:
            raise ValueError("outline must be shifted so its bounding box starts at (0, 0)")

        # Shoelace sum is positive for clockwise order in y-down screen coordinates.
        area2 = sum(
            pts[i].x_cm * pts[(i + 1) % n].y_cm - pts[(i + 1) % n].x_cm * pts[i].y_cm
            for i in range(n)
        )
        if area2 <= 0:
            raise ValueError("outline corners must be in clockwise order on screen")

        for i in range(n):
            for j in range(i + 2, n):
                if i == 0 and j == n - 1:
                    continue  # adjacent through the closing wall
                if _segments_touch(walls[i], walls[j]):
                    raise ValueError(f"walls {i} and {j} cross or touch")
        return self

    @model_validator(mode="after")
    def _check_ids_unique(self) -> Room:
        ids = self.all_ids()
        dupes = sorted({i for i in ids if ids.count(i) > 1})
        if dupes:
            raise ValueError(f"duplicate ids in room: {dupes}")
        return self

    @model_validator(mode="after")
    def _check_openings(self) -> Room:
        n = len(self.outline)
        by_wall: dict[int, list[tuple[int, int, str]]] = {}
        for o in self.openings:
            if o.wall >= n:
                raise ValueError(
                    f"opening '{o.id}': wall {o.wall} does not exist (room has {n} walls)"
                )
            if (o.offset_cm + o.width_cm) ** 2 > self.wall_length_squared_cm2(o.wall):
                raise ValueError(
                    f"opening '{o.id}' ends at {o.offset_cm + o.width_cm} cm "
                    f"which exceeds wall {o.wall}'s length"
                )
            if isinstance(o, WindowOpening) and o.sill_height_cm >= self.ceiling_height_cm:
                raise ValueError(f"window '{o.id}': sill height is not below the ceiling")
            by_wall.setdefault(o.wall, []).append((o.offset_cm, o.offset_cm + o.width_cm, o.id))
        for wall, spans in by_wall.items():
            spans.sort()
            for (_, end_a, id_a), (start_b, _, id_b) in zip(spans, spans[1:], strict=False):
                if start_b < end_a:
                    raise ValueError(f"openings '{id_a}' and '{id_b}' overlap on wall {wall}")
        return self

    @model_validator(mode="after")
    def _check_contents(self) -> Room:
        n = len(self.outline)

        for z in self.sloped_zones:
            if z.wall >= n:
                raise ValueError(f"sloped zone '{z.id}': wall {z.wall} does not exist")
            a, b = self.walls()[z.wall]
            if a.x_cm != b.x_cm and a.y_cm != b.y_cm:
                raise ValueError(
                    f"sloped zone '{z.id}': slopes on diagonal walls are not supported"
                )
            if z.low_height_cm >= self.ceiling_height_cm:
                raise ValueError(
                    f"sloped zone '{z.id}': low height must be below the ceiling height"
                )

        for ob in self.obstacles:
            if not self.contains_rect(ob.x_cm, ob.y_cm, ob.w_cm, ob.d_cm):
                raise ValueError(f"obstacle '{ob.id}' lies outside the room")
            if ob.height_cm > self.ceiling_height_cm:
                raise ValueError(f"obstacle '{ob.id}' is taller than the ceiling")

        for z in self.keep_free_zones:
            if not self.contains_rect(z.x_cm, z.y_cm, z.w_cm, z.d_cm):
                raise ValueError(f"keep-free zone '{z.id}' lies outside the room")

        for item in self.owned_items:
            if item.height_cm > self.ceiling_height_cm:
                raise ValueError(f"owned item '{item.id}' is taller than the ceiling")
            if item.placement is not None:
                dx, dy = footprint(item.w_cm, item.d_cm, item.placement.rotation)
                if not self.contains_rect(item.placement.x_cm, item.placement.y_cm, dx, dy):
                    raise ValueError(f"owned item '{item.id}' lies outside the room")
        return self


def _orientation(a: Point, b: Point, c: Point) -> int:
    return (b.x_cm - a.x_cm) * (c.y_cm - a.y_cm) - (b.y_cm - a.y_cm) * (c.x_cm - a.x_cm)


def _segments_touch(a: tuple[Point, Point], b: tuple[Point, Point]) -> bool:
    """Exact closed segment intersection, including collinear touching."""
    ax0, ax1 = sorted((a[0].x_cm, a[1].x_cm))
    ay0, ay1 = sorted((a[0].y_cm, a[1].y_cm))
    bx0, bx1 = sorted((b[0].x_cm, b[1].x_cm))
    by0, by1 = sorted((b[0].y_cm, b[1].y_cm))
    if not (ax0 <= bx1 and bx0 <= ax1 and ay0 <= by1 and by0 <= ay1):
        return False
    return (
        _orientation(a[0], a[1], b[0]) * _orientation(a[0], a[1], b[1]) <= 0
        and _orientation(b[0], b[1], a[0]) * _orientation(b[0], b[1], a[1]) <= 0
    )
