"""Fixed source-derived synthetic scenarios; no file access or outcome evaluation."""

from __future__ import annotations

from collections import Counter
from typing import Literal

from pydantic import Field

from roomcraft_schema import Room
from roomcraft_schema.common import StrictModel

from .dataset import SourceRoom, SourceSplit, allocate_sources

BUDGETS = (25000, 50000, 90000)


STYLES = (
    "Scandinavian",
    "minimalist",
    "cosy/natural",
    "industrial",
    "colourful/eclectic",
    "neutral/function-first",
)


class Recipe(StrictModel):
    """Fixed before source access; it never encodes a solved/expected outcome."""

    source_id: str
    stratum: Literal["common", "varied", "boundary"]
    shape: Literal[
        "original", "rectangle", "recess", "L", "T", "U", "triangle", "trapezoid", "neck"
    ]
    width_cm: int | None = Field(default=None, ge=200)
    depth_cm: int | None = Field(default=None, ge=200)
    style_label: str
    radiator: bool = False
    headroom_cm: int | None = Field(default=None, ge=100)
    neck_cm: int | None = Field(default=None, ge=1)
    owned: bool = False
    pinned: bool = False
    owned_access_cm: int = Field(default=60, ge=0)


class PreparationPlan(StrictModel):
    version: Literal["synthetic-prefreeze-plan-2"] = "synthetic-prefreeze-plan-2"
    source_split: SourceSplit
    recipes: list[Recipe] = Field(min_length=30, max_length=30)
    budgets_cents: tuple[Literal[25000], Literal[50000], Literal[90000]] = BUDGETS


class PreparedRoom(StrictModel):
    version: Literal["synthetic-prefreeze-room-1"] = "synthetic-prefreeze-room-1"
    source: SourceRoom
    recipe: Recipe
    room: Room
    authored_changes: list[str]
    expected_feasibility: Literal["unknown"] = "unknown"
    human_review: Literal["pending"] = "pending"


def validate_plan(plan: PreparationPlan) -> PreparationPlan:
    """Check exact disjoint source allocation and coverage independently of outcomes."""
    plan = PreparationPlan.model_validate(plan.model_dump())
    if len(plan.source_split.held_out) != 30:
        raise ValueError("expanded goal needs exactly 30 distinct held-out sources")
    ids = [recipe.source_id for recipe in plan.recipes]
    if len(set(ids)) != 30 or set(ids) != set(plan.source_split.held_out):
        raise ValueError("recipes must cover every held-out source exactly once")
    counts = Counter(recipe.stratum for recipe in plan.recipes)
    if counts != {"common": 12, "varied": 10, "boundary": 8}:
        raise ValueError("coverage must remain 12 common / 10 varied / 8 boundary")
    return plan


def make_plan(existing: SourceSplit) -> PreparationPlan:
    """Extend the allocation without changing existing IDs/order or inspecting sources."""
    extended = allocate_sources(existing.seed, dev_count=len(existing.dev), held_out_count=30)
    if (
        extended.dev != existing.dev
        or extended.held_out[: len(existing.held_out)] != existing.held_out
    ):
        raise ValueError("seed/order do not reproduce existing allocation; preserve history")
    # Area, shape and feature quotas are authored coverage, not sampled housing frequencies.
    varied = [
        ("rectangle", 220, 450),
        ("rectangle", 250, 500),
        ("rectangle", 420, 450),
        ("rectangle", 550, 550),
        ("L", 400, 450),
        ("T", 500, 500),
        ("U", 600, 500),
        ("triangle", 500, 500),
        ("trapezoid", 450, 500),
        ("recess", 380, 450),
    ]
    recipes = []
    for index, source in enumerate(extended.held_out):
        fields: dict = {"source_id": source, "style_label": STYLES[index % len(STYLES)]}
        if index < 12:
            fields.update(stratum="common", shape="original")
        elif index < 22:
            shape, width, depth = varied[index - 12]
            fields.update(
                stratum="varied",
                shape=shape,
                width_cm=width,
                depth_cm=depth,
                radiator=index in (13, 17, 21),
                owned=index in (14, 18),
                pinned=index in (16, 20),
            )
        else:
            boundary = index - 22
            fields.update(
                stratum="boundary",
                shape="neck" if boundary < 3 else "rectangle",
                width_cm=300 if boundary < 3 else (240 if boundary < 6 else 550),
                depth_cm=400 if boundary < 6 else 500,
                neck_cm=(59 + boundary) if boundary < 3 else None,
                headroom_cm=(196 + boundary) if 3 <= boundary < 6 else None,
                radiator=boundary in (1, 4, 7),
                owned=boundary < 3 or boundary >= 6,
                owned_access_cm=59 if boundary == 6 else 61,
                pinned=boundary in (2, 5, 7),
            )
        recipes.append(Recipe(**fields))
    return validate_plan(PreparationPlan(source_split=extended, recipes=recipes))


