"""One sequential EUR budget for a planning operation's generation and embeddings.

Reserve before every provider attempt; missing usage keeps the reservation. The caller
owns the ledger across tools, retries and revisions. No user text or credentials are stored.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

Purpose = Literal["generation", "embedding"]


class ApiCostLimit(ValueError):
    """No further paid attempt is allowed under this operation's budget."""


@dataclass(frozen=True, eq=False)
class CostReservation:
    purpose: Purpose
    amount_eur: Decimal


@dataclass(frozen=True)
class ApiCostEntry:
    purpose: Purpose
    amount_eur: Decimal
    basis: Literal["reported_usage", "conservative_reservation"]


def _amount(value: Decimal, *, positive: bool = False) -> Decimal:
    if (
        not isinstance(value, Decimal)
        or not value.is_finite()
        or value < 0
        or (positive and value == 0)
    ):
        raise ValueError("Cost values must be finite Decimal amounts in the declared currency")
    return value


class PlanCostLedger:
    """Sub-cent estimates, not an invoice. Share one instance, with sequential calls."""

    def __init__(self, cap_eur: Decimal, *, usd_to_eur: Decimal | None = None) -> None:
        self.cap_eur = _amount(cap_eur, positive=True)
        self.usd_to_eur = None if usd_to_eur is None else _amount(usd_to_eur, positive=True)
        self._accounted_eur = Decimal(0)
        self._pending: set[CostReservation] = set()
        self._entries: list[ApiCostEntry] = []

    @property
    def accounted_eur(self) -> Decimal:
        """Completed charges plus reservations for attempts still in progress."""
        return self._accounted_eur

    @property
    def entries(self) -> tuple[ApiCostEntry, ...]:
        return tuple(self._entries)

    def euros_from_usd(self, amount_usd: Decimal) -> Decimal:
        """Convert with the operator's configured rate; never assume currency parity."""
        if self.usd_to_eur is None:
            raise ValueError("USD-to-EUR conversion must be configured before paid embedding calls")
        return _amount(amount_usd) * self.usd_to_eur

    def reserve(self, purpose: Purpose, amount_eur: Decimal) -> CostReservation:
        """Reject over-cap attempts before a request; reservations count immediately."""
        amount_eur = _amount(amount_eur, positive=True)
        if purpose not in {"generation", "embedding"}:
            raise ValueError("Unknown API cost purpose")
        if self._accounted_eur + amount_eur > self.cap_eur:
            raise ApiCostLimit("PLAN_API_SPEND_LIMIT")
        reservation = CostReservation(purpose, amount_eur)
        self._pending.add(reservation)
        self._accounted_eur += amount_eur
        return reservation

    def settle(self, reservation: CostReservation, actual_eur: Decimal | None) -> None:
        """Unknown/failed calls retain their bound; a known overrun stays charged and fails."""
        if reservation not in self._pending:
            raise ValueError("Reservation is foreign or already settled")
        charge = reservation.amount_eur if actual_eur is None else _amount(actual_eur)
        self._pending.remove(reservation)
        self._accounted_eur += charge - reservation.amount_eur
        self._entries.append(
            ApiCostEntry(
                reservation.purpose,
                charge,
                "conservative_reservation" if actual_eur is None else "reported_usage",
            )
        )
        if self._accounted_eur > self.cap_eur:
            raise ApiCostLimit("PLAN_API_SPEND_LIMIT")
