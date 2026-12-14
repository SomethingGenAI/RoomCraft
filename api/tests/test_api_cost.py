"""Shared generation/embedding limits; no live provider calls or currency assumptions."""

from decimal import Decimal

import pytest

from roomcraft_api.api_cost import ApiCostLimit, PlanCostLedger


def test_generation_and_embedding_reserve_the_same_remaining_budget() -> None:
    ledger = PlanCostLedger(Decimal("0.50"), usd_to_eur=Decimal("0.9"))
    generation = ledger.reserve("generation", Decimal("0.40"))
    with pytest.raises(ApiCostLimit):
        ledger.reserve("embedding", Decimal("0.100001"))
    ledger.settle(generation, Decimal("0.30"))
    embedding = ledger.reserve("embedding", ledger.euros_from_usd(Decimal("0.20")))
    ledger.settle(embedding, None)
    assert ledger.accounted_eur == Decimal("0.48")
    assert [entry.basis for entry in ledger.entries] == [
        "reported_usage",
        "conservative_reservation",
    ]


def test_zero_allowance_refuses_every_paid_reservation() -> None:
    ledger = PlanCostLedger(Decimal(0))
    with pytest.raises(ApiCostLimit, match="PLAN_API_SPEND_LIMIT"):
        ledger.reserve("generation", Decimal("0.000001"))
    with pytest.raises(ApiCostLimit, match="PLAN_API_SPEND_LIMIT"):
        ledger.reserve("embedding", Decimal("0.000001"))
    assert ledger.accounted_eur == 0 and ledger.entries == ()


def test_missing_usage_and_pending_requests_never_look_free() -> None:
    ledger = PlanCostLedger(Decimal("0.50"))
    first = ledger.reserve("generation", Decimal("0.25"))
    ledger.reserve("embedding", Decimal("0.25"))
    ledger.settle(first, None)
    assert ledger.accounted_eur == Decimal("0.50")
    with pytest.raises(ApiCostLimit):
        ledger.reserve("generation", Decimal("0.000001"))


def test_unexpected_overrun_is_recorded_and_stops_further_calls() -> None:
    ledger = PlanCostLedger(Decimal("0.50"))
    ticket = ledger.reserve("generation", Decimal("0.40"))
    with pytest.raises(ApiCostLimit):
        ledger.settle(ticket, Decimal("0.51"))
    assert ledger.accounted_eur == ledger.entries[0].amount_eur == Decimal("0.51")
    with pytest.raises(ApiCostLimit):
        ledger.reserve("embedding", Decimal("0.01"))


def test_foreign_or_repeated_settlement_cannot_refund_another_attempt() -> None:
    first, second = PlanCostLedger(Decimal("0.5")), PlanCostLedger(Decimal("0.5"))
    a, b = first.reserve("generation", Decimal("0.1")), second.reserve("generation", Decimal("0.1"))
    with pytest.raises(ValueError):
        first.settle(b, Decimal(0))
    first.settle(a, Decimal("0.02"))
    with pytest.raises(ValueError):
        first.settle(a, Decimal(0))
    assert first.accounted_eur == Decimal("0.02")
    assert second.accounted_eur == Decimal("0.1")


@pytest.mark.parametrize("amount", [Decimal("NaN"), Decimal("Infinity"), Decimal("-1"), 0.5])
def test_invalid_costs_cannot_bypass_the_cap(amount: object) -> None:
    with pytest.raises(ValueError):
        PlanCostLedger(amount)


def test_usd_costs_require_a_real_configured_conversion() -> None:
    with pytest.raises(ValueError, match="configured"):
        PlanCostLedger(Decimal("0.5")).euros_from_usd(Decimal("0.1"))
