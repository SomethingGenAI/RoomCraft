"""Invented observations test arithmetic only; these are not participants or KPI evidence."""

import json
from pathlib import Path

import pytest

from evaluation import human_scores as human


def _participant(identifier: str, **overrides: object) -> dict:
    return {
        "participant_id": identifier,
        "eligibility": "target_user",
        "consented": True,
        **overrides,
    }


def _data(*participants: dict, **overrides: object) -> human.HumanObservations:
    return human.HumanObservations.model_validate(
        {
            "purpose": "development_pilot",
            "participant_ids": [p["participant_id"] for p in participants],
            "participants": list(participants),
            **overrides,
        }
    )


@pytest.mark.parametrize(
    ("answers", "score"),
    [
        ([5, 1] * 5, 100),
        ([1, 5] * 5, 0),
        ([3] * 10, 50),
        ([4, 2] * 5, 75),
        ([2, 2, 4, 2, 4, 2, 4, 2, 4, 2], 70),
        ([None] + [3] * 9, None),
    ],
)
def test_sus_standard_scoring_and_no_missing_answer_imputation(
    answers: list, score: float | None
) -> None:
    assert human.sus_score(answers) == score


@pytest.mark.parametrize(
    "answers",
    [[3] * 9, [3] * 11, [0] + [3] * 9, [6] + [3] * 9, [True] + [3] * 9, [3.0] * 10, ["3"] * 10],
)
def test_sus_rejects_wrong_scale_types_or_question_count(answers: list) -> None:
    with pytest.raises(ValueError):
        human.sus_score(answers)


def test_empty_study_has_undefined_scores_not_success() -> None:
    result = human.score_observations(_data())
    assert result["kpi_completion_certified"] is False
    assert result["edits"]["conservative_success_rate_all_registered"] is None
    assert result["sus"]["mean_complete_responses"] is None
    assert result["sus"]["threshold_70_with_at_least_5_complete_target_users"] is None
    assert result["ratings"]["layout_mean_complete"] is None
    assert result["time_comparison"]["mean_roomcraft_minus_usual_seconds_complete_pairs"] is None
    assert result["blind_preference"]["system_share_including_ties_and_neither"] is None


def _edits() -> dict:
    cases = [f"e{index:03}" for index in range(40)]
    return {
        "edit_case_ids": cases,
        "edit_rater_ids": ["r1", "r2"],
        "edit_ratings": [
            {"case_id": case, "rater_id": rater, "executed_as_intended": index < 34}
            for index, case in enumerate(cases)
            for rater in ["r1", "r2"]
        ],
    }


def test_two_rater_85_percent_boundary_and_missing_case_denominator() -> None:
    data = _edits()
    result = human.score_observations(_data(**data))["edits"]
    assert result["registered_cases"] == result["complete_two_rater_cases"] == 40
    assert result["both_raters_success"] == 34
    assert result["threshold_85_percent_with_complete_coverage"] is True
    data["edit_ratings"].pop()
    result = human.score_observations(_data(**data))["edits"]
    assert result["conservative_success_rate_all_registered"] == 0.85
    assert result["missing_rating_cases"] == 1
    assert result["threshold_85_percent_with_complete_coverage"] is None


def test_disagreement_preserved_not_turned_into_success_by_majority_or_adjudication() -> None:
    data = _edits()
    data["edit_ratings"][0]["executed_as_intended"] = False
    result = human.score_observations(_data(**data))["edits"]
    assert result["both_raters_success"] == 33
    assert result["disagreements"] == 1
    assert result["agreement_rate_complete_pairs"] == 39 / 40
    assert result["threshold_85_percent_with_complete_coverage"] is False


