"""Private operator-run spend journal; separate from B's product session storage.

The same allowance survives interrupted embedding/comparison/smoke runs. Persist each
reservation before a provider request; unknown interrupted usage stays charged. No
credentials, room data or prompts are recorded here.
"""

from __future__ import annotations

import json
import os
import tempfile
from decimal import Decimal
from pathlib import Path
from typing import Literal, Self

from pydantic import Field

from roomcraft_schema.common import StrictModel

from .api_cost import CostReservation, PlanCostLedger, Purpose


class _State(StrictModel):
    version: Literal[1] = 1
    cap_eur: Decimal = Field(ge=0, allow_inf_nan=False)
    usd_to_eur: Decimal = Field(gt=0, allow_inf_nan=False)
    accounted_eur: Decimal = Field(ge=0, allow_inf_nan=False)


class OperatorCostLedger(PlanCostLedger):
    """One POSIX operator owns a durable run budget until close(), including retries.

    Restored totals include completed estimates and any unresolved reservation. Prior
    provider receipts are separate artifacts; ``entries`` describes this invocation only.
    This is not a web session or an invoice.
    """

    def __init__(self, path: Path, cap_eur: Decimal, *, usd_to_eur: Decimal) -> None:
        super().__init__(cap_eur, usd_to_eur=usd_to_eur)
        try:
            import fcntl
        except ImportError:
            raise ValueError("Operator spend journaling requires POSIX file locks") from None
        self.path = path
        self._lock_fd: int | None = None
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        try:
            self._lock_fd = os.open(
                str(path) + ".lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600
            )
            fcntl.flock(self._lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            try:
                fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
            except FileNotFoundError:
                self._save()
            else:
                with os.fdopen(fd, "rb") as handle:
                    state = _State.model_validate_json(handle.read(4097))
                if state.cap_eur != cap_eur or state.usd_to_eur != usd_to_eur:
                    raise ValueError("Existing operator allowance/configuration cannot be reset")
                if state.accounted_eur > state.cap_eur:
                    raise ValueError("Existing operator allowance is already exceeded")
                self._accounted_eur = state.accounted_eur
        except BaseException:
            self.close()
            raise

    def _save(self) -> None:
        state = _State(
            cap_eur=self.cap_eur, usd_to_eur=self.usd_to_eur, accounted_eur=self.accounted_eur
        )
        fd, name = tempfile.mkstemp(prefix=".spend-", dir=self.path.parent)
        temporary = Path(name)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(state.model_dump(mode="json"), handle, sort_keys=True)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, self.path)
            directory = os.open(self.path.parent, os.O_RDONLY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
        finally:
            temporary.unlink(missing_ok=True)

    def reserve(self, purpose: Purpose, amount_eur: Decimal) -> CostReservation:
        if self._lock_fd is None:
            raise ValueError("Operator ledger is closed")
        reservation = super().reserve(purpose, amount_eur)
        self._save()  # An I/O error stops the caller before sending a provider request.
        return reservation

    def settle(self, reservation: CostReservation, actual_eur: Decimal | None) -> None:
        if self._lock_fd is None:
            raise ValueError("Operator ledger is closed")
        try:
            super().settle(reservation, actual_eur)
        finally:
            self._save()  # A failed write retains the earlier on-disk reservation.

    def close(self) -> None:
        if self._lock_fd is not None:
            os.close(self._lock_fd)
            self._lock_fd = None

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()
