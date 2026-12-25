"""Plan schema v1: product selection, layout preferences, placements and verification result.

The same format is used by the agent loop, the solver, the independent checker
and the LLM-only baseline, so one checker can measure all of them (K1).
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from typing import TYPE_CHECKING, Annotated, Literal

from pydantic import AwareDatetime, Field, model_validator

from .commerce import DeliverySummary, PurchaseLine
from .common import Cents, Cm, Id, PositiveCm, Rotation, SchemaVersion, StrictInt, StrictModel
from .installation import WallAnchoring
from .room import Room

if TYPE_CHECKING:
    from .checking import VerificationContext

# --- Selection -----------------------------------------------------------------


class ProductSnapshot(StrictModel):
    """Product data as it was when the plan was made. Prices change; plans stay reproducible."""

    w_cm: PositiveCm
    d_cm: PositiveCm
    height_cm: PositiveCm
    wall_anchoring: WallAnchoring | None = None
    front_clearance_cm: Cm = Field(
        description="Free space needed in front, e.g. for doors or drawers. 0 if none."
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
    price_cents: Cents
    delivery_mode: Literal["per_item", "order"] = "per_item"
    delivery_fee_cents: Cents = Field(
        description=(
            "Per-item fee in legacy mode. Must be zero in order mode; "
            "the trusted order quotation then supplies delivery charges."
        )
    )
    price_checked_at: dt.date
    purchase_lines: list[PurchaseLine] = Field(default_factory=list, max_length=33)

    @model_validator(mode="after")
    def _delivery_mode(self) -> ProductSnapshot:
        if self.delivery_mode == "order" and self.delivery_fee_cents:
            raise ValueError("order-priced snapshots must not also contain a per-item fee")
        if self.purchase_lines:
            if len(self.purchase_lines) < 2:
                raise ValueError(
                    "an assembly requires its base and at least one additional purchase"
                )
            if self.delivery_mode != "order":
                raise ValueError("assemblies require order delivery")
            ids = [line.product_id for line in self.purchase_lines]
            if len(ids) != len(set(ids)):
                raise ValueError("assembly purchase SKUs must be unique; use quantities")
            if self.price_cents != sum(
                line.quantity * line.unit_price_cents for line in self.purchase_lines
            ):
                raise ValueError("assembly price must include every purchased unit")
            if self.price_checked_at != min(line.price_checked_at for line in self.purchase_lines):
                raise ValueError("assembly price date must identify its oldest source observation")
        return self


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
            description=(
                "1 = most important. Unique within a plan. "
                "The revision rule drops the optional item with the highest number first."
            ),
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
    type: Literal[
        "near",
        "far_from",
        "facing",
        "against_wall",
        "in_corner",
        "beside_left",
        "beside_right",
        "long_side_against_wall",
        "side_light",
    ] = Field(
        description=(
            "Soft spatial relation. beside_left and beside_right place the item alongside "
            "the target from the perspective of someone facing in the target's front direction."
        )
    )
    item: Id = Field(description="Plan item the preference is about.")
    target: Id | None = Field(
        default=None,
        description=(
            "Another plan item for beside_left or beside_right. A plan item, opening or "
            "obstacle for near, far_from or facing. A window for side_light. "
            "Empty for against_wall, long_side_against_wall and in_corner."
        ),
    )
    wall_side: Literal["left", "right", "top", "bottom"] | None = Field(
        default=None,
        description="Requested room side on the floor plan, only for wall preferences.",
    )
    weight: Annotated[StrictInt, Field(ge=1, le=5)]

    @property
    def requires_item_target(self) -> bool:
        return self.type in ("beside_left", "beside_right")

    @model_validator(mode="after")
    def _target_matches_type(self) -> Preference:
        if self.wall_side is not None and self.type not in (
            "against_wall",
            "long_side_against_wall",
        ):
            raise ValueError("wall_side requires a wall preference")
        if self.type in ("against_wall", "long_side_against_wall", "in_corner"):
            if self.target is not None:
                raise ValueError(f"{self.type} takes no target")
        elif self.target is None:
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
    "KEEP_FREE_BLOCKED",
    "DOOR_SWING_BLOCKED",
    "CLEARANCE_BLOCKED",
    "WINDOW_BLOCKED",
    "CEILING_TOO_LOW",
    "ANCHOR_WALL_UNAVAILABLE",
    "INSTALLATION_CLEARANCE_BLOCKED",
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
    checked_at: AwareDatetime
    input_hash: str = Field(
        pattern=r"^sha256:[0-9a-f]{64}$",
        description="compute_input_hash() of the room and plan inputs this result was made for.",
    )
    context_hash: str | None = Field(
        default=None,
        pattern=r"^sha256:[0-9a-f]{64}$",
        description="Trusted verification context identity. Legacy records require rechecking.",
    )
    total_cents: Cents = Field(
        description="Product prices plus order charges or legacy per-item delivery."
    )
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
    delivery: DeliverySummary | None = Field(
        default=None,
        description="Order-level delivery. None retains legacy per-item snapshot fees.",
    )
    items: list[PlanItem]
    preferences: list[Preference] = Field(default_factory=list)
    placements: list[ItemPlacement] = Field(default_factory=list)
    verification: Verification | None = Field(
        default=None, description="Empty until the plan has been checked."
    )

    def total_cents(self) -> int:
        """Product prices plus order delivery, or explicit legacy per-item fees."""
        if self.delivery is not None:
            return sum(
                i.snapshot.price_cents for i in self.items if isinstance(i, CatalogueItem)
            ) + sum(order.fee_cents for order in self.delivery.orders)
        if any(
            i.snapshot.delivery_mode == "order" for i in self.items if isinstance(i, CatalogueItem)
        ):
            raise ValueError("order-priced products need a delivery quotation before totalling")
        return sum(
            i.snapshot.price_cents + i.snapshot.delivery_fee_cents
            for i in self.items
            if isinstance(i, CatalogueItem)
        )

    @model_validator(mode="after")
    def _check_references(self) -> Plan:
        ids = [i.id for i in self.items]
        dupes = sorted({i for i in ids if ids.count(i) > 1})
        if dupes:
            raise ValueError(f"duplicate plan item ids: {dupes}")
        known = set(ids)
        if self.delivery is not None:
            catalogue_ids = {i.id for i in self.items if isinstance(i, CatalogueItem)}
            delivered = {item for order in self.delivery.orders for item in order.item_ids}
            if self.delivery.fulfilment_mode == "self_transport":
                subtotal = sum(
                    i.snapshot.price_cents for i in self.items if isinstance(i, CatalogueItem)
                )
                if self.delivery.product_subtotal_cents != subtotal:
                    raise ValueError("self-transport subtotal must match the complete selection")
            elif delivered != catalogue_ids:
                raise ValueError("delivery must cover every selected catalogue item exactly once")
            if self.delivery.fulfilment_mode == "delivery" and any(
                i.snapshot.delivery_fee_cents for i in self.items if isinstance(i, CatalogueItem)
            ):
                raise ValueError("order delivery cannot also charge legacy per-item delivery fees")
            if self.delivery.fulfilment_mode == "delivery" and any(
                i.snapshot.delivery_mode != "order"
                for i in self.items
                if isinstance(i, CatalogueItem)
            ):
                raise ValueError(
                    "order delivery requires explicitly order-priced product snapshots"
                )

        owned_refs = [i.owned_item_id for i in self.items if isinstance(i, OwnedRef)]
        twice_owned = sorted({o for o in owned_refs if owned_refs.count(o) > 1})
        if twice_owned:
            raise ValueError(f"owned items referenced more than once: {twice_owned}")

        placed = [p.item for p in self.placements]
        for item in placed:
            if item not in known:
                raise ValueError(f"placement for unknown item '{item}'")
        twice = sorted({i for i in placed if placed.count(i) > 1})
        if twice:
            raise ValueError(f"items placed more than once: {twice}")

        priorities = [i.priority for i in self.items if isinstance(i, CatalogueItem)]
        tied = sorted({p for p in priorities if priorities.count(p) > 1})
        if tied:
            raise ValueError(f"catalogue items share priorities {tied}; priorities must be unique")

        for pref in self.preferences:
            if pref.item not in known:
                raise ValueError(f"preference for unknown item '{pref.item}'")
            if pref.requires_item_target and (pref.target not in known or pref.target == pref.item):
                raise ValueError(f"{pref.type} requires another plan item as target")

        for v in self.verification.violations if self.verification else []:
            for item in v.items:
                if item not in known:
                    raise ValueError(f"violation refers to unknown item '{item}'")
        return self

    @model_validator(mode="after")
    def _check_verification_matches_plan(self) -> Plan:
        v = self.verification
        if v is None:
            return self
        if v.total_cents != self.total_cents():
            raise ValueError(
                f"verification total is {v.total_cents} cents, "
                f"but the items add up to {self.total_cents()}"
            )
        if v.passed:
            unplaced = sorted({i.id for i in self.items} - {p.item for p in self.placements})
            if unplaced:
                raise ValueError(f"verification passed but items are not placed: {unplaced}")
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
        if pref.type == "side_light" and not any(
            o.kind == "window" and o.id == pref.target for o in room.openings
        ):
            problems.append("side_light requires a window target")
        elif pref.target is not None and pref.target not in targets:
            problems.append(
                f"preference target '{pref.target}' is not an item, opening or obstacle"
            )
    for v in plan.verification.violations if plan.verification else []:
        zones = {z.id for z in room.sloped_zones} | {z.id for z in room.keep_free_zones}
        if v.target is not None and v.target not in targets | zones:
            problems.append(f"violation target '{v.target}' does not exist")
    return problems


# --- Is the verification still valid? -------------------------------------------


def compute_input_hash(plan: Plan, room: Room) -> str:
    """Hash of everything a verification result depends on.

    Covers the whole room and the plan's room id/revision, catalogue snapshot, budget,
    items (incl. pins and product snapshots) and placements. Preferences are left out:
    they steer the solver but do not change whether a layout fits.
    """
    data = {
        "room": room.model_dump(mode="json"),
        "plan": plan.model_dump(
            mode="json",
            include={
                "room_id",
                "room_revision",
                "catalogue_snapshot",
                "budget_cents",
                "items",
                "placements",
            },
        ),
    }
    if plan.delivery is not None:
        data["plan"]["delivery"] = plan.delivery.model_dump(mode="json")
    # Optional installation additions do not invalidate historical plans when absent.
    if not data["room"]["wall_anchor_permissions"]:
        del data["room"]["wall_anchor_permissions"]
    for owned in data["room"]["owned_items"]:
        for field in ("left_clearance_cm", "back_clearance_cm", "right_clearance_cm"):
            if owned[field] == 0:
                del owned[field]
        if owned["wall_anchoring"] is None:
            del owned["wall_anchoring"]
    # Preserve v1 legacy identities; an explicit order mode is a new, hashed constraint.
    for item in data["plan"]["items"]:
        if item["source"] == "catalogue":
            for field in ("left_clearance_cm", "back_clearance_cm", "right_clearance_cm"):
                if item["snapshot"][field] == 0:
                    del item["snapshot"][field]
        if item["source"] == "catalogue" and not item["snapshot"]["purchase_lines"]:
            del item["snapshot"]["purchase_lines"]
        if item["source"] == "catalogue" and item["snapshot"]["wall_anchoring"] is None:
            del item["snapshot"]["wall_anchoring"]
        if item["source"] == "catalogue" and item["snapshot"]["delivery_mode"] == "per_item":
            del item["snapshot"]["delivery_mode"]
    canonical = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return "sha256:" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def is_verification_current(plan: Plan, room: Room) -> bool:
    """True if the plan matches this room and its verification was computed for exactly
    these inputs. Says nothing about whether the check passed; see ``can_show_plan()``.
    """
    return (
        plan.verification is not None
        and not check_plan_against_room(plan, room)
        and plan.verification.input_hash == compute_input_hash(plan, room)
    )


def can_show_plan(plan: Plan, room: Room, context: VerificationContext | None = None) -> bool:
    """Release/display gate for server-owned records and the exact trusted context.

    Missing context or a legacy unbound verification requires a fresh backend check.
    Hashes establish identity, not authenticity; never accept client-created checks.
    """
    from .checking import context_hash

    return (
        context is not None
        and is_verification_current(plan, room)
        and plan.verification.passed
        and plan.verification.context_hash == context_hash(context)
    )