@pytest.mark.parametrize(
    "change",
    [
        "duplicate_case",
        "duplicate_rater",
        "one_rater",
        "duplicate_rating",
        "unregistered_case",
        "unregistered_rater",
        "coerced_verdict",
    ],
)
def test_bad_edit_observations_rejected(change: str) -> None:
    data = _edits()
    if change == "duplicate_case":
        data["edit_case_ids"].append(data["edit_case_ids"][0])
    elif change == "duplicate_rater":
        data["edit_rater_ids"] = ["r1", "r1"]
    elif change == "one_rater":
        data["edit_rater_ids"] = ["r1"]
    elif change == "duplicate_rating":
        data["edit_ratings"].append(data["edit_ratings"][0])
    elif change == "unregistered_case":
        data["edit_ratings"][0]["case_id"] = "undeclared"
    elif change == "unregistered_rater":
        data["edit_ratings"][0]["rater_id"] = "undeclared"
    else:
        data["edit_ratings"][0]["executed_as_intended"] = "true"
    with pytest.raises(ValueError):
        _data(**data)


def test_pilots_unknowns_and_nonconsenting_records_cannot_inflate_eligible_sample() -> None:
    data = _data(
        _participant("p1", sus=[4, 2] * 5, style=4, layout=5),
        _participant("p2", sus=[3] * 10, style=2),
        _participant("p3", sus=[None] + [5, 1] * 4 + [1]),
        _participant("pilot", eligibility="team_pilot", sus=[5, 1] * 5, style=5, layout=5),
        _participant("unknown", eligibility="unknown", sus=[5, 1] * 5),
        _participant("declined", consented=False),
        participant_ids=["p1", "p2", "p3", "pilot", "unknown", "declined", "missing"],
    )
    result = human.score_observations(data)
    assert result["cohort"] == {
        "registered": 7,
        "missing_records": 1,
        "consenting_target_users": 3,
        "team_pilots_excluded": 1,
        "other_or_unconsented_excluded": 2,
    }
    assert result["sus"]["mean_complete_responses"] == 62.5
    assert result["sus"]["missing_or_partial"] == 1
    assert result["sus"]["threshold_70_with_at_least_5_complete_target_users"] is None
    assert result["ratings"] == {
        "style_mean_complete": 3,
        "style_complete": 2,
        "style_missing": 1,
        "layout_mean_complete": 5,
        "layout_complete": 1,
        "layout_missing": 2,
    }


def test_sus_five_eligible_complete_responses_is_only_conditional_threshold() -> None:
    data = _data(
        *[_participant(f"p{i}", sus=[4, 2] * 5) for i in range(5)], _participant("incomplete")
    )
    result = human.score_observations(data)
    assert result["sus"]["threshold_70_with_at_least_5_complete_target_users"] is True
    assert result["sus"]["missing_or_partial"] == 1
    assert result["kpi_completion_certified"] is False


@pytest.mark.parametrize(
    "overrides",
    [
        {"consented": False, "sus": [3] * 10},
        {"consented": "true"},
        {"style": True},
        {"layout": 6},
        {"name": "DO_NOT_PRINT_PRIVATE_NAME"},
        {"roomcraft_time": {"outcome": "buyable_plan", "elapsed_s": 5}},
    ],
)
def test_private_unknown_fields_no_consent_and_invalid_ratings_rejected(overrides: dict) -> None:
    with pytest.raises(ValueError):
        _data(_participant("p1", **overrides))


@pytest.mark.parametrize(
    "fields",
    [
        {"outcome": "buyable_plan"},
        {"outcome": "not_run", "elapsed_s": 1},
        {"outcome": "stopped", "elapsed_s": -1},
        {"outcome": "stopped", "elapsed_s": float("nan")},
        {"outcome": "stopped", "elapsed_s": True},
    ],
)
def test_time_censoring_and_invalid_durations_rejected(fields: dict) -> None:
    with pytest.raises(ValueError):
        human.TimedTask.model_validate(fields)


