"""Unsupported needs and measured ownership survive the intake/agent boundary."""

from pathlib import Path

import pytest

from roomcraft_api.agent_tools import CatalogHit, ToolDispatcher, turn_state_for
from roomcraft_api.intake.catalogue_terms import catalogue_terms
from roomcraft_api.intake.models import IntakeRequest, IntakeResponse, WishProfile
from roomcraft_schema import Room
from roomcraft_schema.intake import IntakeRequest as SharedRequest
from roomcraft_schema.intake import IntakeResponse as SharedResponse


def room() -> Room:
    path = Path(__file__).parents[2] / "schema/examples/room.example.json"
    return Room.model_validate_json(path.read_bytes())


def propose(profile: WishProfile, **kwargs: object) -> dict[str, object]:
    state = turn_state_for(profile, catalogue_terms(profile), room(), **kwargs)
    dispatcher = ToolDispatcher(
        state, search=lambda _: [CatalogHit("desk-1", "desk", (), 5000, delivery_fee_cents=None)]
    )
    dispatcher.dispatch("search_catalog", {"category": "desk", "style": "minimal"})
    return dispatcher.dispatch(
        "propose_selection", {"items": [{"product_id": "desk-1", "priority": 1}]}
    )


def test_api_uses_shared_contracts() -> None:
    assert IntakeRequest is SharedRequest and IntakeResponse is SharedResponse


def test_unsupported_shelf_must_have_blocks_partial_plan() -> None:
    result = propose(WishProfile(must_haves=["desk", "shelving"]))
    assert result["reason"] == "unsupported_must_have"
    assert result["categories"] == ["shelving"]


def test_clothes_rail_does_not_satisfy_wardrobe() -> None:
    profile = WishProfile(must_haves=["wardrobe"])
    terms = catalogue_terms(profile, available={"clothes_rail"})
    assert terms.categories == [] and terms.unsupported_categories == ["wardrobe"]
    assert terms.alternative_categories == {"wardrobe": ["clothes_rail"]}
    assert propose(profile)["reason"] == "unsupported_must_have"


def test_model_owned_bed_does_not_satisfy_measured_requirement() -> None:
    result = propose(WishProfile(must_haves=["desk", "bed"], owned_items=["bed"]))
    assert result["reason"] == "must_have_missing" and result["categories"] == ["bed"]


def test_caller_measured_owned_mapping_satisfies_bed() -> None:
    assert (
        propose(WishProfile(must_haves=["desk", "bed"]), owned_item_categories={"own_bed": "bed"})[
            "status"
        ]
        == "received"
    )


def test_owned_mapping_cannot_invent_a_measured_item() -> None:
    with pytest.raises(ValueError, match="measured retained"):
        propose(WishProfile(), owned_item_categories={"missing": "bed"})


def test_replaced_owned_item_cannot_satisfy_requirement() -> None:
    measured = room()
    measured.owned_items[0].mode = "replace"
    with pytest.raises(ValueError, match="measured retained"):
        turn_state_for(
            WishProfile(),
            catalogue_terms(WishProfile()),
            measured,
            owned_item_categories={"own_bed": "bed"},
        )
