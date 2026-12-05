"""Authored multi-basket baseline/K4 evidence; no live provider or held-out data."""

import json

import pytest

from api.tests.catalogue_fixtures import NOW, approve_record
from evaluation import baseline
from evaluation import k4_pairing as k4
from evaluation.baseline_contract import BaselineCase, grade_raw, render_prompt, selection_context
from evaluation.baseline_provider import GenerationCall
from evaluation.tests.test_alternatives_evaluation import _multi_quote_catalogue, _target
from evaluation.tests.test_k4_pairing import Study
from evaluation.tests.test_k4_pairing import study as study
from roomcraft_api.catalogue import validate_catalogue
from roomcraft_schema import Plan, SolveResult, VerificationContext
from roomcraft_solver.checker import report_is_current, verify_plan


@pytest.fixture
def quoted_study(study: Study) -> Study:
    cat = _multi_quote_catalogue()
    next(q for q in cat.delivery_rules if q.id == "quote_cheap_1").rule.fee_cents = 700
    for quote in cat.delivery_rules:
        approve_record(quote)
    target, _ = _target(cat)
    target.context.required_item_ids.append("kept")
    study.case = BaselineCase(
        id=study.case.id,
        source_group=study.case.source_group,
        room=target.room,
        initial_selection=target.source.model_copy(
            deep=True, update={"placements": [], "verification": None}
        ),
        context=target.context,
        allowed_products={
            "target": ["test_product", "cheap_0", "cheap_1"],
            "kept": ["test_product"],
        },
        wish_text=study.case.wish_text,
        catalogue_text={p.id: p.title for p in cat.products},
        catalogue_validation=validate_catalogue(cat, postal_code="80331", as_of=NOW),
    )
    (study.directory / "catalogue.json").write_text(cat.model_dump_json())
    for product in cat.products:
        (study.directory / f"{product.id}.image").write_bytes(product.id.encode())
    study.save()
    return study


@pytest.mark.parametrize("product,fee,total", [("cheap_0", 1200, 10198), ("cheap_1", 700, 9198)])
@pytest.mark.parametrize("valid_geometry", [False, True])
def test_raw_selection_gets_own_quote_without_geometry_repair(
    quoted_study: Study, product: str, fee: int, total: int, valid_geometry: bool
) -> None:
    case = quoted_study.case
    before = case.model_dump_json()
    quoted_study.response["items"][0]["product_id"] = product
    if valid_geometry:
        quoted_study.response["placements"][0]["x_cm"] = 100
    raw = json.dumps(quoted_study.response)
    grade = grade_raw(case, raw)
    assert grade.outcome == ("valid" if valid_geometry else "invalid")
    assert grade.error_code is None
    assert grade.report.total_cents == total
    assert grade.candidate.delivery.orders[0].fee_cents == fee
    assert grade.candidate.placements[0].x_cm == (100 if valid_geometry else 400)
    assert grade.raw_sha256 == k4.sha256(raw.encode())
    trusted = selection_context(case, grade.candidate)
    assert set(trusted.delivery.product_rule_ids.values()) == {f"quote_{product}"}
    assert report_is_current(grade.report, case.room, grade.candidate, trusted)
    assert not report_is_current(grade.report, case.room, grade.candidate, case.context)
    assert case.model_dump_json() == before


def test_dynamic_failure_replays_without_provider_or_source_changes(quoted_study: Study) -> None:
    case = quoted_study.case
    raw = json.dumps(quoted_study.response)
    record = baseline.BaselineResult(
        case=case,
        trial=1,
        call=GenerationCall(
            outcome="ok",
            prompt_sha256=k4.sha256(render_prompt(case).encode()),
            elapsed_s=0,
            raw_text=raw,
        ),
    )
    source = quoted_study.directory / "replay-source.jsonl"
    source.write_text(record.model_dump_json() + "\n")
    original = source.read_bytes()
    output = baseline.replay(source, quoted_study.directory / "replay")
    replayed = json.loads((output / "results.jsonl").read_text())
    assert replayed["grade"]["outcome"] == "invalid"
    assert replayed["grade"]["report"]["total_cents"] == 10198
    assert replayed["call"] == record.call.model_dump(mode="json")
    assert source.read_bytes() == original and not quoted_study.calls


