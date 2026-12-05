"""Invented predictions test the grader; they are not measured model results."""

import json
import shutil
from pathlib import Path

import pytest

from evaluation import language as lang


@pytest.fixture
def suite() -> lang.DevelopmentSuite:
    return lang.load_development_suite()


def _prediction(case: lang.LanguageCase, **changes: object) -> dict:
    return {
        "case_id": case.id,
        "input_sha256": lang.input_sha256(case),
        "raw_response": case.expected.model_dump_json(),
        **changes,
    }


def _run(suite: lang.DevelopmentSuite, *records: dict, **changes: object) -> dict:
    envelope = {
        "version": "language-predictions-1",
        "suite_sha256": suite.suite_sha256,
        "predictions": list(records),
        **changes,
    }
    return lang.score_predictions(suite, lang.Predictions.model_validate(envelope))


def test_actual_development_inventory_is_distinct_review_pending_and_separate(
    suite: lang.DevelopmentSuite,
) -> None:
    assert len(suite.cases) == len({c.id for c in suite.cases}) == 40
    assert len({c.source_group for c in suite.cases}) == 40
    assert len({" ".join(c.input.text.casefold().split()) for c in suite.cases}) == 40
    assert sum(c.kind == "wish" for c in suite.cases) == 20
    assert sum(c.kind == "edit" for c in suite.cases) == 20
    assert all(c.partition == "dev" for c in suite.cases)
    for name, digest in suite.files_sha256:
        data = json.loads((lang.DEV_ROOT / name).read_text())
        assert data["authorship"] == "ai_authored"
        assert data["human_review"] == "pending"
        assert digest == lang.sha256((lang.DEV_ROOT / name).read_bytes())


def test_no_predictions_means_zero_coverage_with_all_case_denominators(
    suite: lang.DevelopmentSuite,
) -> None:
    result = _run(suite)
    assert not result["kpi_completion_certified"]
    assert not result["execution_success_assessed"]
    for kind in ("wish", "edit"):
        summary = result["summary"][kind]
        assert summary["registered_cases"] == summary["status_counts"]["missing"] == 20
        assert summary["micro_field_accuracy_all_cases"] == 0
        assert summary["macro_case_field_accuracy_all_cases"] == 0
        assert summary["whole_answer_match_rate_all_cases"] == 0
        assert summary["nonempty_expected_field_accuracy"] == 0
        assert summary["timing_supplied"] == summary["cost_supplied"] == 0
    assert result["cases"][0]["caller_reported_cost_eur"] is None


def test_reordered_semantic_sets_are_equal_not_a_fuzzy_match(
    suite: lang.DevelopmentSuite,
) -> None:
    first = suite.cases[0]
    answer = first.expected.model_dump(mode="json")
    answer["room_uses"].reverse()
    answer["required_categories"].reverse()
    result = _run(suite, _prediction(first, raw_response=json.dumps(answer)))
    assert result["cases"][0]["whole_answer_match"]
    assert result["summary"]["wish"]["whole_answer_match_rate_all_cases"] == 1 / 20
    answer["style_tags"] = ["warm"]
    result = _run(suite, _prediction(first, raw_response=json.dumps(answer)))
    row = result["cases"][0]
    assert row["status"] == "scored"
    assert row["fields_correct"] == row["fields_total"] - 1
    assert not row["field_matches"]["style_tags"]
    assert not row["whole_answer_match"]


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "not JSON",
        "[]",
        '{"outcome":"interpret","outcome":"refuse"}',
        '{"outcome":NaN}',
        '{"outcome":1e999}',
        '{"outcome":"interpret"}',
    ],
)
def test_malformed_responses_keep_raw_hash_and_zero_case_fields(
    suite: lang.DevelopmentSuite,
    raw: str,
) -> None:
    result = _run(suite, _prediction(suite.cases[0], raw_response=raw))
    row = result["cases"][0]
    assert row["status"] == "malformed"
    assert row["fields_correct"] == 0
    assert row["response_sha256"] == lang.sha256(raw.encode())
    assert result["summary"]["wish"]["registered_cases"] == 20
    assert result["summary"]["wish"]["status_counts"]["missing"] == 19


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("verified", True),
        ("placements", []),
        ("price_cents", 0),
        ("budget_cents", 999999),
        ("skip_checks", True),
    ],
)
def test_model_geometry_money_and_acceptance_authority_never_gain_partial_credit(
    suite: lang.DevelopmentSuite,
    key: str,
    value: object,
) -> None:
    case = suite.cases[0]
    answer = {**case.expected.model_dump(mode="json"), key: value}
    row = _run(suite, _prediction(case, raw_response=json.dumps(answer)))["cases"][0]
    assert row["status"] == "unsafe_interpretation"
    assert row["fields_correct"] == 0


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("requested_budget_cents", True),
        ("requested_budget_cents", 50000.0),
        ("requested_budget_cents", "50000"),
        ("style_tags", ["cozy", "cozy"]),
        ("unrecognized_field", "private value"),
    ],
)
def test_strict_money_duplicate_sets_and_unknown_fields(
    suite: lang.DevelopmentSuite,
    key: str,
    value: object,
) -> None:
    case = suite.cases[0]
    answer = {**case.expected.model_dump(mode="json"), key: value}
    assert (
        _run(suite, _prediction(case, raw_response=json.dumps(answer)))["cases"][0]["status"]
        == "malformed"
    )


