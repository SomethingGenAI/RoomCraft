"""Offline operator budget/cancellation checks; no provider is called."""

import os
from decimal import Decimal
from pathlib import Path

import pytest

from roomcraft_api.api_cost import ApiCostLimit
from roomcraft_api.operator_cost import OperatorCostLedger

pytestmark = pytest.mark.skipif(os.name != "posix", reason="operator-only POSIX journal")


def ledger(path: Path, cap: str = "5") -> OperatorCostLedger:
    return OperatorCostLedger(path, Decimal(cap), usd_to_eur=Decimal("0.97"))


def test_interrupted_reservation_survives_reopening(tmp_path: Path) -> None:
    path = tmp_path / "spend.json"
    with ledger(path) as first:
        first.reserve("embedding", Decimal("4.8"))
    with ledger(path) as resumed:
        assert resumed.accounted_eur == Decimal("4.8")
        with pytest.raises(ApiCostLimit):
            resumed.reserve("generation", Decimal("0.21"))
        resumed.reserve("generation", Decimal("0.20"))
    with ledger(path) as final:
        assert final.accounted_eur == Decimal("5")
    assert path.stat().st_mode & 0o777 == 0o600


def test_settlement_and_unknown_usage_both_survive_reopening(tmp_path: Path) -> None:
    path = tmp_path / "spend.json"
    with ledger(path) as first:
        first.settle(first.reserve("embedding", Decimal("0.5")), Decimal("0.1"))
        first.settle(first.reserve("generation", Decimal("0.5")), None)
    with ledger(path) as resumed:
        assert resumed.accounted_eur == Decimal("0.6")
        assert resumed.entries == ()  # Current-run receipts don't recount historical calls.


def test_second_operator_cannot_spend_the_same_remainder(tmp_path: Path) -> None:
    path = tmp_path / "spend.json"
    with ledger(path):
        with pytest.raises(BlockingIOError):
            ledger(path)
    with ledger(path) as resumed:
        assert resumed.accounted_eur == 0


def test_existing_cap_or_conversion_cannot_be_silently_reset(tmp_path: Path) -> None:
    path = tmp_path / "spend.json"
    with ledger(path):
        pass
    with pytest.raises(ValueError, match="cannot be reset"):
        ledger(path, cap="6")
    with pytest.raises(ValueError, match="cannot be reset"):
        OperatorCostLedger(path, Decimal("5"), usd_to_eur=Decimal("1"))


def test_io_error_blocks_requests_and_keeps_prior_reservation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "spend.json"
    with ledger(path) as first:
        ticket = first.reserve("embedding", Decimal("0.5"))

        def fail() -> None:
            raise OSError("authored write failure")

        monkeypatch.setattr(first, "_save", fail)
        with pytest.raises(OSError):
            first.settle(ticket, Decimal("0.1"))
    with ledger(path) as resumed:
        assert resumed.accounted_eur == Decimal("0.5")


def test_corrupt_or_symlinked_journal_fails_closed(tmp_path: Path) -> None:
    path = tmp_path / "spend.json"
    path.write_text('{"accounted_eur":"NaN"}')
    with pytest.raises(ValueError):
        ledger(path)
    path.unlink()
    target = tmp_path / "target.json"
    target.write_text("{}")
    path.symlink_to(target)
    with pytest.raises(OSError):
        ledger(path)