@pytest.mark.parametrize("product,total", [("cheap_0", 10198), ("cheap_1", 9198)])
def test_captured_pairing_exports_each_arms_context_and_preserves_raw_failure(
    quoted_study: Study, product: str, total: int
) -> None:
    study = quoted_study
    study.response["items"][0]["product_id"] = product
    run, generated = study.generate()
    before = {str(p): p.read_bytes() for p in run.rglob("*") if p.is_file()}
    join = study.join(run, generated["run_sha256"])
    output, result, row = study.pair(join)
    assert result["summary"]["registered_trials"] == 1
    assert result["summary"]["baseline_raw_valid"] == 0
    assert result["summary"]["presentation_ready_pairs"] == 1
    assert result["summary"]["style"]["scored_pairs"] == 1
    assert row["arms"]["llm_only"]["raw_regrade"]["outcome"] == "invalid"
    assert row["arms"]["llm_only"]["raw_regrade"]["candidate"]["placements"][0]["x_cm"] == 400
    export = json.loads((output / "presentations/first.json").read_text())
    assert "context" not in export and set(export["contexts"]) == {"A", "B"}
    assert export["reports"]["A"]["total_cents"] == 10998
    assert export["reports"]["B"]["total_cents"] == total
    for label in ("A", "B"):
        plan = Plan.model_validate(export["layouts"][label])
        context = VerificationContext.model_validate(export["contexts"][label])
        assert verify_plan(study.case.room, plan, context).passed
    assert before == {str(p): p.read_bytes() for p in run.rglob("*") if p.is_file()}
    assert len(study.calls) == 1


def test_unquoted_combination_retains_raw_geometry_failure_and_denominator(
    quoted_study: Study,
) -> None:
    study = quoted_study
    study.case.context.pinned_placements = []
    study.case.context.pinned_product_ids = {}
    study.case.initial_selection.items[1].pinned = False
    study.case.allowed_products["kept"].append("cheap_0")
    study.response["items"][0]["product_id"] = "cheap_1"
    study.response["items"][1]["product_id"] = "cheap_0"
    run, generated = study.generate()
    record = json.loads((run / "results/first.json").read_text())
    assert record["grade"]["error_code"] == "DELIVERY_QUOTE_UNAVAILABLE"
    assert record["grade"]["candidate"]["delivery"] is None
    assert record["grade"]["report"]["total_cents"] is None
    assert "OUT_OF_ROOM" in {v["code"] for v in record["grade"]["report"]["violations"]}
    join = study.join(run, generated["run_sha256"])
    output, result, row = study.pair(join)
    assert row["arms"]["llm_only"]["state"] == "binding_failed"
    assert result["summary"]["registered_trials"] == 1
    assert result["summary"]["style"]["scored_pairs"] == 0
    assert result["summary"]["style"]["failed_pairs"] == 1
    assert not row["presentation_ready"] and not (output / "presentations/first.json").exists()


@pytest.mark.parametrize("mutation", ["fee", "membership", "as_of", "missing"])
def test_compiled_quote_authority_must_match_captured_catalogue(
    quoted_study: Study, mutation: str
) -> None:
    study = quoted_study
    checked = study.case.catalogue_validation
    if mutation == "fee":
        checked.quote_options.rules["quote_cheap_0"].fee_cents = 0
    elif mutation == "membership":
        checked.quote_options.product_rule_ids["test_product"].remove("quote_cheap_0")
    elif mutation == "as_of":
        checked.validated_at = checked.validated_at.replace(year=2025)
    else:
        study.case.catalogue_validation = None
    run, result = study.generate()
    assert not study.calls
    assert result["summary"]["registered_trials"] == 1
    assert result["summary"]["invalid_registered_inputs"] == 1
    assert not (run / "raw/first.json").exists()


