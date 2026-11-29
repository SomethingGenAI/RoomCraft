"""Trust boundaries for explicit wall-attachment dimensions and user confirmations."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from roomcraft_schema import Room, WallAnchoring, WallAnchorPermission


@pytest.mark.parametrize(
    "field,value",
    [
        ("min_gap_cm", -1),
        ("max_gap_cm", 0),
        ("clearance_above_cm", -1),
        ("min_gap_cm", True),
        ("max_gap_cm", 1.5),
        ("clearance_above_cm", "10"),
        ("clearance_above_cm", True),
        ("clearance_above_cm", 0.5),
    ],
)
def test_anchor_dimensions_are_explicit_strict_and_ordered(field: str, value: object) -> None:
    raw = dict(side="back", min_gap_cm=1, max_gap_cm=10, clearance_above_cm=20)
    raw[field] = value
    with pytest.raises(ValidationError):
        WallAnchoring.model_validate(raw)


@pytest.mark.parametrize("missing", ["min_gap_cm", "max_gap_cm"])
def test_unknown_anchor_dimension_is_never_zero(missing: str) -> None:
    raw = dict(side="back", min_gap_cm=0, max_gap_cm=0, clearance_above_cm=0)
    assert WallAnchoring.model_validate(raw)
    del raw[missing]
    with pytest.raises(ValidationError):
        WallAnchoring.model_validate(raw)


@pytest.mark.parametrize("explicit_null", [False, True])
def test_no_extra_installed_headroom_is_distinct_from_sourced_zero(explicit_null: bool) -> None:
    raw = dict(side="back", min_gap_cm=0, max_gap_cm=0)
    if explicit_null:
        raw["clearance_above_cm"] = None
    anchor = WallAnchoring.model_validate(raw)
    assert anchor.clearance_above_cm is None
    assert anchor.model_dump()["clearance_above_cm"] is None
    sourced_zero = WallAnchoring.model_validate({**raw, "clearance_above_cm": 0})
    assert sourced_zero != anchor


def permission() -> dict[str, object]:
    return dict(
        id="confirmed_span",
        wall=0,
        offset_cm=0,
        width_cm=50,
        product_id="example",
        permission_confirmed=True,
        suitability_confirmed=True,
    )


@pytest.mark.parametrize("field", ["permission_confirmed", "suitability_confirmed"])
@pytest.mark.parametrize("value", [False, 1, "true", None])
def test_agent_or_ui_cannot_coerce_a_confirmation(field: str, value: object) -> None:
    raw = permission()
    raw[field] = value
    with pytest.raises(ValidationError):
        WallAnchorPermission.model_validate(raw)


@pytest.mark.parametrize("product,owned", [(None, None), ("example", "owned")])
def test_permissions_bind_one_exact_target(product: str | None, owned: str | None) -> None:
    raw = permission()
    raw.update(product_id=product, owned_item_id=owned)
    with pytest.raises(ValidationError):
        WallAnchorPermission.model_validate(raw)


@pytest.mark.parametrize("case", ["unknown_wall", "short_wall", "unknown_owned", "duplicate"])
def test_permission_room_references_and_span(case: str) -> None:
    room = Room.model_validate_json(
        (Path(__file__).parents[1] / "examples/room.example.json").read_text()
    )
    raw = permission()
    if case == "unknown_wall":
        raw["wall"] = len(room.outline)
    elif case == "short_wall":
        raw["offset_cm"] = room.wall_length_cm(0) - raw["width_cm"] + 1
    elif case == "unknown_owned":
        raw.update(product_id=None, owned_item_id="absent")
    room.wall_anchor_permissions = [WallAnchorPermission.model_validate(raw)]
    if case == "duplicate":
        room.wall_anchor_permissions *= 2
    with pytest.raises(ValidationError):
        Room.model_validate(room.model_dump())