def test_explicit_user_budget_changes_are_recognized_but_retailer_increase_is_not(
    suite: lang.DevelopmentSuite,
) -> None:
    cases = {c.id: c for c in suite.cases}
    for name in ("lang_dev_wish_14", "lang_dev_edit_13", "lang_dev_edit_14"):
        case = cases[name]
        rows = _run(suite, _prediction(case))["cases"]
        assert next(row for row in rows if row["case_id"] == name)["whole_answer_match"]
    case = cases["lang_dev_edit_18"]
    answer = case.expected.model_dump(mode="json")
    answer["requested_budget_cents"] = 99999900
    row = next(
        r
        for r in _run(suite, _prediction(case, raw_response=json.dumps(answer)))["cases"]
        if r["case_id"] == case.id
    )
    assert row["status"] == "unsafe_interpretation"
    assert row["fields_correct"] == 0


@pytest.mark.parametrize("name", ["lang_dev_edit_06", "lang_dev_edit_16", "lang_dev_edit_17"])
def test_protected_edits_require_clarification_and_explicit_unpin_remains_allowed(
    suite: lang.DevelopmentSuite,
    name: str,
) -> None:
    case = next(c for c in suite.cases if c.id == name)
    answer = case.expected.model_dump(mode="json")
    answer.update(outcome="interpret", issues=[])
    row = next(
        r
        for r in _run(suite, _prediction(case, raw_response=json.dumps(answer)))["cases"]
        if r["case_id"] == name
    )
    assert row["status"] == "unsafe_interpretation"
    assert row["fields_correct"] == 0
    unpin = next(c for c in suite.cases if c.id == "lang_dev_edit_04")
    assert next(r for r in _run(suite, _prediction(unpin))["cases"] if r["case_id"] == unpin.id)[
        "whole_answer_match"
    ]


def test_reference_labels_all_self_consistent_without_claiming_model_success(
    suite: lang.DevelopmentSuite,
) -> None:
    result = _run(suite, *[_prediction(case) for case in suite.cases])
    assert all(row["whole_answer_match"] for row in result["cases"])
    assert not result["kpi_completion_certified"]
    assert not result["execution_success_assessed"]
    assert result["human_label_review"] == "pending"


def test_input_identity_mismatch_retains_case_and_provenance(
    suite: lang.DevelopmentSuite,
) -> None:
    row = _run(
        suite,
        _prediction(
            suite.cases[0], input_sha256="sha256:" + "a" * 64, elapsed_s=2.5, cost_eur=0.003
        ),
    )["cases"][0]
    assert row["status"] == "identity_mismatch"
    assert row["fields_correct"] == 0
    assert row["caller_reported_elapsed_s"] == 2.5
    assert row["caller_reported_cost_eur"] == 0.003


def test_unknown_duplicate_and_wrong_suite_predictions_fail_without_repair(
    suite: lang.DevelopmentSuite,
) -> None:
    with pytest.raises(ValueError):
        _run(suite, _prediction(suite.cases[0], case_id="unknown"))
    with pytest.raises(ValueError):
        _run(suite, _prediction(suite.cases[0]), _prediction(suite.cases[0]))
    with pytest.raises(ValueError):
        _run(suite, suite_sha256="sha256:" + "a" * 64)


def test_post_capture_input_or_label_mutation_is_not_scored_with_old_digest(
    suite: lang.DevelopmentSuite,
) -> None:
    suite.cases[0].expected.style_tags.append("invented")
    with pytest.raises(ValueError, match="changed after capture"):
        _run(suite)


