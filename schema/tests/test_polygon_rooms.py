"""Authored diagonal polygon contract cases; no measured real-room claims."""

import pytest
from pydantic import ValidationError

from roomcraft_schema import Room


def _room(points: list[tuple[int, int]], **fields: object) -> Room:
    return Room.model_validate(
        dict(
            schema_version="1.0",
            id="polygon",
            revision=1,
            ceiling_height_cm=250,
            outline=[dict(x_cm=x, y_cm=y) for x, y in points],
            **fields,
        )
    )


@pytest.mark.parametrize(
    "points",
    [
        [(0, 0), (300, 0), (0, 400)],
        [(0, 0), (400, 0), (300, 300), (100, 300)],
        [(0, 0), (400, 0), (400, 400), (250, 400), (200, 200), (150, 400), (0, 400)],
    ],
)
def test_simple_diagonal_polygons(points: list[tuple[int, int]]) -> None:
    room = _room(points)
    assert room.contains_rect(50, 50, 50, 50)


@pytest.mark.parametrize(
    "points",
    [
        [(0, 0), (300, 300), (0, 300), (300, 0)],
        [(0, 0), (300, 0), (300, 300), (100, 100), (0, 300), (100, 100)],
        [(0, 0), (150, 150), (300, 300), (0, 300)],
        [(0, 0), (300, 0), (0, 300), (0, 0)],
    ],
)
def test_rejects_crossing_touching_and_redundant_vertices(points: list[tuple[int, int]]) -> None:
    with pytest.raises(ValidationError):
        _room(points)


@pytest.mark.parametrize("height,span", [(400, 500), (300, 424)])
def test_physical_diagonal_opening_span(height: int, span: int) -> None:
    opening = dict(
        id="entry",
        kind="door",
        wall=1,
        offset_cm=100,
        width_cm=span - 100,
        hinge="start",
        swing="outward",
    )
    room = _room([(0, 0), (300, 0), (0, height)], openings=[opening])
    assert room.wall_length_cm(1) >= span
    opening["width_cm"] += 1
    with pytest.raises(ValidationError, match="exceeds wall 1"):
        _room([(0, 0), (300, 0), (0, height)], openings=[opening])


@pytest.mark.parametrize("kind", ["obstacles", "keep_free_zones", "owned_items"])
@pytest.mark.parametrize("overrun", [0, 1])
def test_diagonal_fixed_contents_boundary(kind: str, overrun: int) -> None:
    fields = dict(id="piece", x_cm=100 + overrun, y_cm=100, w_cm=50, d_cm=50)
    if kind == "obstacles":
        fields.update(kind="pillar", height_cm=50)
    elif kind == "owned_items":
        fields.update(
            label="owned",
            height_cm=50,
            mode="fixed",
            placement=dict(x_cm=fields.pop("x_cm"), y_cm=fields.pop("y_cm"), rotation=0),
        )
    if overrun:
        with pytest.raises(ValidationError, match="outside"):
            _room([(0, 0), (300, 0), (0, 300)], **{kind: [fields]})
    else:
        _room([(0, 0), (300, 0), (0, 300)], **{kind: [fields]})


def test_axis_slope_allowed_but_diagonal_slope_rejected() -> None:
    slope = dict(id="roof", wall=0, low_height_cm=100, full_height_at_cm=200)
    _room([(0, 0), (300, 0), (0, 300)], sloped_zones=[slope])
    slope["wall"] = 1
    with pytest.raises(ValidationError, match="slopes on diagonal walls"):
        _room([(0, 0), (300, 0), (0, 300)], sloped_zones=[slope])


def test_diagonal_anchor_permission_explicitly_rejected() -> None:
    with pytest.raises(ValidationError, match="horizontal or vertical wall"):
        _room(
            [(0, 0), (300, 0), (0, 300)],
            wall_anchor_permissions=[
                dict(
                    id="anchor",
                    wall=1,
                    offset_cm=0,
                    width_cm=100,
                    product_id="test_product",
                    permission_confirmed=True,
                    suitability_confirmed=True,
                )
            ],
        )
