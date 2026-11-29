"""Explicit wall-restraint requirements and user confirmations, never agent preferences."""

from typing import Annotated, Literal

from pydantic import Field, StrictBool, StrictInt, model_validator

from .common import Cm, Id, PositiveCm, StrictModel


class WallAnchoring(StrictModel):
    """Floor-standing furniture with one wall restraint side and explicit wall gaps.

    The entire side and the gap to the wall are reserved, conservatively. An explicit
    clearance_above_cm adds a permanent installed-headroom/manufacturer minimum-ceiling
    requirement across that envelope. None records no additional installed constraint,
    not a sourced zero. Temporary assembly/tool space and the assembly/tilting path
    are outside final-layout verification; geometry does not certify fixing strength.
    """

    side: Literal["front", "left", "back", "right"]
    min_gap_cm: Cm
    max_gap_cm: Cm
    clearance_above_cm: Cm | None = None

    @model_validator(mode="after")
    def _gap(self) -> "WallAnchoring":
        if self.min_gap_cm > self.max_gap_cm:
            raise ValueError("minimum wall gap exceeds maximum wall gap")
        return self


class WallAnchorPermission(StrictModel):
    """User-confirmed wall span for one exact product or owned item.

    Supplied through trusted room intake, never inferred by an agent. Suitability and
    permission must be checked for this furniture and its required fixings; geometry
    cannot check wall construction, hidden services or structural/installation safety.
    """

    id: Id
    wall: Annotated[StrictInt, Field(ge=0)]
    offset_cm: Cm
    width_cm: PositiveCm
    product_id: Id | None = None
    owned_item_id: Id | None = None
    permission_confirmed: StrictBool
    suitability_confirmed: StrictBool

    @model_validator(mode="after")
    def _confirmed_target(self) -> "WallAnchorPermission":
        if (self.product_id is None) == (self.owned_item_id is None):
            raise ValueError("wall permission must identify exactly one product or owned item")
        if not self.permission_confirmed or not self.suitability_confirmed:
            raise ValueError("unconfirmed wall spans cannot authorize anchoring")
        return self
