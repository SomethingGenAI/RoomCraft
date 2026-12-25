import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

from roomcraft_schema import (
    Plan,
    Preference,
    Room,
    can_show_plan,
    check_plan_against_room,
    compute_input_hash,
    footprint,
    is_verification_current,
)

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"


def load(name: str) -> dict:
    return json.loads((EXAMPLES / name).read_text())


@pytest.fixture
def room_data() -> dict:
    return load("room.example.json")


@pytest.fixture
def plan_data() -> dict:
    return load("plan.example.json")


# --- examples ------------------------------------------------------------------


@pytest.mark.parametrize("name", ["plan.example.json", "plan.rejected.example.json"])
def test_example_plans_are_valid_and_consistent_with_room(name: str, room_data: dict) -> None:
    room = Room.model_validate(room_data)
    plan = Plan.model_validate(load(name))
    assert check_plan_against_room(plan, room) == []


def test_round_trip_keeps_data(room_data: dict, plan_data: dict) -> None:
    room = Room.model_validate(room_data)
    plan = Plan.model_validate(plan_data)
    assert Room.model_validate_json(room.model_dump_json()) == room
    assert Plan.model_validate_json(plan.model_dump_json()) == plan


# L-shaped room: the bottom-right corner (x > 250, y > 200) is missing.
L_OUTLINE = [
    {"x_cm": 0, "y_cm": 0},
    {"x_cm": 380, "y_cm": 0},
    {"x_cm": 380, "y_cm": 200},
    {"x_cm": 250, "y_cm": 200},
    {"x_cm": 250, "y_cm": 320},
    {"x_cm": 0, "y_cm": 320},
]


def make_l_shaped(room_data: dict) -> dict:
    room_data["outline"] = L_OUTLINE
    room_data["openings"] = [
        o | {"wall": 5} if o["kind"] == "door" else o | {"offset_cm": 40}
        for o in room_data["openings"]
    ]
    room_data["obstacles"] = []
    return room_data


def test_l_shaped_room_is_valid(room_data: dict) -> None:
    Room.model_validate(make_l_shaped(room_data))


# --- units and basic types -----------------------------------------------------


def test_rejects_fractional_centimetres(room_data: dict) -> None:
    room_data["ceiling_height_cm"] = 249.5
    with pytest.raises(ValidationError):
        Room.model_validate(room_data)


def test_rejects_float_prices(plan_data: dict) -> None:
    plan_data["items"][1]["snapshot"]["price_cents"] = 79.99
    with pytest.raises(ValidationError):
        Plan.model_validate(plan_data)


@pytest.mark.parametrize(
    "path",
    [("items", 1, "priority"), ("preferences", 0, "weight"), ("room_revision",)],
)
def test_rejects_integer_fields_given_as_strings(plan_data: dict, path: tuple) -> None:
    target = plan_data
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = str(target[path[-1]])
    with pytest.raises(ValidationError):
        Plan.model_validate(plan_data)


@pytest.mark.parametrize(
    "path", [("revision",), ("openings", 0, "wall"), ("sloped_zones", 0, "wall")]
)
def test_rejects_room_integers_given_as_strings(room_data: dict, path: tuple) -> None:
    target = room_data
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = str(target[path[-1]])
    with pytest.raises(ValidationError):
        Room.model_validate(room_data)


def test_rejects_unknown_fields(room_data: dict) -> None:
    room_data["ceiling_hieght_cm"] = 250
    with pytest.raises(ValidationError, match="Extra inputs"):
        Room.model_validate(room_data)


@pytest.mark.parametrize("rotation", [45, 360, -90])
def test_rejects_non_axis_aligned_rotation(plan_data: dict, rotation: int) -> None:
    plan_data["placements"][1]["rotation"] = rotation
    with pytest.raises(ValidationError):
        Plan.model_validate(plan_data)


def test_footprint_swaps_sides_at_90_and_270() -> None:
    assert footprint(140, 65, 0) == (140, 65)
    assert footprint(140, 65, 180) == (140, 65)
    assert footprint(140, 65, 90) == (65, 140)
    assert footprint(140, 65, 270) == (65, 140)


# --- outline -------------------------------------------------------------------


def _outline(*pts: tuple[int, int]) -> list[dict]:
    return [{"x_cm": x, "y_cm": y} for x, y in pts]