def _outline(recipe: Recipe) -> list[tuple[int, int]]:
    w, d = recipe.width_cm, recipe.depth_cm
    if w is None or d is None:
        raise ValueError("authored shape requires fixed width/depth")
    if recipe.shape == "rectangle":
        return [(0, 0), (w, 0), (w, d), (0, d)]
    if recipe.shape in ("L", "recess"):
        cut_w, cut_d = (w // 3, d // 3) if recipe.shape == "L" else (w // 5, d // 5)
        return [(0, 0), (w, 0), (w, d - cut_d), (w - cut_w, d - cut_d), (w - cut_w, d), (0, d)]
    if recipe.shape == "T":
        neck = recipe.neck_cm or w // 3
        left = (w - neck) // 2
        return [
            (0, 0),
            (w, 0),
            (w, d // 2),
            (left + neck, d // 2),
            (left + neck, d),
            (left, d),
            (left, d // 2),
            (0, d // 2),
        ]
    if recipe.shape == "U":
        return [
            (0, 0),
            (w, 0),
            (w, d),
            (2 * w // 3, d),
            (2 * w // 3, d // 3),
            (w // 3, d // 3),
            (w // 3, d),
            (0, d),
        ]
    if recipe.shape == "triangle":
        return [(0, 0), (w, 0), (0, d)]
    if recipe.shape == "trapezoid":
        return [(0, 0), (w, 0), (3 * w // 4, d), (w // 4, d)]
    if recipe.shape == "neck":
        left = (w - recipe.neck_cm) // 2
        right = left + recipe.neck_cm
        return [
            (0, 0),
            (w, 0),
            (w, d // 3),
            (right, d // 3),
            (right, 2 * d // 3),
            (w, 2 * d // 3),
            (w, d),
            (0, d),
            (0, 2 * d // 3),
            (left, 2 * d // 3),
            (left, d // 3),
            (0, d // 3),
        ]
    raise ValueError("unsupported authored shape")


def augment(source: SourceRoom, recipe: Recipe) -> PreparedRoom:
    """Deterministic authoring fixed before outcomes, preserving original geometry/items."""
    if source.source_id != recipe.source_id or source.partition != "held_out":
        raise ValueError("recipe must bind its held-out source")
    raw = source.room.model_dump(mode="json")
    changes = []
    if recipe.shape != "original":
        raw["outline"] = [{"x_cm": x, "y_cm": y} for x, y in _outline(recipe)]
        changes.append(
            "Authored coverage: reshape/resize source envelope to fixed recipe; "
            "original outline/openings/items remain in source, not claimed as this geometry."
        )
        width = recipe.width_cm
        # Keep source door/window widths and sill where possible; relocate explicitly.
        door = source.room.openings[0].model_dump(mode="json")
        door.update(wall=0, offset_cm=10)
        raw["openings"] = [door]
        windows = [opening for opening in source.room.openings if opening.kind == "window"]
        if windows:
            window = windows[0].model_dump(mode="json")
            window.update(
                wall=0,
                offset_cm=width - min(window["width_cm"], width // 3) - 10,
                width_cm=min(window["width_cm"], width // 3),
            )
            raw["openings"].append(window)
        changes.append(
            "Authored coverage: move entry and first source window to first horizontal wall; "
            "cap window to one third of authored width; omit further derivative windows. "
            "Source sill, door width/hinge/swing remain unchanged."
        )
    w = max(point["x_cm"] for point in raw["outline"])
    if recipe.radiator:
        raw["obstacles"] = [
            {
                "id": "coverage_radiator",
                "kind": "radiator",
                "x_cm": w - 85,
                "y_cm": 25,
                "w_cm": 70,
                "d_cm": 15,
                "height_cm": 60,
            }
        ]
        changes.append("Authored radiator 70x15x60 cm near the first wall; not in source.")
    if recipe.headroom_cm is not None:
        raw["sloped_zones"] = [
            {
                "id": "coverage_slope",
                "wall": 0,
                "low_height_cm": recipe.headroom_cm,
                "full_height_at_cm": 180,
            }
        ]
        changes.append("Authored sloped ceiling; wall height tests 199/200/201 cm boundary.")
    if recipe.owned:
        raw["owned_items"] = [
            {
                "id": "coverage_owned",
                "label": "Authored fixed bookcase",
                "w_cm": 60,
                "d_cm": 30,
                "height_cm": 150,
                "front_clearance_cm": recipe.owned_access_cm,
                "mode": "fixed",
                "placement": {
                    "x_cm": 10,
                    "y_cm": 2 * recipe.depth_cm // 3 + 35 if recipe.shape == "neck" else 120,
                    "rotation": 0,
                },
            }
        ]
        changes.append(
            f"Authored fixed owned bookcase with {recipe.owned_access_cm} cm front allowance; "
            "not a retailer product or a claim of human ownership."
        )
    room = Room.model_validate(raw)
    return PreparedRoom(source=source, recipe=recipe, room=room, authored_changes=changes)


def coverage(records: list[PreparedRoom]) -> dict:
    """Aggregate preparation facts only; never execute product predicates or report KPIs."""
    areas, shapes, strata, styles = Counter(), Counter(), Counter(), Counter()
    features = Counter()
    for record in records:
        pts = record.room.outline
        area2 = sum(
            a.x_cm * b.y_cm - b.x_cm * a.y_cm for a, b in zip(pts, pts[1:] + pts[:1], strict=True)
        )
        area = area2 / 20000
        band = "<10" if area < 10 else "10-<16" if area < 16 else "16-24" if area <= 24 else ">24"
        areas[band] += 1
        shapes[record.recipe.shape] += 1
        strata[record.recipe.stratum] += 1
        styles[record.recipe.style_label] += 1
        w, d = record.room.bounding_box()
        features["aspect_ratio_ge_1.8"] += max(w, d) / min(w, d) >= 1.8
        for key, value in (
            ("radiator", record.recipe.radiator),
            ("slope", record.recipe.headroom_cm),
            ("owned", record.recipe.owned),
            ("pinned", record.recipe.pinned),
            ("window", any(o.kind == "window" for o in record.room.openings)),
        ):
            features[key] += bool(value)
    return {
        "strata": dict(strata),
        "area_bands_m2": dict(areas),
        "shapes": dict(shapes),
        "scenario_style_labels": dict(styles),
        "features": dict(features),
    }
