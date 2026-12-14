"""Previous product identities reach the solver only as advisory positions."""

from dataclasses import replace
from decimal import Decimal

import pytest
from test_catalogue_rag_flow import load_real_inputs
from test_orchestrator import LedgerModel, proposal, setup
from test_planning_service import SETTINGS, FakeProducer, request, runtime

from roomcraft_api.api_cost import PlanCostLedger
from roomcraft_api.orchestrator import previous_placements
from roomcraft_api.planning_service import PlanningResult, PreviousPlan, run_planning
from roomcraft_schema import ItemPlacement
from roomcraft_schema.intake import WishProfile

# End-to-end planning flow (real catalogue + solver); deselect with -m 'not slow'.
pytestmark = pytest.mark.slow


def test_prior_pose_mapping_matches_products_even_when_new_item_ids_differ() -> None:
    _, inputs, _ = setup()
    old = inputs.original.model_copy(deep=True)
    old.placements = [ItemPlacement(item=i.id, x_cm=100, y_cm=100, rotation=90) for i in old.items]
    current = old.model_copy(deep=True)
    for item in current.items:
        item.id = item.product_id
    mapped = previous_placements(replace(inputs, previous_plan=old), current)
    assert {p.item for p in mapped} == {i.id for i in current.items}
    assert all((p.x_cm, p.y_cm, p.rotation) == (100, 100, 90) for p in mapped)
    assert all(not i.pinned for i in current.items)
    current.items[0].product_id = "swapped-product"
    mapped = previous_placements(replace(inputs, previous_plan=old), current)
    assert current.items[0].id not in {p.item for p in mapped}
    old.room_revision += 1
    assert previous_placements(replace(inputs, previous_plan=old), current) == []


def test_unchanged_unpinned_edit_preserves_verified_positions_through_the_real_service() -> None:
    data, products = request(profile=WishProfile(must_haves=["desk"]))
    products = [products[1]]
    _, _, _, queries, as_of = load_real_inputs()

    def solve() -> PlanningResult:
        return run_planning(
            data,
            LedgerModel(proposal(products), refuse_after=99),
            runtime=runtime(),
            settings=SETTINGS,
            ledger=PlanCostLedger(Decimal("1")),
            producer_factory=lambda settings, ledger, deadline=None: FakeProducer(queries),
            now=lambda: as_of,
        )

    first = solve()
    assert first.outcome.released
    data.previous = PreviousPlan(first.outcome.plan)
    second = solve()
    assert second.outcome.released
    assert {p.item: p for p in second.outcome.plan.placements} == {
        p.item: p for p in first.outcome.plan.placements
    }
    assert all(not item.pinned for item in second.outcome.plan.items)