@pytest.mark.parametrize(
    ("outline", "message"),
    [
        (_outline((0, 0), (0, 320), (380, 320), (380, 0)), "clockwise"),
        (_outline((10, 10), (390, 10), (390, 330), (10, 330)), r"starts at \(0, 0\)"),
        (_outline((0, 0), (200, 0), (380, 0), (380, 320), (0, 320)), "not a corner"),
        (
            _outline(
                (0, 0), (300, 0), (300, 100), (100, 100), (100, 50), (200, 50), (200, 320), (0, 320)
            ),
            "cross or touch",
        ),
    ],
)
def test_rejects_bad_outlines(room_data: dict, outline: list[dict], message: str) -> None:
    room_data["outline"] = outline
    room_data["openings"] = []
    room_data["obstacles"] = []
    room_data["sloped_zones"] = []
    room_data["owned_items"] = []
    with pytest.raises(ValidationError, match=message):
        Room.model_validate(room_data)


# --- room contents -------------------------------------------------------------


def test_rejects_opening_longer_than_wall(room_data: dict) -> None:
    room_data["openings"][1]["offset_cm"] = 250  # wall 1 is 320 cm, window is 120 cm wide
    with pytest.raises(ValidationError, match="exceeds wall 1"):
        Room.model_validate(room_data)


def test_rejects_overlapping_openings(room_data: dict) -> None:
    room_data["openings"].append(
        {
            "id": "win_2",
            "kind": "window",
            "wall": 1,
            "offset_cm": 200,
            "width_cm": 60,
            "sill_height_cm": 85,
        }
    )
    with pytest.raises(ValidationError, match="overlap"):
        Room.model_validate(room_data)


def test_rejects_opening_on_missing_wall(room_data: dict) -> None:
    room_data["openings"][0]["wall"] = 4
    with pytest.raises(ValidationError, match="does not exist"):
        Room.model_validate(room_data)


def test_fixed_owned_item_needs_placement(room_data: dict) -> None:
    del room_data["owned_items"][0]["placement"]
    with pytest.raises(ValidationError, match="needs a placement"):
        Room.model_validate(room_data)


def test_place_anywhere_owned_item_needs_no_placement(room_data: dict) -> None:
    room_data["owned_items"][0]["mode"] = "place_anywhere"
    del room_data["owned_items"][0]["placement"]
    Room.model_validate(room_data)


def test_rejects_duplicate_ids(room_data: dict) -> None:
    room_data["obstacles"][0]["id"] = "door_1"
    with pytest.raises(ValidationError, match="duplicate ids"):
        Room.model_validate(room_data)


def test_rejects_slope_not_below_ceiling(room_data: dict) -> None:
    room_data["sloped_zones"][0]["low_height_cm"] = 250
    with pytest.raises(ValidationError, match="below the ceiling"):
        Room.model_validate(room_data)


# --- plan ----------------------------------------------------------------------


def test_verification_passed_must_match_violations(plan_data: dict) -> None:
    plan_data["verification"]["violations"] = [{"code": "OVER_BUDGET", "amount_cents": 500}]
    with pytest.raises(ValidationError, match="passed must be true exactly"):
        Plan.model_validate(plan_data)


def test_rejects_placement_of_unknown_item(plan_data: dict) -> None:
    plan_data["placements"].append({"item": "it_ghost", "x_cm": 0, "y_cm": 0, "rotation": 0})
    with pytest.raises(ValidationError, match="unknown item"):
        Plan.model_validate(plan_data)


def test_preference_target_rules(plan_data: dict) -> None:
    bad = copy.deepcopy(plan_data)
    bad["preferences"][0]["target"] = None
    with pytest.raises(ValidationError, match="needs a target"):
        Plan.model_validate(bad)
    bad = copy.deepcopy(plan_data)
    bad["preferences"][1]["target"] = "win_1"
    with pytest.raises(ValidationError, match="takes no target"):
        Plan.model_validate(bad)


@pytest.mark.parametrize("relation", ["beside_left", "beside_right"])
def test_side_requires_another_furniture_item(plan_data: dict, relation: str) -> None:
    item, target = [i["id"] for i in plan_data["items"][:2]]
    pref = dict(type=relation, item=item, target=target, weight=3)
    plan_data["preferences"] = [pref]
    Plan.model_validate(plan_data)
    for invalid in (item, "win_1"):
        pref["target"] = invalid
        with pytest.raises(ValidationError, match="another plan item"):
            Plan.model_validate(plan_data)


