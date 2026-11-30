"""Shared building blocks for the RoomCraft room and plan schema (v1).

Conventions (recorded in docs/decisions.md):
- Lengths are whole centimetres (``*_cm``). Floats are rejected.
- Money is whole euro cents (``*_cents``). EUR only in v1.
- Origin is the top-left corner of the room's bounding box; x grows to the
  right, y grows downwards (same as SVG).
- ``rotation`` is the direction an item's front faces, in degrees clockwise
  on screen. v1 accepts only 0, 90, 180 and 270.
"""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt

SCHEMA_VERSION = "1.0"
SchemaVersion = Literal["1.0"]

# --- Scalars -----------------------------------------------------------------

Cm = Annotated[StrictInt, Field(ge=0, description="Length in whole centimetres.")]
PositiveCm = Annotated[StrictInt, Field(gt=0, description="Length in whole centimetres, > 0.")]
Cents = Annotated[StrictInt, Field(ge=0, description="Amount in whole euro cents.")]

Id = Annotated[
    str,
    Field(
        pattern=r"^[a-z][a-z0-9_-]{0,63}$",
        description=(
            "Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter."
        ),
    ),
]

Rotation = Annotated[
    Literal[0, 90, 180, 270],
    Field(
        description=(
            "Direction the item's front faces, degrees clockwise on screen. "
            "0 = front faces +y (down), 90 = -x (left), 180 = -y (up), 270 = +x (right). "
            "v1 is axis-aligned only."
        )
    ),
]


class StrictModel(BaseModel):
    """Base for all schema models: unknown fields are errors, not silently dropped."""

    model_config = ConfigDict(extra="forbid")


class Point(StrictModel):
    x_cm: Cm
    y_cm: Cm


class Placement(StrictModel):
    """Top-left corner of the item's footprint *after* rotation, plus rotation."""

    x_cm: Cm
    y_cm: Cm
    rotation: Rotation


def footprint(w_cm: int, d_cm: int, rotation: int) -> tuple[int, int]:
    """Size of an item's footprint on the floor plan after rotation, as (dx, dy).

    In the item's own frame, width ``w`` runs along x and depth ``d`` along y,
    with the back at y = 0 and the front at y = d.
    """
    if rotation in (0, 180):
        return w_cm, d_cm
    if rotation in (90, 270):
        return d_cm, w_cm
    raise ValueError(f"unsupported rotation {rotation}")
