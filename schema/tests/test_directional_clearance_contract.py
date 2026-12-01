"""Whole-centimetre side clearances and historical shared-input identities."""

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from roomcraft_schema import OwnedItem, Plan, ProductSnapshot, Room, compute_input_hash


@pytest.mark.parametrize("field", ["left_clearance_cm", "back_clearance_cm", "right_clearance_cm"])
@pytest.mark.parametrize("value", [-1, 1.5, "20", True])
@pytest.mark.parametrize("owned", [False, True])
def test_side_clearances_reject_noninteger_or_negative_values(
    field: str, value: object, owned: bool
) -> None:
    raw = {
        "w_cm": 50,
        "d_cm": 50,
        "height_cm": 75,
        "front_clearance_cm": 0,
        field: value,
    }
    if owned:
        raw.update(id="owned", label="Authored item", mode="place_anywhere")
        model = OwnedItem
    else:
        raw.update(price_cents=10000, delivery_fee_cents=0, price_checked_at="2026-11-28")
        model = ProductSnapshot
    with pytest.raises(ValidationError):
        model.model_validate(raw)


@pytest.mark.parametrize("side", ["left", "back", "right"])
def test_new_zero_fields_keep_historical_example_hash_and_nonzero_invalidates(side: str) -> None:
    examples = Path(__file__).resolve().parents[1] / "examples"
    room = Room.model_validate_json((examples / "room.example.json").read_bytes())
    raw = json.loads((examples / "plan.example.json").read_bytes())
    plan = Plan.model_validate(raw)
    original_hash = plan.verification.input_hash
    assert compute_input_hash(plan, room) == original_hash
    product = next(item for item in plan.items if item.source == "catalogue")
    assert getattr(product.snapshot, side + "_clearance_cm") == 0
    setattr(product.snapshot, side + "_clearance_cm", 1)
    assert compute_input_hash(plan, room) != original_hash