def test_corner_is_a_targetless_soft_preference() -> None:
    corner = Preference(type="in_corner", item="bed", weight=5)
    assert corner.target is None
    with pytest.raises(ValidationError, match="takes no target"):
        Preference(type="in_corner", item="bed", target="door", weight=5)


# --- plan vs room --------------------------------------------------------------


def test_detects_outdated_room_revision(room_data: dict, plan_data: dict) -> None:
    room_data["revision"] = 4
    problems = check_plan_against_room(
        Plan.model_validate(plan_data), Room.model_validate(room_data)
    )
    assert any("revision" in p for p in problems)


def test_detects_moved_fixed_owned_item(room_data: dict, plan_data: dict) -> None:
    plan_data["placements"][0]["x_cm"] = 10
    problems = check_plan_against_room(
        Plan.model_validate(plan_data), Room.model_validate(room_data)
    )
    assert any("was moved" in p for p in problems)


def test_detects_replaced_item_still_in_plan(room_data: dict, plan_data: dict) -> None:
    room_data["owned_items"][0]["mode"] = "replace"
    problems = check_plan_against_room(
        Plan.model_validate(plan_data), Room.model_validate(room_data)
    )
    assert any("marked for replacement" in p for p in problems)


def test_detects_missing_kept_owned_item(room_data: dict, plan_data: dict) -> None:
    plan_data["items"] = plan_data["items"][1:]
    plan_data["placements"] = plan_data["placements"][1:]
    problems = check_plan_against_room(
        Plan.model_validate(plan_data), Room.model_validate(room_data)
    )
    assert any("missing from the plan" in p for p in problems)


def test_side_light_requires_a_window(room_data: dict, plan_data: dict) -> None:
    room = Room.model_validate(room_data)
    plan = Plan.model_validate(plan_data)
    pref = Preference(type="side_light", item=plan.items[0].id, target="win_1", weight=3)
    plan.preferences = [pref]
    assert not check_plan_against_room(plan, room)
    pref.target = next(o.id for o in room.openings if o.kind == "door")
    assert "side_light requires a window target" in check_plan_against_room(plan, room)


def test_detects_unknown_preference_target(room_data: dict, plan_data: dict) -> None:
    plan_data["preferences"][0]["target"] = "win_9"
    problems = check_plan_against_room(
        Plan.model_validate(plan_data), Room.model_validate(room_data)
    )
    assert any("win_9" in p for p in problems)


# --- product snapshot and totals -----------------------------------------------


@pytest.mark.parametrize("field", ["front_clearance_cm", "delivery_fee_cents"])
def test_snapshot_requires_clearance_and_delivery_fee(plan_data: dict, field: str) -> None:
    del plan_data["items"][1]["snapshot"][field]
    with pytest.raises(ValidationError, match=field):
        Plan.model_validate(plan_data)


def test_total_includes_delivery_fees(plan_data: dict) -> None:
    # desk 79.99 + 29.00 delivery, shelf 49.99 + 0.00; the owned bed costs nothing
    assert Plan.model_validate(plan_data).total_cents() == 7999 + 2900 + 4999


def test_rejects_verification_total_that_does_not_match_items(plan_data: dict) -> None:
    plan_data["verification"]["total_cents"] = 12998  # prices without delivery
    with pytest.raises(ValidationError, match="items add up to 15898"):
        Plan.model_validate(plan_data)


# --- revision rule needs a strict order ----------------------------------------


def test_rejects_tied_priorities(plan_data: dict) -> None:
    plan_data["items"][2]["priority"] = 1
    with pytest.raises(ValidationError, match="share priorities"):
        Plan.model_validate(plan_data)


def test_priorities_need_not_be_consecutive(plan_data: dict) -> None:
    plan_data["items"][2]["priority"] = 7
    Plan.model_validate(plan_data)


# --- verification must match the plan it is attached to -------------------------


def test_rejects_passed_verification_with_unplaced_item(plan_data: dict) -> None:
    plan_data["placements"] = [p for p in plan_data["placements"] if p["item"] != "it_shelf"]
    with pytest.raises(ValidationError, match=r"not placed: \['it_shelf'\]"):
        Plan.model_validate(plan_data)