def test_failed_timed_tasks_are_not_fast_successes_or_silently_removed() -> None:
    def participant(name: str, a: str, a_time: int, b: str, b_time: int) -> dict:
        return _participant(
            name,
            comparison_order="usual_first",
            roomcraft_time={"outcome": a, "elapsed_s": a_time},
            usual_time={"outcome": b, "elapsed_s": b_time},
        )

    data = _data(
        participant("p1", "buyable_plan", 100, "buyable_plan", 200),
        participant("p2", "stopped", 5, "buyable_plan", 300),
        participant("p3", "buyable_plan", 60, "stopped", 300),
        _participant("p4"),
    )
    result = human.score_observations(data)["time_comparison"]
    assert result["both_reached_buyable_plan"] == result["roomcraft_faster"] == 1
    assert result["incomplete_pairs"] == 3
    assert result["roomcraft_buyable_plan_count"] == result["usual_buyable_plan_count"] == 2
    assert result["mean_roomcraft_minus_usual_seconds_complete_pairs"] == -100
    assert result["usual_first_count"] == 3
    assert result["per_method"]["roomcraft"] == {
        "attempted": 3,
        "stopped": 1,
        "not_run": 0,
        "missing": 1,
    }
    data.participants[-1].comparison_order = "roomcraft_first"
    data.participants[-1].roomcraft_time = human.TimedTask(outcome="not_run")
    result = human.score_observations(data)["time_comparison"]
    assert result["per_method"]["roomcraft"]["not_run"] == 1
    assert result["per_method"]["roomcraft"]["missing"] == 0
    assert result["paired_roomcraft_median_s"] == 100
    assert result["paired_usual_median_s"] == 200
    assert result["paired_differences_s"] == {"p1": -100}


def test_blind_side_decoding_retains_ties_neither_invalid_and_missing_pairs() -> None:
    def blind(name: str, side: str, choice: str, **overrides: object) -> dict:
        return _participant(
            name,
            blind={
                "pair_id": name,
                "evidence_sha256": "sha256:" + "a" * 64,
                "system_on": side,
                "choice": choice,
                "both_layouts_currently_verified": True,
                "same_plan_view": True,
                "identities_hidden": True,
                **overrides,
            },
        )

    data = _data(
        blind("p1", "right", "right"),
        blind("p2", "left", "right"),
        blind("p3", "left", "tie"),
        blind("p4", "right", "neither"),
        blind("p5", "left", "left", both_layouts_currently_verified=False),
        blind("p6", "left", "left", identities_hidden=False),
        blind("p7", "left", "left", same_plan_view=False),
        _participant("p8"),
    )
    assert human.score_observations(data)["blind_preference"] == {
        "review_asserted_valid_pairs": 4,
        "missing_or_invalid_pairs": 4,
        "missing_pairs": 1,
        "invalid_pairs": 3,
        "system": 1,
        "baseline": 1,
        "tie": 1,
        "neither": 1,
        "system_share_including_ties_and_neither": 0.25,
    }


def test_duplicate_participants_and_mutated_models_are_revalidated() -> None:
    with pytest.raises(ValueError):
        _data(_participant("p1"), _participant("p1"))
    data = _data(_participant("p1"))
    data.participants[0].style = 0
    with pytest.raises(ValueError):
        human.score_observations(data)


def test_cli_binds_bytes_and_never_echoes_invalid_private_values(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture
) -> None:
    path = tmp_path / "authored-observations.json"
    path.write_text(_data(_participant("p1", sus=[3] * 10)).model_dump_json())
    monkeypatch.setattr("sys.argv", ["human_scores", "--input", str(path)])
    assert human.main() == 0
    result = json.loads(capsys.readouterr().out)
    assert result["observations_sha256"] == human.sha256(path.read_bytes())
    path.write_text('{"name":"DO_NOT_PRINT_PRIVATE_NAME"}')
    assert human.main() == 1
    captured = capsys.readouterr()
    assert not captured.out and "DO_NOT_PRINT_PRIVATE_NAME" not in captured.err
    path.write_text('{"purpose":"development_pilot","purpose":"final_reporting"}')
    assert human.main() == 1
