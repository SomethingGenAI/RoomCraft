"""Versioned optional spatial profiles retain v1 input and report compatibility."""

import pytest
from pydantic import TypeAdapter, ValidationError

from roomcraft_schema import FengShuiConfig, FengShuiRoomConfig, FengShuiRoomPolicy, FengShuiTarget
from roomcraft_schema.feng_shui import FengShuiRuleId


@pytest.mark.parametrize(
    "field,value",
    [
        ("support_gap_cm", -1),
        ("desk_use_offset_cm", 1.5),
        ("entry_depth_cm", "100"),
        ("coffee_gap_min_cm", True),
        ("conversation_max_gap_cm", 1001),
    ],
)
def test_policy_lengths_are_bounded_whole_centimetres(field: str, value: object) -> None:
    with pytest.raises(ValidationError):
        FengShuiRoomPolicy.model_validate({field: value})


def test_table_gap_order_is_validated() -> None:
    with pytest.raises(ValidationError, match="minimum"):
        FengShuiRoomPolicy(coffee_gap_min_cm=61, coffee_gap_max_cm=60)


@pytest.mark.parametrize(
    "extra",
    [
        dict(semantics_confirmed="true"),
        dict(role="rug"),
        dict(facing_side="north"),
        dict(owned_item_id="owned"),
        dict(room_revision=1),
    ],
)
def test_confirmed_target_rejects_ambiguous_or_coerced_semantics(extra: dict) -> None:
    data = dict(item_id="item", product_id="product", role="bed")
    data.update(extra)
    with pytest.raises(ValidationError):
        FengShuiTarget.model_validate(data)


def test_v1_literal_and_enum_are_not_widened() -> None:
    from typing import get_args

    assert set(get_args(FengShuiRuleId)) == {
        "solid_headboard_support",
        "avoid_headboard_window",
        "avoid_foot_door_alignment",
    }
    old = {"profile": "spatial-bedroom-v1", "beds": []}
    config = TypeAdapter(FengShuiConfig | FengShuiRoomConfig).validate_python(old)
    assert type(config) is FengShuiConfig
    assert config.model_dump() == old
    with pytest.raises(ValidationError):
        FengShuiConfig(profile="spatial-room-v2")


def test_profile_union_preserves_the_v2_policy() -> None:
    data = {
        "profile": "spatial-room-v2",
        "policy": {"coffee_gap_min_cm": 42, "coffee_gap_max_cm": 58},
    }
    config = TypeAdapter(FengShuiConfig | FengShuiRoomConfig).validate_python(data)
    assert type(config) is FengShuiRoomConfig
    assert config.policy.coffee_gap_min_cm == 42
    assert config.policy.coffee_gap_max_cm == 58
    assert config.policy.desk_use_offset_cm == 30
