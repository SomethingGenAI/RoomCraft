"""Reject proven shortfalls before any planning call, after wish intake."""

import logging
from decimal import Decimal

import pytest
from test_catalogue_rag_flow import load_real_inputs
from test_orchestrator import LedgerModel, proposal
from test_planning_service import FakeProducer, request, run, runtime

from roomcraft_api.agent_selection import must_have_minimum
from roomcraft_api.agent_tools import TurnState
from roomcraft_api.api_cost import PlanCostLedger
from roomcraft_api.catalogue import validate_catalogue
from roomcraft_api.planning_service import PlanRequestData, start_plan
from roomcraft_schema import CatalogueItem
from roomcraft_schema.catalogue import CatalogueValidation

pytestmark = pytest.mark.slow

REASON = "budget_below_must_have_minimum"


def validation_for(data: PlanRequestData) -> CatalogueValidation:
    return validate_catalogue(
        runtime().catalogue,
        postal_code=data.destination.postal_code,
        as_of=load_real_inputs()[-1],
        fulfilment_mode=data.destination.fulfilment_mode,
        pickup_store_id=data.destination.pickup_store_id,
        bed_access_profile=data.destination.bed_access_profile,
    )


def prices(validation: CatalogueValidation, category: str) -> list[tuple[int, str]]:
    """(price, product) for every product eligible here in one catalogue category."""
    categories = {p.id: p.category for p in runtime().catalogue.products}
    return sorted(
        (a.snapshot.price_cents, a.product_id)
        for a in validation.assessments
        if a.eligible and categories[a.product_id] == category
    )


def minimum(state: TurnState, data: PlanRequestData) -> tuple[int, list[str]]:
    validation = validation_for(data)
    return must_have_minimum(state, start_plan(data, validation), runtime().catalogue, validation)


def test_minimum_is_the_cheapest_product_per_must_have() -> None:
    data, _ = request()
    validation = validation_for(data)
    state = TurnState(must_have_categories=frozenset({"bed", "desk"}))
    expected = prices(validation, "bed")[0][0] + prices(validation, "desk")[0][0]
    assert minimum(state, data) == (expected, ["bed", "desk"])


def test_retained_owned_furniture_covers_its_must_have() -> None:
    data, _ = request()
    state = TurnState(
        must_have_categories=frozenset({"bed", "desk"}), owned_categories=frozenset({"bed"})
    )
    assert minimum(state, data) == (prices(validation_for(data), "desk")[0][0], ["desk"])


def test_products_the_user_cannot_get_are_not_the_cheapest_option() -> None:
    data, _ = request()
    (cheapest, sku), (second, _) = prices(validation_for(data), "desk")[:2]
    passed = TurnState(
        must_have_categories=frozenset({"desk"}), excluded_product_ids=frozenset({sku})
    )
    assert minimum(passed, data) == (second, ["desk"])
    products = {p.id: p for p in runtime().catalogue.products}
    tag = next(
        t for _, key in prices(validation_for(data), "desk") for t in products[key].style_tags
    )
    allowed = [
        price
        for price, key in prices(validation_for(data), "desk")
        if tag not in products[key].style_tags
    ]
    disliked = TurnState(
        must_have_categories=frozenset({"desk"}), disliked_attribute_tags=frozenset({tag})
    )
    assert minimum(disliked, data) == (allowed[0], ["desk"]) and allowed[0] >= cheapest


def test_a_pinned_product_counts_at_its_price_and_covers_its_category() -> None:
    data, _ = request()
    validation = validation_for(data)
    price, sku = prices(validation, "desk")[-1]  # the dearest desk, pinned by the user
    snapshot = next(a.snapshot for a in validation.assessments if a.product_id == sku)
    original = start_plan(data, validation)
    original.items.append(
        CatalogueItem(
            id="item_desk",
            source="catalogue",
            product_id=sku,
            snapshot=snapshot,
            role="must_have",
            priority=1,
            pinned=True,
        )
    )
    state = TurnState(must_have_categories=frozenset({"bed", "desk"}))
    got = must_have_minimum(state, original, runtime().catalogue, validation)
    assert got == (price + prices(validation, "bed")[0][0], ["bed"])


def test_explicit_choices_count_once_and_use_the_current_catalogue_price() -> None:
    data, _ = request()
    validation = validation_for(data)
    price, sku = prices(validation, "desk")[-1]
    data.retained_product_ids = (sku,)
    state = TurnState(
        must_have_categories=frozenset({"desk", "bed"}),
        retained_product_ids=frozenset({sku}),
        owned_categories=frozenset({"bed"}),
    )
    assert minimum(state, data) == (price, [])


def planned(
    budget_cents: int, caplog: pytest.LogCaptureFixture
) -> tuple[object, LedgerModel, FakeProducer]:
    caplog.set_level(logging.INFO)
    data, products = request(budget_cents=budget_cents)
    model = LedgerModel(proposal(products), refuse_after=99)
    producer = FakeProducer(load_real_inputs()[3])
    return run(data, model, producer, PlanCostLedger(Decimal("1"))).outcome, model, producer  # type: ignore[attr-defined]


def request_minimum() -> int:
    data, _ = request()
    return minimum(TurnState(must_have_categories=frozenset(data.profile.must_haves)), data)[0]


def test_a_budget_below_the_minimum_stops_before_any_paid_call(
    caplog: pytest.LogCaptureFixture,
) -> None:
    outcome, model, producer = planned(request_minimum() - 1, caplog)
    assert (outcome.status, outcome.reason, outcome.plan) == ("user_action_required", REASON, None)  # type: ignore[attr-defined]
    assert outcome.rejection["categories"] == ["bed", "desk"]  # type: ignore[attr-defined]
    assert outcome.rejection["minimum_cents"] == request_minimum()  # type: ignore[attr-defined]
    assert model.histories == [] and producer.texts == []
    summary = next(r.getMessage() for r in caplog.records if r.getMessage().startswith("planning "))
    assert f"input_rejection={REASON}" in summary and "llm_calls=0" in summary


def test_a_budget_exactly_at_the_minimum_is_planned_as_usual(
    caplog: pytest.LogCaptureFixture,
) -> None:
    outcome, model, producer = planned(request_minimum(), caplog)
    assert outcome.reason != REASON  # type: ignore[attr-defined]
    assert model.histories and producer.texts