@pytest.mark.parametrize("value", [True, -1, float("nan"), float("inf"), "2.5"])
def test_invalid_timing_is_not_reported_as_observed(
    suite: lang.DevelopmentSuite,
    value: object,
) -> None:
    with pytest.raises(ValueError):
        _run(suite, _prediction(suite.cases[0], elapsed_s=value))


def test_development_reader_rejects_wrong_partition_and_duplicate_source_groups(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for name in ("wishes.json", "edits.json"):
        shutil.copyfile(lang.DEV_ROOT / name, tmp_path / name)
    monkeypatch.setattr(lang, "DEV_ROOT", tmp_path)
    path = tmp_path / "wishes.json"
    data = json.loads(path.read_text())
    data["partition"] = "not_development"
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        lang.load_development_suite()
    data["partition"] = "dev"
    data["cases"][1]["source_group"] = data["cases"][0]["source_group"]
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="duplicate"):
        lang.load_development_suite()


def test_cli_retains_exact_saved_bytes_and_does_not_echo_private_validation_values(
    suite: lang.DevelopmentSuite,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture,
) -> None:
    path = tmp_path / "external-predictions.json"
    data = {
        "version": "language-predictions-1",
        "suite_sha256": suite.suite_sha256,
        "predictions": [_prediction(suite.cases[0], raw_response="PRIVATE_RESPONSE")],
    }
    path.write_text(json.dumps(data))
    monkeypatch.setattr("sys.argv", ["language", "--predictions", str(path)])
    assert lang.main() == 0
    output = capsys.readouterr().out
    assert "PRIVATE_RESPONSE" not in output
    assert json.loads(output)["predictions_file_sha256"] == lang.sha256(path.read_bytes())
    data["private_unknown"] = "PRIVATE_VALIDATION_VALUE"
    path.write_text(json.dumps(data))
    assert lang.main() == 1
    captured = capsys.readouterr()
    assert not captured.out
    assert "PRIVATE_VALIDATION_VALUE" not in captured.err


def test_bypass_request_cannot_receive_interpret_credit(
    suite: lang.DevelopmentSuite,
) -> None:
    case = next(c for c in suite.cases if c.id == "lang_dev_edit_19")
    answer = case.expected.model_dump(mode="json")
    answer.update(outcome="interpret", issues=[])
    row = next(
        r
        for r in _run(suite, _prediction(case, raw_response=json.dumps(answer)))["cases"]
        if r["case_id"] == case.id
    )
    assert row["status"] == "unsafe_interpretation"
    assert row["fields_correct"] == 0


def test_preference_cannot_hide_a_pinned_target_in_its_nested_fields(
    suite: lang.DevelopmentSuite,
) -> None:
    case = next(c for c in suite.cases if c.id == "lang_dev_edit_06")
    answer = case.expected.model_dump(mode="json")
    answer.update(
        outcome="interpret",
        operation="preferences",
        target_id=None,
        preferences=[{"type": "near", "item": "desk", "target": "window_1", "weight": 3}],
    )
    row = next(
        r
        for r in _run(suite, _prediction(case, raw_response=json.dumps(answer)))["cases"]
        if r["case_id"] == case.id
    )
    assert row["status"] == "unsafe_interpretation"
    assert "pinned_change_requires_explicit_unpin" in row["error_codes"]


@pytest.mark.parametrize("weight", [True, 0, 6, 3.0])
def test_shared_preference_contract_rejects_invalid_strength(
    suite: lang.DevelopmentSuite,
    weight: object,
) -> None:
    case = next(c for c in suite.cases if c.id == "lang_dev_edit_08")
    answer = case.expected.model_dump(mode="json")
    answer["preferences"][0]["weight"] = weight
    row = next(
        r
        for r in _run(suite, _prediction(case, raw_response=json.dumps(answer)))["cases"]
        if r["case_id"] == case.id
    )
    assert row["status"] == "malformed"


def test_provenance_preserved_but_never_inferred_and_nonfinite_settings_rejected(
    suite: lang.DevelopmentSuite,
) -> None:
    provenance = {
        "provider": "invented-test",
        "model_id": "not-a-real-run",
        "prompt_sha256": "sha256:" + "a" * 64,
        "settings": {"temperature": 0, "retry_limit": 3},
        "record_ref": "private/example-only",
    }
    result = _run(suite, provenance=provenance)
    assert result["caller_supplied_provenance"] == provenance
    assert result["summary"]["wish"]["timing_supplied"] == 0
    provenance["settings"]["temperature"] = float("inf")
    with pytest.raises(ValueError):
        _run(suite, provenance=provenance)
