"""Compare registered physical measurements; never certify a room or invent observations."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from decimal import Decimal, localcontext
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BeforeValidator, Field, model_validator

from roomcraft_schema.common import StrictModel

from .dataset import Digest, sha256
from .freeze import _read
from .human_scores import AnonymousId


def _centimetres(value: object) -> Decimal:
    # JSON strings preserve raw tape precision without binary floating-point arithmetic.
    if not isinstance(value, str) or not re.fullmatch(
        r"-?(?:0|[1-9][0-9]{0,6})(?:[.][0-9]{1,3})?", value
    ):
        raise ValueError("centimetres require a finite decimal string, at most three decimals")
    return Decimal(value)


Centimetres = Annotated[Decimal, BeforeValidator(_centimetres)]
NonnegativeCm = Annotated[Centimetres, Field(ge=0)]
Feature = Literal[
    "footprint_x",
    "footprint_y",
    "footprint_width",
    "footprint_depth",
    "reserved_use_space",
    "walkway_width",
    "ceiling_height",
    "furniture_height",
    "door_swing_space",
    "furniture_operation_travel",
]
Method = Literal["tape_marking", "room_measurement", "actual_furniture"]


def _valid_extent(feature: Feature, value: Decimal) -> None:
    if feature in {"footprint_width", "footprint_depth", "furniture_height"} and value <= 0:
        raise ValueError("furniture extents must be positive")
    if feature not in {"footprint_x", "footprint_y"} and value < 0:
        raise ValueError("physical space, height and travel cannot be negative")


class PhysicalClaim(StrictModel):
    id: AnonymousId
    feature: Feature
    # Opaque item/feature ID; identifying room descriptions do not belong here.
    target_id: AnonymousId
    planned_cm: Centimetres
    tolerance_cm: NonnegativeCm

    @model_validator(mode="after")
    def _planned_extent(self) -> PhysicalClaim:
        _valid_extent(self.feature, self.planned_cm)
        return self


class PhysicalRoom(StrictModel):
    id: AnonymousId
    source_group: AnonymousId
    origin: Literal["tape_measured", "online_only", "synthetic", "unknown"]
    room_sha256: Digest
    plan_sha256: Digest
    checker_report_sha256: Digest
    consent_evidence_sha256: Digest
    claims: list[PhysicalClaim] = Field(min_length=1, max_length=2000)

    @model_validator(mode="after")
    def _unique_claims(self) -> PhysicalRoom:
        if len({claim.id for claim in self.claims}) != len(self.claims):
            raise ValueError("duplicate room claim")
        return self


class PhysicalRegistration(StrictModel):
    version: Literal["physical-registration-1"] = "physical-registration-1"
    purpose: Literal["development_pilot", "final_reporting"]
    protocol_sha256: Digest
    measurer_ids: list[AnonymousId] = Field(default_factory=list, max_length=100)
    rooms: list[PhysicalRoom] = Field(default_factory=list, max_length=100)

    @model_validator(mode="after")
    def _identities(self) -> PhysicalRegistration:
        if self.rooms and not self.measurer_ids:
            raise ValueError("register at least one measurer")
        for ids in (
            self.measurer_ids,
            [room.id for room in self.rooms],
            [room.source_group for room in self.rooms],
            [room.room_sha256 for room in self.rooms],
        ):
            if len(ids) != len(set(ids)):
                raise ValueError("duplicate measurer, room or source identity")
        return self


class PhysicalObservation(StrictModel):
    room_id: AnonymousId
    claim_id: AnonymousId
    state: Literal["measured", "not_checked"]
    measurer_id: AnonymousId
    method: Method | None = None
    measured_cm: Centimetres | None = None
    uncertainty_cm: NonnegativeCm | None = None
    evidence_sha256: Digest | None = None
    not_checked_reason: (
        Literal[
            "unavailable_item", "no_access", "not_safe", "instrument_unavailable", "not_attempted"
        ]
        | None
    ) = None

    @model_validator(mode="after")
    def _measurement(self) -> PhysicalObservation:
        values = (self.method, self.measured_cm, self.uncertainty_cm, self.evidence_sha256)
        if self.state == "measured":
            if any(value is None for value in values) or self.not_checked_reason is not None:
                raise ValueError("measured claims need method, value, uncertainty and evidence")
        elif any(value is not None for value in values) or self.not_checked_reason is None:
            raise ValueError("unchecked claims need a reason and cannot contain measurements")
        return self


class PhysicalObservations(StrictModel):
    version: Literal["physical-observations-1"] = "physical-observations-1"
    registration_sha256: Digest
    observations: list[PhysicalObservation] = Field(default_factory=list, max_length=200_000)

    @model_validator(mode="after")
    def _unique_observations(self) -> PhysicalObservations:
        keys = [(row.room_id, row.claim_id) for row in self.observations]
        if len(keys) != len(set(keys)):
            raise ValueError("duplicate observation; preserve repeats in a separate version")
        return self


def _number(value: Decimal) -> str:
    return format(value, "f") if value else "0"


def score_physical(
    registration: PhysicalRegistration,
    observations: PhysicalObservations,
    *,
    registration_sha256: str,
) -> dict[str, object]:
    """Exact decimal difference/uncertainty arithmetic over every registered claim."""
    if observations.registration_sha256 != registration_sha256:
        raise ValueError("observations refer to different registration bytes")
    registered = {
        (room.id, claim.id): claim for room in registration.rooms for claim in room.claims
    }
    by_key = {(row.room_id, row.claim_id): row for row in observations.observations}
    if not set(by_key) <= set(registered):
        raise ValueError("unregistered room or claim")
    if any(row.measurer_id not in registration.measurer_ids for row in by_key.values()):
        raise ValueError("unregistered measurer")
    methods: Counter[str] = Counter()
    rooms = []
    totals: Counter[str] = Counter()
    for room in registration.rooms:
        rows = []
        counts: Counter[str] = Counter()
        for claim in room.claims:
            row = by_key.get((room.id, claim.id))
            result: dict[str, object] = {
                "claim_id": claim.id,
                "target_id": claim.target_id,
                "feature": claim.feature,
                "planned_cm": _number(claim.planned_cm),
                "tolerance_cm": _number(claim.tolerance_cm),
                "state": "missing",
            }
            if row is not None and row.state == "not_checked":
                result.update(state="not_checked", reason=row.not_checked_reason)
            elif row is not None:
                if row.method == "tape_marking" and claim.feature not in {
                    "footprint_x",
                    "footprint_y",
                    "footprint_width",
                    "footprint_depth",
                    "reserved_use_space",
                    "walkway_width",
                }:
                    raise ValueError("tape marks cannot measure vertical or moving geometry")
                if claim.feature in {"furniture_height", "furniture_operation_travel"} and (
                    row.method != "actual_furniture"
                ):
                    raise ValueError("furniture height/travel needs the actual furniture")
                assert row.measured_cm is not None and row.uncertainty_cm is not None
                _valid_extent(claim.feature, row.measured_cm)
                # More than enough precision for the bounded decimal inputs, independent
                # of a caller changing the process's ambient Decimal context.
                with localcontext() as arithmetic:
                    arithmetic.prec = 24
                    difference = row.measured_cm - claim.planned_cm
                    low = difference - row.uncertainty_cm
                    high = difference + row.uncertainty_cm
                    magnitude = abs(difference)
                    if magnitude + row.uncertainty_cm <= claim.tolerance_cm:
                        outcome = "within_tolerance"
                    elif magnitude - row.uncertainty_cm > claim.tolerance_cm:
                        outcome = "discrepancy"
                    else:
                        outcome = "inconclusive"
                result.update(
                    state=outcome,
                    method=row.method,
                    measured_cm=_number(row.measured_cm),
                    uncertainty_cm=_number(row.uncertainty_cm),
                    difference_cm=_number(difference),
                    difference_interval_cm=[_number(low), _number(high)],
                    evidence_sha256=row.evidence_sha256,
                )
                methods[str(row.method)] += 1
            counts[str(result["state"])] += 1
            rows.append(result)
        totals.update(counts)
        rooms.append(
            {
                "room_id": room.id,
                "source_group": room.source_group,
                "origin": room.origin,
                "registered_claims": len(room.claims),
                "counts": dict(counts),
                "all_registered_claims_measured": not (counts["missing"] or counts["not_checked"]),
                "all_registered_claims_within_tolerance": counts["within_tolerance"]
                == len(room.claims),
                "claims": rows,
            }
        )
    measured = sum(totals[k] for k in ("within_tolerance", "discrepancy", "inconclusive"))
    return {
        "purpose": registration.purpose,
        "kpi_completion_certified": False,
        "registration_sha256": registration_sha256,
        "registered_rooms": len(registration.rooms),
        "registered_tape_measured_rooms": sum(
            r.origin == "tape_measured" for r in registration.rooms
        ),
        "tape_measured_rooms_with_all_registered_claims_measured": sum(
            r["origin"] == "tape_measured" and r["all_registered_claims_measured"] for r in rooms
        ),
        "registered_claims": len(registered),
        "measured_claims": measured,
        "counts": {
            name: totals[name]
            for name in (
                "within_tolerance",
                "discrepancy",
                "inconclusive",
                "missing",
                "not_checked",
            )
        },
        "methods": dict(methods),
        "within_tolerance_share_all_registered": (
            totals["within_tolerance"] / len(registered) if registered else None
        ),
        "rooms": rooms,
        "limitations": [
            "Measurement comparisons do not certify geometric fit or structural safety.",
            "Hashes do not authenticate consent, planned values or real rooms.",
            "Review registration against the exact room/plan/report before measurement.",
            "Humans supply tolerance and uncertainty; neither has a zero default.",
            "Tape marks do not prove furniture motion, vertical clearance or usability.",
            "Coverage concerns registered claims only; a human must review protocol completeness.",
            "Missing, unchecked and inconclusive results cannot become confirmed matches.",
            "Plan agreement does not prove plan validity or completion of the K1 study.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registration", required=True, type=Path)
    parser.add_argument("--observations", required=True, type=Path)
    args = parser.parse_args()
    try:
        raw_registration, value = _read(args.registration.parent, args.registration.name)
        registration = PhysicalRegistration.model_validate(value)
        raw_observations, value = _read(args.observations.parent, args.observations.name)
        observations = PhysicalObservations.model_validate(value)
        result = score_physical(
            registration, observations, registration_sha256=sha256(raw_registration)
        )
        result["observations_sha256"] = sha256(raw_observations)
        result["scorer_sha256"] = sha256(Path(__file__).read_bytes())
        print(json.dumps(result, indent=2, allow_nan=False))
        return 0
    except (OSError, ValueError, RecursionError) as exc:
        print(f"Physical observation scoring failed ({type(exc).__name__}).", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