def test_failed_verification_may_have_unplaced_items(plan_data: dict) -> None:
    plan_data["placements"] = [p for p in plan_data["placements"] if p["item"] != "it_shelf"]
    plan_data["verification"] |= {
        "passed": False,
        "violations": [{"code": "UNPLACED_ITEM", "items": ["it_shelf"]}],
    }
    Plan.model_validate(plan_data)


def test_rejects_checked_at_without_time_zone(plan_data: dict) -> None:
    plan_data["verification"]["checked_at"] = "2026-11-25T18:00:00"
    with pytest.raises(ValidationError, match="timezone"):
        Plan.model_validate(plan_data)


@pytest.mark.parametrize("bad", ["", "9aab", "sha256:XYZ", "md5:" + "0" * 64])
def test_rejects_malformed_input_hash(plan_data: dict, bad: str) -> None:
    plan_data["verification"]["input_hash"] = bad
    with pytest.raises(ValidationError):
        Plan.model_validate(plan_data)


# --- verification is tied to the exact inputs ----------------------------------


@pytest.mark.parametrize("name", ["plan.example.json", "plan.rejected.example.json"])
def test_example_verifications_are_current(room_data: dict, name: str) -> None:
    assert is_verification_current(Plan.model_validate(load(name)), Room.model_validate(room_data))


def _set(data: dict, path: tuple, value: object) -> None:
    for key in path[:-1]:
        data = data[key]
    data[path[-1]] = value


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("budget_cents",), 40000),
        (("catalogue_snapshot",), "git:0000000"),
        (("items", 2, "pinned"), True),
        (("items", 1, "snapshot", "price_cents"), 8999),
        (("placements", 2, "x_cm"), 110),
    ],
)
def test_plan_change_makes_verification_outdated(
    room_data: dict, plan_data: dict, path: tuple, value: object
) -> None:
    room = Room.model_validate(room_data)
    _set(plan_data, path, value)
    if path[-1] == "price_cents":
        plan_data["verification"]["total_cents"] += value - 7999
    assert not is_verification_current(Plan.model_validate(plan_data), room)


def test_room_change_makes_verification_outdated(room_data: dict, plan_data: dict) -> None:
    plan = Plan.model_validate(plan_data)
    room_data["obstacles"][0]["d_cm"] = 120
    assert not is_verification_current(plan, Room.model_validate(room_data))


def test_preference_change_keeps_verification_current(room_data: dict, plan_data: dict) -> None:
    plan_data["preferences"][0]["weight"] = 5
    assert is_verification_current(Plan.model_validate(plan_data), Room.model_validate(room_data))


def test_unverified_plan_is_not_current(room_data: dict, plan_data: dict) -> None:
    del plan_data["verification"]
    assert not is_verification_current(
        Plan.model_validate(plan_data), Room.model_validate(room_data)
    )


def test_input_hash_ignores_omitted_defaults(room_data: dict, plan_data: dict) -> None:
    room = Room.model_validate(room_data)
    explicit = Plan.model_validate(plan_data)
    for item in plan_data["items"]:
        item.pop("pinned", None)  # default False
    assert compute_input_hash(Plan.model_validate(plan_data), room) == compute_input_hash(
        explicit, room
    )


def test_inconsistent_plan_is_not_current_even_with_matching_hash(
    room_data: dict, plan_data: dict
) -> None:
    # The verification was computed for this exact (plan, room) pair, but the plan
    # was made for an older room revision. A matching hash must not hide that.
    room_data["revision"] = 4
    room = Room.model_validate(room_data)
    plan = Plan.model_validate(plan_data)
    plan.verification.input_hash = compute_input_hash(plan, room)
    assert check_plan_against_room(plan, room)
    assert not is_verification_current(plan, room)
    assert not can_show_plan(plan, room)


@pytest.mark.parametrize(
    ("name", "shown"), [("plan.example.json", True), ("plan.rejected.example.json", False)]
)
def test_can_show_plan_only_when_current_and_passed(
    room_data: dict, name: str, shown: bool
) -> None:
    plan, room = Plan.model_validate(load(name)), Room.model_validate(room_data)
    assert (is_verification_current(plan, room) and plan.verification.passed) is shown
    # Legacy examples are structurally current but lack trusted context binding.
    assert not can_show_plan(plan, room)


