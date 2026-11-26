import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError
from roomcraft_schema import Plan, Room, check_plan_against_room, footprint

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


def test_l_shaped_room_is_valid(room_data: dict) -> None:
    room_data["outline"] = [
        {"x_cm": 0, "y_cm": 0},
        {"x_cm": 380, "y_cm": 0},
        {"x_cm": 380, "y_cm": 200},
        {"x_cm": 250, "y_cm": 200},
        {"x_cm": 250, "y_cm": 320},
        {"x_cm": 0, "y_cm": 320},
    ]
    room_data["openings"] = [
        o | {"wall": 5} if o["kind"] == "door" else o | {"offset_cm": 40}
        for o in room_data["openings"]
    ]
    room_data["obstacles"] = []
    Room.model_validate(room_data)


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
        (_outline((0, 0), (380, 0), (380, 320), (10, 320)), "not horizontal or vertical"),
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
    with pytest.raises(ValidationError, match="320 cm long"):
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


def test_detects_unknown_preference_target(room_data: dict, plan_data: dict) -> None:
    plan_data["preferences"][0]["target"] = "win_9"
    problems = check_plan_against_room(
        Plan.model_validate(plan_data), Room.model_validate(room_data)
    )
    assert any("win_9" in p for p in problems)


# --- generated files -----------------------------------------------------------


def test_committed_json_schema_is_up_to_date() -> None:
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "export_json_schema.py"), "--check"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
