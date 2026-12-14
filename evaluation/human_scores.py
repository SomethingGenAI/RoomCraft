"""Score anonymized human observations; never generate ratings or run a participant study."""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, StrictBool, StrictFloat, StrictInt, model_validator

from roomcraft_schema.common import StrictModel

from .dataset import Digest, sha256
from .freeze import _read

AnonymousId = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_-]{0,39}$")]
Likert = Annotated[StrictInt, Field(ge=1, le=5)]
Seconds = Annotated[StrictFloat, Field(ge=0, allow_inf_nan=False)]


class EditRating(StrictModel):
    case_id: AnonymousId
    rater_id: AnonymousId
    executed_as_intended: StrictBool


class TimedTask(StrictModel):
    outcome: Literal["buyable_plan", "stopped", "not_run"]
    elapsed_s: Seconds | None = None

    @model_validator(mode="after")
    def _timing(self) -> TimedTask:
        if (self.outcome == "not_run") != (self.elapsed_s is None):
            raise ValueError("run tasks need elapsed time; unrun tasks cannot have a duration")
        return self


class BlindPreference(StrictModel):
    """Collector assertions refer to private reviewed evidence, not a fit certificate."""

    pair_id: AnonymousId
    evidence_sha256: Digest
    system_on: Literal["left", "right"]
    choice: Literal["left", "right", "tie", "neither"]
    both_layouts_currently_verified: StrictBool
    same_plan_view: StrictBool
    identities_hidden: StrictBool


class ParticipantObservation(StrictModel):
    participant_id: AnonymousId
    eligibility: Literal["target_user", "team_pilot", "ineligible", "unknown"]
    consented: StrictBool
    # Missing items stay missing. A partial questionnaire is never imputed.
    sus: list[Likert | None] | None = Field(default=None, min_length=10, max_length=10)
    style: Likert | None = None
    layout: Likert | None = None
    comparison_order: Literal["roomcraft_first", "usual_first"] | None = None
    roomcraft_time: TimedTask | None = None
    usual_time: TimedTask | None = None
    blind: BlindPreference | None = None

    @model_validator(mode="after")
    def _consent_and_order(self) -> ParticipantObservation:
        observations = (
            self.sus,
            self.style,
            self.layout,
            self.comparison_order,
            self.roomcraft_time,
            self.usual_time,
            self.blind,
        )
        if not self.consented and any(value is not None for value in observations):
            raise ValueError("do not retain observations without consent")
        if (self.roomcraft_time is not None or self.usual_time is not None) and (
            self.comparison_order is None
        ):
            raise ValueError("timed comparisons require the actual condition order")
        return self


class HumanObservations(StrictModel):
    version: Literal["human-observations-1"] = "human-observations-1"
    purpose: Literal["development_pilot", "final_reporting"]
    # Register all cases and anonymous enrollees before inspecting results.
    edit_case_ids: list[AnonymousId] = Field(default_factory=list, max_length=2000)
    edit_rater_ids: list[AnonymousId] = Field(default_factory=list, max_length=2)
    edit_ratings: list[EditRating] = Field(default_factory=list, max_length=4000)
    participant_ids: list[AnonymousId] = Field(default_factory=list, max_length=1000)
    participants: list[ParticipantObservation] = Field(default_factory=list, max_length=1000)

    @model_validator(mode="after")
    def _registered_unique_records(self) -> HumanObservations:
        for ids in (self.edit_case_ids, self.edit_rater_ids, self.participant_ids):
            if len(ids) != len(set(ids)):
                raise ValueError("registration IDs must be unique")
        if self.edit_case_ids and len(self.edit_rater_ids) != 2:
            raise ValueError("edit assessment requires two distinct registered raters")
        keys = [(rating.case_id, rating.rater_id) for rating in self.edit_ratings]
        if len(keys) != len(set(keys)):
            raise ValueError("duplicate edit rating")
        if any(
            rating.case_id not in self.edit_case_ids or rating.rater_id not in self.edit_rater_ids
            for rating in self.edit_ratings
        ):
            raise ValueError("unregistered edit case or rater")
        ids = [participant.participant_id for participant in self.participants]
        if len(ids) != len(set(ids)) or not set(ids) <= set(self.participant_ids):
            raise ValueError("duplicate or unregistered participant")
        return self