def test_rejects_owned_item_referenced_twice(plan_data: dict) -> None:
    plan_data["items"].append({"id": "it_bed_2", "source": "owned", "owned_item_id": "own_bed"})
    with pytest.raises(
        ValidationError, match=r"owned items referenced more than once: \['own_bed'\]"
    ):
        Plan.model_validate(plan_data)


# --- keep-free zones -----------------------------------------------------------


def test_rejects_keep_free_zone_in_missing_corner_of_l_shaped_room(room_data: dict) -> None:
    room_data = make_l_shaped(room_data)
    room_data["keep_free_zones"] = [
        {"id": "free_1", "x_cm": 260, "y_cm": 210, "w_cm": 60, "d_cm": 60}
    ]
    with pytest.raises(ValidationError, match="keep-free zone 'free_1' lies outside the room"):
        Room.model_validate(room_data)


def test_keep_free_zone_ids_must_be_unique_in_room(room_data: dict) -> None:
    room_data["keep_free_zones"][0]["id"] = "rad_1"
    with pytest.raises(ValidationError, match="duplicate ids"):
        Room.model_validate(room_data)


def test_keep_free_zone_has_no_height(room_data: dict) -> None:
    room_data["keep_free_zones"][0]["height_cm"] = 100
    with pytest.raises(ValidationError, match="height_cm"):
        Room.model_validate(room_data)


def test_violation_may_target_keep_free_zone(room_data: dict) -> None:
    room = Room.model_validate(room_data)
    plan_data = load("plan.rejected.example.json")
    plan_data["verification"]["violations"] = [
        {"code": "KEEP_FREE_BLOCKED", "items": ["it_wardrobe"], "target": "free_yoga"}
    ]
    assert check_plan_against_room(Plan.model_validate(plan_data), room) == []


# --- contents must lie inside the outline, not just its bounding box -----------


def test_rejects_obstacle_in_missing_corner_of_l_shaped_room(room_data: dict) -> None:
    room_data = make_l_shaped(room_data)
    room_data["obstacles"] = [
        {"id": "rad_1", "kind": "radiator", "x_cm": 300, "y_cm": 250}
        | {"w_cm": 50, "d_cm": 12, "height_cm": 60}
    ]
    with pytest.raises(ValidationError, match="obstacle 'rad_1' lies outside the room"):
        Room.model_validate(room_data)


def test_rejects_owned_item_across_inner_corner(room_data: dict) -> None:
    room_data = make_l_shaped(room_data)
    # 90 x 200 cm at (230, 60): inside the bounding box, but reaches into the missing corner
    room_data["owned_items"][0]["placement"] = {"x_cm": 230, "y_cm": 60, "rotation": 0}
    with pytest.raises(ValidationError, match="owned item 'own_bed' lies outside the room"):
        Room.model_validate(room_data)


def test_obstacle_touching_inner_corner_is_inside(room_data: dict) -> None:
    room_data = make_l_shaped(room_data)
    room_data["obstacles"] = [
        {"id": "pillar", "kind": "pillar", "x_cm": 230, "y_cm": 180}
        | {"w_cm": 20, "d_cm": 20, "height_cm": 250},
        {"id": "shelf", "kind": "built_in", "x_cm": 250, "y_cm": 170}
        | {"w_cm": 130, "d_cm": 30, "height_cm": 100},
    ]
    Room.model_validate(room_data)


@pytest.mark.parametrize(
    ("rect", "inside"),
    [
        ((0, 0, 380, 200), True),  # whole top arm
        ((0, 0, 250, 320), True),  # whole left arm
        ((0, 0, 380, 320), False),  # bounding box
        ((250, 200, 130, 120), False),  # exactly the missing corner
        ((240, 190, 20, 20), False),  # straddles the inner corner
        ((380, 0, 10, 10), False),  # right of the room
    ],
)
def test_contains_rect(room_data: dict, rect: tuple, inside: bool) -> None:
    room = Room.model_validate(make_l_shaped(room_data))
    assert room.contains_rect(*rect) is inside


# --- generated files -----------------------------------------------------------


def test_committed_json_schema_is_up_to_date() -> None:
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "export_json_schema.py"), "--check"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
