"""Plan schema v1: product selection, layout preferences, placements and verification result.

The same format is used by the agent loop, the solver, the independent checker
and the LLM-only baseline, so one checker can measure all of them (K1).
"""

from __future__ import annotations

import datetime as dt
from typing import Annotated, Literal

from pydantic import Field, model_validator

from .common import Cents, Cm, Id, PositiveCm, Rotation, SchemaVersion, StrictInt, StrictModel
from .room import Room

# --- Selection -----------------------------------------------------------------


class ProductSnapshot(StrictModel):
    """Product data as it was when the plan was made. Prices change; plans stay reproducible."""

    w_cm: PositiveCm
    d_cm: PositiveCm
    height_cm: PositiveCm
    price_cents: Cents
    price_checked_at: dt.date


class CatalogueItem(StrictModel):
    id: Id
    source: Literal["catalogue"]
    product_id: Id
    snapshot: ProductSnapshot
    role: Literal["must_have", "optional"]
    priority: Annotated[
        StrictInt,
        Field(
            ge=1,
            description="1 = most important. The revision rule drops the highest number first.",
        ),
    ]
    pinned: bool = False


class OwnedRef(StrictModel):
    """Reference to an owned item in the room. Its size and position come from the room."""

    id: Id
    source: Literal["owned"]
    owned_item_id: Id


PlanItem = Annotated[CatalogueItem | OwnedRef, Field(discriminator="source")]

# --- Layout preferences (soft constraints set by the agent) --------------------


class Preference(StrictModel):
    type: Literal["near", "far_from", "facing", "against_wall"]
    item: Id = Field(description="Plan item the preference is about.")
    target: Id | None = Field(
        default=None,
        description=(
            "Plan item, opening or obstacle id. "
            "Required for near/far_from/facing; empty for against_wall."
        ),
    )
    weight: Annotated[StrictInt, Field(ge=1, le=5)]

    @model_validator(mode="after")
    def _target_matches_type(self) -> Preference:
        if self.type == "against_wall" and self.target is not None:
            raise ValueError("against_wall takes no target")
        if self.type != "against_wall" and self.target is None:
            raise ValueError(f"{self.type} needs a target")
        return self


# --- Placements ----------------------------------------------------------------


class ItemPlacement(StrictModel):
    item: Id
    x_cm: Cm = Field(description="Left edge of the footprint after rotation.")
    y_cm: Cm = Field(description="Top edge of the footprint after rotation.")
    rotation: Rotation


# --- Verification --------------------------------------------------------------

ViolationCode = Literal[
    "OUT_OF_ROOM",
    "ITEM_OVERLAP",
    "OBSTACLE_OVERLAP",
    "DOOR_SWING_BLOCKED",
    "CLEARANCE_BLOCKED",
    "WINDOW_BLOCKED",
    "CEILING_TOO_LOW",
    "NO_WALKWAY",
    "OVER_BUDGET",
    "MISSING_MUST_HAVE",
    "UNPLACED_ITEM",
]


class Violation(StrictModel):
    """Structured finding. User-facing text is written from these numbers, never generated."""

    code: ViolationCode
    items: list[Id] = Field(default_factory=list)
    target: Id | None = Field(
        default=None, description="Opening, obstacle or item the violation is against."
    )
    amount_cm: Cm | None = Field(
        default=None, description="E.g. how far a wardrobe reaches into a door swing."
    )
    amount_cents: Cents | None = Field(
        default=None, description="E.g. how far the plan is over budget."
    )


class Verification(StrictModel):
    passed: bool
    checker_version: str = Field(min_length=1)
    checked_at: dt.datetime
    total_cents: Cents
    violations: list[Violation] = Field(default_factory=list)

    @model_validator(mode="after")
    def _passed_iff_no_violations(self) -> Verification:
        if self.passed == bool(self.violations):
            raise ValueError("passed must be true exactly when there are no violations")
        return self


# --- Plan ----------------------------------------------------------------------


class Plan(StrictModel):
    schema_version: SchemaVersion
    id: Id
    room_id: Id
    room_revision: Annotated[StrictInt, Field(ge=1)]
    catalogue_snapshot: str = Field(
        min_length=1,
        description="Identifies the catalogue version used (format: see docs/decisions.md).",
    )
    budget_cents: Cents
    items: list[PlanItem]
    preferences: list[Preference] = Field(default_factory=list)
    placements: list[ItemPlacement] = Field(default_factory=list)
    verification: Verification | None = Field(
        default=None, description="Empty until the plan has been checked."
    )

    @model_validator(mode="after")
    def _check_references(self) -> Plan:
        ids = [i.id for i in self.items]
        dupes = sorted({i for i in ids if ids.count(i) > 1})
        if dupes:
            raise ValueError(f"duplicate plan item ids: {dupes}")
        known = set(ids)

        placed = [p.item for p in self.placements]
        for item in placed:
            if item not in known:
                raise ValueError(f"placement for unknown item '{item}'")
        twice = sorted({i for i in placed if placed.count(i) > 1})
        if twice:
            raise ValueError(f"items placed more than once: {twice}")

        for pref in self.preferences:
            if pref.item not in known:
                raise ValueError(f"preference for unknown item '{pref.item}'")

        for v in self.verification.violations if self.verification else []:
            for item in v.items:
                if item not in known:
                    raise ValueError(f"violation refers to unknown item '{item}'")
        return self


def check_plan_against_room(plan: Plan, room: Room) -> list[str]:
    """Cross-document checks that need both files. Returns problems; empty means consistent.

    Does not check geometry or fit; that is the independent checker's job.
    """
    problems: list[str] = []
    if plan.room_id != room.id:
        problems.append(f"plan is for room '{plan.room_id}', not '{room.id}'")
    if plan.room_revision != room.revision:
        problems.append(
            f"plan was made for room revision {plan.room_revision}, room is at {room.revision}"
        )

    owned = {o.id: o for o in room.owned_items}
    referenced = {i.owned_item_id: i.id for i in plan.items if isinstance(i, OwnedRef)}
    for owned_id in referenced:
        if owned_id not in owned:
            problems.append(f"plan refers to owned item '{owned_id}', which is not in the room")
        elif owned[owned_id].mode == "replace":
            problems.append(f"owned item '{owned_id}' is marked for replacement but is in the plan")
    for o in room.owned_items:
        if o.mode != "replace" and o.id not in referenced:
            problems.append(f"owned item '{o.id}' must be kept but is missing from the plan")

    placements = {p.item: p for p in plan.placements}
    for owned_id, item_id in referenced.items():
        o = owned.get(owned_id)
        if o is None or o.mode != "fixed" or o.placement is None:
            continue
        p = placements.get(item_id)
        if p is not None and (p.x_cm, p.y_cm, p.rotation) != (
            o.placement.x_cm,
            o.placement.y_cm,
            o.placement.rotation,
        ):
            problems.append(f"fixed owned item '{owned_id}' was moved")

    targets = (
        {i.id for i in plan.items} | {o.id for o in room.openings} | {o.id for o in room.obstacles}
    )
    for pref in plan.preferences:
        if pref.target is not None and pref.target not in targets:
            problems.append(
                f"preference target '{pref.target}' is not an item, opening or obstacle"
            )
    for v in plan.verification.violations if plan.verification else []:
        if v.target is not None and v.target not in targets | {z.id for z in room.sloped_zones}:
            problems.append(f"violation target '{v.target}' does not exist")
    return problems
