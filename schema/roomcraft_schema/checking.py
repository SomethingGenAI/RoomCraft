"""Trusted verification inputs and checker results, shared with API/evaluation consumers.

These inputs are assembled by application code from catalogue and user state. They are
not agent tool arguments. In particular, the candidate plan cannot supply its own policy,
trusted prices, original pins or list of required items.
"""

from __future__ import annotations

import hashlib
import json
from typing import Annotated, Literal

from pydantic import (
    AwareDatetime,
    Field,
    SerializerFunctionWrapHandler,
    StrictBool,
    StrictInt,
    model_serializer,
    model_validator,
)

from .commerce import DeliveryContext, PurchaseIdentity
from .common import Cents, Cm, Id, PositiveCm, Rotation, StrictModel
from .feng_shui import FengShuiConfig, FengShuiRoomConfig
from .plan import ItemPlacement, ProductSnapshot, Violation

AccessSide = Literal["front", "left", "back", "right"]


class CheckPolicy(StrictModel):
    """Explicit, versioned domain choices; no implicit production defaults."""

    id: Id
    walkway_width_cm: PositiveCm
    require_walkway: StrictBool = Field(
        default=True,
        description="Require a route from the entrance to each required furniture side.",
    )
    include_catalogue_use_clearance: StrictBool = True
    standing_headroom_cm: PositiveCm | None = Field(
        default=None,
        description=(
            "Minimum upright height across walking envelopes and reserved use rectangles on "
            "required access sides. None preserves legacy checks without standing headroom."
        ),
    )
    grid_cm: Literal[5] = 5
    window_clearance_cm: PositiveCm
    radiator_clearance_cm: Cm
    allowed_rotations: list[Rotation] = Field(min_length=1)
    max_grid_nodes: Annotated[StrictInt, Field(ge=1)] = 250_000

    @model_serializer(mode="wrap")
    def _preserve_walkway_default(self, handler: SerializerFunctionWrapHandler) -> dict:
        value = handler(self)
        if value.get("require_walkway") is True:
            value.pop("require_walkway")
        if value.get("include_catalogue_use_clearance") is True:
            value.pop("include_catalogue_use_clearance")
        return value

    @model_validator(mode="after")
    def _unique_rotations(self) -> CheckPolicy:
        if len(set(self.allowed_rotations)) != len(self.allowed_rotations):
            raise ValueError("allowed rotations must be unique")
        return self


class VerificationContext(StrictModel):
    """Authoritative constraints, independent of what a candidate plan claims.

    Only eligible, already validated catalogue entries belong in products. This is a
    checker input, not a catalogue importer or a shortcut around catalogue eligibility.
    Access sides are in each item's local frame and rotate with the furniture.
    """

    policy: CheckPolicy
    budget_cents: Cents
    catalogue_snapshot: str = Field(min_length=1)
    products: dict[Id, ProductSnapshot]
    delivery: DeliveryContext | None = None
    required_item_ids: list[Id] = Field(default_factory=list)
    pinned_placements: list[ItemPlacement] = Field(default_factory=list)
    pinned_product_ids: dict[Id, Id] = Field(default_factory=dict)
    pinned_assemblies: dict[Id, list[PurchaseIdentity]] = Field(default_factory=dict)
    access_sides: dict[Id, list[AccessSide]]
    entrance_id: Id | None = Field(
        description="Null only for a room with no measured doors and no entrance-dependent checks."
    )
    feng_shui: FengShuiConfig | FengShuiRoomConfig | None = None

    @model_validator(mode="after")
    def _unique_references(self) -> VerificationContext:
        for product_id, snapshot in self.products.items():
            if snapshot.purchase_lines and (
                snapshot.purchase_lines[0].product_id != product_id
                or snapshot.purchase_lines[0].quantity != 1
            ):
                raise ValueError(
                    "assembly purchase list must begin with one unit of its base product"
                )
        if len(set(self.required_item_ids)) != len(self.required_item_ids):
            raise ValueError("required item ids must be unique")
        pins = [p.item for p in self.pinned_placements]
        if len(set(pins)) != len(pins):
            raise ValueError("pinned item ids must be unique")
        if set(pins) != set(self.pinned_product_ids):
            raise ValueError("each pin requires its original product id and placement")
        if not set(self.pinned_assemblies).issubset(pins):
            raise ValueError("original assembly purchases require an original placement pin")
        for purchases in self.pinned_assemblies.values():
            ids = [line.product_id for line in purchases]
            if not 2 <= len(ids) <= 33 or len(ids) != len(set(ids)):
                raise ValueError("a pinned assembly requires unique base and component purchases")
        for item, sides in self.access_sides.items():
            if not sides or len(set(sides)) != len(sides):
                raise ValueError(f"access sides for {item} must be nonempty and unique")
        return self


class InputIssue(StrictModel):
    """A mismatch with trusted state, distinct from a measured geometric violation."""

    code: Literal[
        "ROOM_MISMATCH",
        "BUDGET_CHANGED",
        "CATALOGUE_MISMATCH",
        "UNKNOWN_PRODUCT",
        "PRODUCT_CHANGED",
        "MISSING_REQUIRED_ITEM",
        "OWNED_ITEM_CHANGED",
        "PIN_CHANGED",
        "ROTATION_NOT_ALLOWED",
        "MISSING_ACCESS_SIDE",
        "MISSING_ANCHOR_PERMISSION",
        "INVALID_ENTRANCE",
        "GRID_LIMIT",
        "DELIVERY_MISMATCH",
    ]
    item: Id | None = None
    detail: str


class CheckReport(StrictModel):
    """An incomplete check or input mismatch never passes."""

    checker_version: str
    checked_at: AwareDatetime
    input_hash: str
    context_hash: str
    complete: bool
    passed: bool
    total_cents: Cents | None
    input_issues: list[InputIssue] = Field(default_factory=list)
    violations: list[Violation] = Field(default_factory=list)

    @model_validator(mode="after")
    def _consistent_result(self) -> CheckReport:
        expected = (
            self.complete
            and self.total_cents is not None
            and not self.input_issues
            and not self.violations
        )
        if self.passed != expected:
            raise ValueError("passed must reflect complete checks with no failures")
        return self


def context_hash(context: VerificationContext) -> str:
    """Bind a result to trusted requirements and the complete constraint policy."""
    data = context.model_dump(mode="json")
    if data["feng_shui"] is None:
        del data["feng_shui"]  # Preserve identities when optional spatial preferences are off.
    if data["policy"]["standing_headroom_cm"] is None:
        del data["policy"]["standing_headroom_cm"]
    if data["delivery"] is not None:
        for rule in data["delivery"]["rules"].values():
            if rule["exact_basket"] is None:
                del rule["exact_basket"]
    for product in data["products"].values():
        for field in ("left_clearance_cm", "back_clearance_cm", "right_clearance_cm"):
            if product[field] == 0:
                del product[field]
    canonical = json.dumps(data, sort_keys=True, separators=(",", ":"))
    return "sha256:" + hashlib.sha256(canonical.encode()).hexdigest()