def test_old_static_case_and_prompt_do_not_gain_fields(study: Study) -> None:
    original = json.loads((study.directory / "case.json").read_text())
    assert "catalogue_validation" not in original
    restored = BaselineCase.model_validate(original)
    assert restored.model_dump(mode="json") == original
    assert render_prompt(restored) == render_prompt(study.case)
    assert selection_context(restored, restored.initial_selection) == restored.context


@pytest.mark.parametrize("tamper", [None, "fee", "source_context", "source_report"])
def test_roomcraft_changed_selection_binds_its_exact_context(
    quoted_study: Study, tamper: str | None
) -> None:
    study = quoted_study
    run, generated = study.generate()
    join = study.join(run, generated["run_sha256"])
    response = json.loads(json.dumps(study.response))
    response["items"][0]["product_id"] = "cheap_1"
    response["placements"][0]["x_cm"] = 100
    grade = grade_raw(study.case, json.dumps(response))
    assert grade.outcome == "valid"
    evidence_path = study.directory / "roomcraft-first.json"
    evidence = k4.RoomcraftEvidence.model_validate_json(evidence_path.read_bytes())
    evidence.plan = grade.candidate
    evidence.context = selection_context(study.case, evidence.plan)
    evidence.report = grade.report
    if tamper == "fee":
        next(iter(evidence.context.delivery.rules.values())).fee_cents = 0
        from roomcraft_solver.costing import quote_delivery

        evidence.plan.delivery = quote_delivery(evidence.plan, evidence.context)
        evidence.report = verify_plan(study.case.room, evidence.plan, evidence.context)
        assert evidence.report.passed  # Self-consistent invented cheaper fee is still rejected.
    elif tamper == "source_context":
        evidence.context = study.case.context
        evidence.report = None
    elif tamper == "source_report":
        evidence.report = verify_plan(
            study.case.room, study.case.initial_selection, study.case.context
        )
    evidence_path.write_text(evidence.model_dump_json())
    join_data = json.loads(join.read_text())
    join_data["entries"][0]["roomcraft"]["sha256"] = k4.sha256(evidence_path.read_bytes())
    join.write_text(json.dumps(join_data))
    _, result, row = study.pair(join)
    if tamper is None:
        assert row["presentation_ready"]
        assert row["arms"]["roomcraft"]["original_recheck"]["total_cents"] == 9198
        assert row["arms"]["llm_only"]["raw_regrade"]["report"]["total_cents"] == 10198
    else:
        assert row["arms"]["roomcraft"]["state"] == "binding_failed"
        assert not row["presentation_ready"]
        assert result["summary"]["style"]["scored_pairs"] == 0


@pytest.mark.parametrize("change", ["fee", "membership", "context_hash"])
def test_dynamic_presentation_mutation_cannot_export(
    quoted_study: Study, monkeypatch: pytest.MonkeyPatch, change: str
) -> None:
    study = quoted_study
    run, generated = study.generate()
    join = study.join(run, generated["run_sha256"])
    solve = k4.solve_layout

    def altered(*args: object) -> SolveResult:
        result = solve(*args)
        assert result.status == "verified"
        if change == "context_hash":
            result.report.context_hash = k4.sha256(b"not this basket")
        elif change == "membership":
            args[2].delivery.product_rule_ids.clear()
        else:
            next(iter(args[2].delivery.rules.values())).fee_cents = 0
        return result

    monkeypatch.setattr(k4, "solve_layout", altered)
    output, _, row = study.pair(join)
    assert all(a["presentation"]["state"] == "audit_failed" for a in row["arms"].values())
    assert not row["presentation_ready"] and not (output / "presentations/first.json").exists()