def sus_score(responses: list[int | None]) -> float | None:
    """Brooke SUS: odd answers minus 1, 5 minus even answers; multiply total by 2.5."""
    if len(responses) != 10 or any(
        value is not None and (type(value) is not int or not 1 <= value <= 5) for value in responses
    ):
        raise ValueError("SUS requires exactly ten integer 1–5 answers or explicit missing values")
    if any(value is None for value in responses):
        return None
    return 2.5 * sum(
        value - 1 if index % 2 == 0 else 5 - value for index, value in enumerate(responses)
    )


def _mean(values: list[float | int]) -> float | None:
    return statistics.mean(values) if values else None


def score_observations(observations: HumanObservations) -> dict[str, object]:
    """Report conditional scores and missingness; assertions do not establish real fieldwork."""
    data = HumanObservations.model_validate(observations.model_dump())
    ratings = {(r.case_id, r.rater_id): r.executed_as_intended for r in data.edit_ratings}
    pairs = [
        [ratings.get((case, rater)) for rater in data.edit_rater_ids] for case in data.edit_case_ids
    ]
    complete = [pair for pair in pairs if all(value is not None for value in pair)]
    successes = sum(all(value is True for value in pair) for pair in pairs)
    total = len(pairs)
    edits = {
        "registered_cases": total,
        "complete_two_rater_cases": len(complete),
        "missing_rating_cases": total - len(complete),
        "both_raters_success": successes,
        "disagreements": sum(pair[0] != pair[1] for pair in complete),
        "agreement_rate_complete_pairs": (
            sum(pair[0] == pair[1] for pair in complete) / len(complete) if complete else None
        ),
        "conservative_success_rate_all_registered": successes / total if total else None,
        "per_rater": {
            rater: {
                "rated": sum((case, rater) in ratings for case in data.edit_case_ids),
                "success": sum(ratings.get((case, rater)) is True for case in data.edit_case_ids),
            }
            for rater in data.edit_rater_ids
        },
        "at_least_40_cases_and_complete_ratings": total >= 40 and len(complete) == total,
        "threshold_85_percent_with_complete_coverage": (
            successes / total >= 0.85 if total >= 40 and len(complete) == total else None
        ),
    }
    participants = [p for p in data.participants if p.consented and p.eligibility == "target_user"]
    count = len(participants)
    sus = {p.participant_id: sus_score(p.sus) if p.sus is not None else None for p in participants}
    sus_complete = [value for value in sus.values() if value is not None]
    style = [p.style for p in participants if p.style is not None]
    layout = [p.layout for p in participants if p.layout is not None]
    times = [
        p
        for p in participants
        if p.roomcraft_time is not None
        and p.usual_time is not None
        and p.roomcraft_time.outcome == p.usual_time.outcome == "buyable_plan"
    ]
    deltas = [p.roomcraft_time.elapsed_s - p.usual_time.elapsed_s for p in times]
    blind = [
        p.blind
        for p in participants
        if p.blind is not None
        and p.blind.both_layouts_currently_verified
        and p.blind.same_plan_view
        and p.blind.identities_hidden
    ]
    system_wins = sum(b.choice == b.system_on for b in blind)
    baseline_wins = sum(b.choice in {"left", "right"} and b.choice != b.system_on for b in blind)
    mean_sus = _mean(sus_complete)
    return {
        "version": "human-scores-1",
        "purpose": data.purpose,
        "kpi_completion_certified": False,
        "edits": edits,
        "cohort": {
            "registered": len(data.participant_ids),
            "missing_records": len(data.participant_ids) - len(data.participants),
            "consenting_target_users": count,
            "team_pilots_excluded": sum(p.eligibility == "team_pilot" for p in data.participants),
            "other_or_unconsented_excluded": len(data.participants)
            - count
            - sum(p.eligibility == "team_pilot" for p in data.participants),
        },
        "sus": {
            "scores": sus,
            "complete": len(sus_complete),
            "missing_or_partial": count - len(sus_complete),
            "mean_complete_responses": mean_sus,
            "threshold_70_with_at_least_5_complete_target_users": (
                mean_sus >= 70 if len(sus_complete) >= 5 else None
            ),
        },
        "ratings": {
            "style_mean_complete": _mean(style),
            "style_complete": len(style),
            "style_missing": count - len(style),
            "layout_mean_complete": _mean(layout),
            "layout_complete": len(layout),
            "layout_missing": count - len(layout),
        },
        "time_comparison": {
            "per_method": {
                method: {
                    "attempted": sum(t is not None and t.outcome != "not_run" for t in tasks),
                    "stopped": sum(t is not None and t.outcome == "stopped" for t in tasks),
                    "not_run": sum(t is not None and t.outcome == "not_run" for t in tasks),
                    "missing": sum(t is None for t in tasks),
                }
                for method, tasks in {
                    "roomcraft": [p.roomcraft_time for p in participants],
                    "usual": [p.usual_time for p in participants],
                }.items()
            },
            "both_reached_buyable_plan": len(times),
            "incomplete_pairs": count - len(times),
            "roomcraft_faster": sum(delta < 0 for delta in deltas),
            "equal": sum(delta == 0 for delta in deltas),
            "roomcraft_slower": sum(delta > 0 for delta in deltas),
            "mean_roomcraft_minus_usual_seconds_complete_pairs": _mean(deltas),
            "paired_roomcraft_median_s": (
                statistics.median(p.roomcraft_time.elapsed_s for p in times) if times else None
            ),
            "paired_usual_median_s": (
                statistics.median(p.usual_time.elapsed_s for p in times) if times else None
            ),
            "paired_differences_s": {
                p.participant_id: delta for p, delta in zip(times, deltas, strict=True)
            },
            "roomcraft_buyable_plan_count": sum(
                p.roomcraft_time is not None and p.roomcraft_time.outcome == "buyable_plan"
                for p in participants
            ),
            "usual_buyable_plan_count": sum(
                p.usual_time is not None and p.usual_time.outcome == "buyable_plan"
                for p in participants
            ),
            "roomcraft_first_count": sum(
                p.comparison_order == "roomcraft_first" for p in participants
            ),
            "usual_first_count": sum(p.comparison_order == "usual_first" for p in participants),
        },
        "blind_preference": {
            "review_asserted_valid_pairs": len(blind),
            "missing_or_invalid_pairs": count - len(blind),
            "missing_pairs": sum(p.blind is None for p in participants),
            "invalid_pairs": sum(p.blind is not None for p in participants) - len(blind),
            "system": system_wins,
            "baseline": baseline_wins,
            "tie": sum(b.choice == "tie" for b in blind),
            "neither": sum(b.choice == "neither" for b in blind),
            "system_share_including_ties_and_neither": system_wins / len(blind) if blind else None,
        },
        "limitations": [
            "Collector assertions do not establish actual participants, consent or eligibility.",
            "Digests reference evidence; they do not prove geometry, blinding or buyability.",
            "Missing ratings, failed tasks and incomplete comparisons are reported, never imputed.",
            "Conditional means are not whole-cohort success, significance or causal evidence.",
            "Team pilots are excluded; development observations are not final KPI evidence.",
            "Human methods/two-rater policy need team review; this tool conducts no study.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    args = parser.parse_args()
    try:
        raw, value = _read(args.input.parent, args.input.name)
        summary = score_observations(HumanObservations.model_validate(value))
        summary["observations_sha256"] = sha256(raw)
        summary["scorer_sha256"] = sha256(Path(__file__).read_bytes())
        print(json.dumps(summary, indent=2, allow_nan=False))
        return 0
    except (OSError, ValueError, RecursionError) as exc:
        # Validation errors can contain supplied values; do not print private records.
        print(f"Human observation scoring failed ({type(exc).__name__}).", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
