"""Authored synthetic products, approvals, vectors and ratings; actual service/engine calls."""

from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path

import pytest

from api.tests.catalogue_fixtures import NOW, approve_record, make_catalogue, source_length
from evaluation import alternatives as ev
from roomcraft_api.catalogue import validate_catalogue
from roomcraft_api.catalogue_quotes import resolve_delivery
from roomcraft_schema import (
    CatalogueItem,
    CheckPolicy,
    ItemPlacement,
    Plan,
    Point,
    Room,
    SolveLimits,
    VerificationContext,
)
from roomcraft_schema.alternatives import AlternativeSearchLimits
from roomcraft_schema.catalogue import CatalogueFile
from roomcraft_schema.commerce import DeliveryBasketLine
from roomcraft_schema.embeddings import EmbeddingSpace, EmbeddingVector
from roomcraft_solver.checker import verify_plan
from roomcraft_solver.placement import solve_layout


def _catalogue(offers: int = 3) -> CatalogueFile:
    cat = make_catalogue()
    base = cat.products[0]
    base.image_sha256 = ev.sha256(base.id.encode())
    for index in range(offers):
        product = base.model_copy(
            deep=True, update={"id": f"cheap_{index}", "variant_id": f"cheap_{index}"}
        )
        product.price.amount = f"{39 - 5 * index}.99"
        product.image_sha256 = ev.sha256(product.id.encode())
        product.dimensions.width = source_length("40")
        cat.products.append(product)
    huge = base.model_copy(deep=True, update={"id": "huge", "variant_id": "huge"})
    huge.price.amount = "19.99"
    huge.image_sha256 = ev.sha256(b"huge")
    huge.dimensions.width = source_length("400")
    huge.dimensions.depth = source_length("400")
    cat.products.append(huge)
    for product in cat.products:
        approve_record(product)
    return cat


def _target(cat: CatalogueFile) -> tuple[ev.TargetInput, ev.VectorBundle]:
    checked = validate_catalogue(cat, postal_code="80331", as_of=NOW)
    room = Room(
        schema_version="1.0",
        id="synthetic_room",
        revision=1,
        ceiling_height_cm=250,
        outline=[Point(x_cm=x, y_cm=y) for x, y in [(0, 0), (300, 0), (300, 300), (0, 300)]],
        openings=[
            {
                "id": "entry",
                "kind": "door",
                "wall": 3,
                "offset_cm": 20,
                "width_cm": 80,
                "hinge": "start",
                "swing": "inward",
            }
        ],
    )
    products = {a.product_id: a.snapshot for a in checked.assessments if a.eligible}
    pin = ItemPlacement(item="kept", x_cm=200, y_cm=100, rotation=0)
    context = VerificationContext(
        policy=CheckPolicy(
            id="synthetic",
            walkway_width_cm=60,
            window_clearance_cm=60,
            radiator_clearance_cm=10,
            allowed_rotations=[0, 90, 180, 270],
        ),
        budget_cents=20000,
        catalogue_snapshot=checked.snapshot_id,
        products=products,
        delivery=checked.delivery,
        required_item_ids=["target"],
        entrance_id="entry",
        pinned_placements=[pin],
        pinned_product_ids={"kept": "test_product"},
        access_sides={"target": ["front"], "kept": ["front"]},
    )
    source = Plan(
        schema_version="1.0",
        id="source",
        room_id=room.id,
        room_revision=1,
        budget_cents=context.budget_cents,
        catalogue_snapshot=checked.snapshot_id,
        items=[
            CatalogueItem(
                id=key,
                source="catalogue",
                product_id="test_product",
                snapshot=products["test_product"],
                role="must_have" if key == "target" else "optional",
                priority=1 if key == "target" else 2,
                pinned=key == "kept",
            )
            for key in ("target", "kept")
        ],
    )
    limits = AlternativeSearchLimits(
        max_results=3, max_products=10, solve=SolveLimits(time_limit_s=5, max_candidates=40)
    )
    context.delivery = resolve_delivery(source, checked)
    solved = solve_layout(room, source, context, limits.solve)
    assert solved.status == "verified", solved
    space = EmbeddingSpace(
        provider="google",
        model="synthetic-test",
        model_revision="test",
        recipe_id="synthetic",
        dimensions=2,
    )
    vectors = {
        p.id: EmbeddingVector(
            space=space,
            input_kind="image",
            source_hash=p.image_sha256,
            created_at=NOW,
            values=[
                1.0,
                0.0 if p.id == "test_product" else 0.01 if p.id == "huge" else 0.2 + 0.1 * i,
            ],
        )
        for i, p in enumerate(cat.products)
    }
    return ev.TargetInput(
        room=room, source=solved.plan, context=context, target_item_id="target", limits=limits
    ), ev.VectorBundle(space=space, vectors=vectors)


@pytest.fixture
def prepared(tmp_path: Path) -> tuple[Path, CatalogueFile, ev.TargetInput, ev.VectorBundle]:
    cat = _catalogue()
    target, vectors = _target(cat)
    (tmp_path / "catalogue.json").write_text(cat.model_dump_json(indent=2))
    (tmp_path / "vectors.json").write_text(vectors.model_dump_json(indent=2))
    (tmp_path / "target.json").write_text(target.model_dump_json(indent=2))
    registry = ev.DevelopmentRegistry(
        partition="dev",
        purpose="authored_smoke",
        provenance="Invented test data; no source approvals or human scores.",
        catalogue_path="catalogue.json",
        vectors_path="vectors.json",
        as_of=NOW,
        targets=[ev.RegisteredTarget(id="first", input_path="target.json")],
    )
    path = tmp_path / "registry.json"
    path.write_text(registry.model_dump_json(indent=2))
    return path, cat, target, vectors


def _search(cat: CatalogueFile, target: ev.TargetInput, vectors: ev.VectorBundle) -> dict:
    result = ev.find_similar_for_less(
        target.room,
        target.source,
        target.context,
        cat,
        vectors.vectors,
        vectors.space,
        target.limits,
        target_item_id=target.target_item_id,
        as_of=NOW,
    )
    return result.model_dump(mode="json")


def _audit(cat: CatalogueFile, target: ev.TargetInput, vectors: ev.VectorBundle, raw: dict) -> dict:
    return ev.audit_result(
        target, cat, vectors, NOW, raw, target_id="first", input_sha256=ev.sha256(b"fixture")
    )


def _run(prepared: tuple, suffix: str = "output") -> tuple[Path, dict, dict]:
    path, *_ = prepared
    output = path.parent / suffix
    result = ev.run_development(path, output)
    row = json.loads((output / "grades/first.json").read_text())
    return output, result, row


def _ratings(output: Path, digest: str, row: dict, *, all_offers: bool = True) -> Path:
    ratings = [
        {
            "target_id": "first",
            "rank": offer["rank"],
            "offer_sha256": offer["offer_sha256"],
            "rater_id": rater,
            "score": score,
        }
        for offer in row["offers"][: 3 if all_offers else 1]
        for rater, score in [("rater_a", 5), ("rater_b", 3)]
    ]
    path = output.parent / "ratings.json"
    path.write_text(
        json.dumps(
            {
                "version": "alternative-style-ratings-1",
                "run_sha256": digest,
                "purpose": "authored_smoke",
                "rater_ids": ["rater_a", "rater_b"],
                "ratings": ratings,
            }
        )
    )
    return path


def test_audit_does_not_count_quote_only_skips_against_the_placement_limit() -> None:
    catalogue = _catalogue(1)
    expensive = next(product for product in catalogue.products if product.id == "huge")
    expensive.price.amount = "100.00"
    approve_record(expensive)
    target, vectors = _target(catalogue)
    target.limits.max_products = 1
    raw = _search(catalogue, target, vectors)
    assert [attempt["outcome"] for attempt in raw["attempts"]] == ["not_cheaper", "verified"]
    assert len(raw["alternatives"]) == 1
    audited = _audit(catalogue, target, vectors, raw)
    assert audited["audit_passed"]
    assert audited["offers"][0]["valid_cheaper_offer"]


def test_audit_rejects_actual_placement_work_over_the_registered_limit() -> None:
    catalogue = _catalogue(3)
    target, vectors = _target(catalogue)
    raw = _search(catalogue, target, vectors)
    assert len(raw["attempts"]) == 4
    assert raw["attempts"][0]["outcome"] == "infeasible"
    assert raw["attempts"][0]["solver_candidates"] == 0
    target.limits.max_products = 3
    audited = _audit(catalogue, target, vectors, raw)
    assert not audited["audit_passed"]
    assert "placement_product_limit_exceeded" in audited["audit_issues"]


def test_actual_service_top_three_preserves_inputs_pins_and_independent_reports(
    prepared: tuple,
) -> None:
    path, cat, target, vectors = prepared
    original = (path.parent / "target.json").read_bytes()
    output, result, row = _run(prepared)
    assert (output / "inputs/targets/first.json").read_bytes() == original
    assert (path.parent / "target.json").read_bytes() == original
    assert row["state"] == "evaluated" and row["audit_passed"]
    assert row["pool_exhausted_with_known_outcomes"]
    assert len(row["offers"]) == 3 and all(o["valid_cheaper_offer"] for o in row["offers"])
    assert row["attempted_products"] == 4
    raw = json.loads((output / "raw/first.json").read_text())
    assert raw["attempts"][0]["outcome"] == "infeasible"
    for offer in raw["alternatives"]:
        assert offer["result"]["plan"]["items"][1] == target.source.items[1].model_dump(mode="json")
        assert (
            offer["context"]["pinned_placements"]
            == target.context.model_dump(mode="json")["pinned_placements"]
        )
    summary = result["summary"]
    assert summary["registered_targets"] == summary["targets_with_verified_top_three"] == 1
    assert summary["independently_valid_cheaper_offers"] == 3
    assert summary["style_missing_offer_ratings"] == 3 and summary["mean_style_rating"] is None
    assert not summary["twenty_product_study_completed"] and not summary["kpi_completion_certified"]
    assert ev.sha256((output / "manifest.json").read_bytes()) == result["run_sha256"]


@pytest.mark.parametrize("kind", ["quote", "shipping", "partial", "limited", "extra_pool"])
def test_partial_unknown_and_truncated_search_denominators(kind: str) -> None:
    cat = _catalogue(2 if kind in {"quote", "shipping", "partial"} else 4)
    if kind in {"quote", "shipping"}:
        tariff = cat.delivery_rules[0]
        if kind == "quote":
            from roomcraft_schema.commerce import DeliveryBand

            tariff.rule.fee_cents = None
            tariff.rule.subtotal_bands = [DeliveryBand(min_subtotal_cents=9500, fee_cents=1000)]
        else:
            tariff.rule.fee_cents = 3000
            tariff.rule.free_at_subtotal_cents = 9000
        approve_record(tariff)
    target, vectors = _target(cat)
    if kind == "limited":
        target.limits.max_products = 1
    raw = _search(cat, target, vectors)
    row = {
        "state": "evaluated",
        "reported_offers": len(raw["alternatives"]),
        **_audit(cat, target, vectors, raw),
    }
    summary = ev.summarize([row])
    assert row["audit_passed"]
    if kind in {"quote", "shipping", "limited"}:
        assert not row["offers"] and summary["targets_with_verified_top_three"] == 0
        assert summary["targets_with_at_least_one_verified_offer"] == 0
    if kind == "quote":
        assert (
            row["unknown_attempt_outcomes"] == 3 and not row["pool_exhausted_with_known_outcomes"]
        )
    if kind == "shipping":
        assert row["pool_exhausted_with_known_outcomes"]
    if kind == "partial":
        assert len(row["offers"]) == 2 and summary["targets_with_verified_top_three"] == 0
        assert row["pool_exhausted_with_known_outcomes"]
    if kind == "limited":
        assert row["service_status"] == "limited" and not row["pool_exhausted_with_known_outcomes"]
    if kind == "extra_pool":
        assert row["service_status"] == "complete" and len(row["offers"]) == 3
        assert row["unattempted_products"] == 1 and not row["pool_exhausted_with_known_outcomes"]


@pytest.mark.parametrize(
    "mutation", ["source_stale", "context", "amount", "rank", "other_item", "geometry", "duplicate"]
)
def test_tampered_result_cannot_score(prepared: tuple, mutation: str) -> None:
    _, cat, target, vectors = prepared
    raw = _search(cat, target, vectors)
    option = raw["alternatives"][0]
    if mutation == "source_stale":
        raw["source_report"]["context_hash"] = ev.sha256(b"wrong")
    elif mutation == "context":
        option["context"]["budget_cents"] += 1000
        # A self-consistent checker report under the attacker's context must still fail.
        from roomcraft_schema import Plan, VerificationContext

        changed = Plan.model_validate(option["result"]["plan"])
        changed.budget_cents += 1000
        context = VerificationContext.model_validate(option["context"])
        report = verify_plan(target.room, changed, context)
        assert report.passed
        option["result"]["plan"] = changed.model_dump(mode="json")
        option["result"]["report"] = report.model_dump(mode="json")
    elif mutation == "amount":
        option["unit_price_difference_cents"] += 1
    elif mutation == "rank":
        option["cosine_similarity"] = 0.0
    elif mutation == "other_item":
        option["result"]["plan"]["items"][1]["priority"] = 5
    elif mutation == "geometry":
        option["result"]["plan"]["placements"][0]["x_cm"] = 999
    else:
        raw["alternatives"][1] = raw["alternatives"][0]
    row = _audit(cat, target, vectors, raw)
    assert not row["audit_passed"]
    if mutation in {"source_stale", "duplicate"}:
        assert not any(o["valid_cheaper_offer"] for o in row["offers"])
    else:
        assert not row["offers"][0]["valid_cheaper_offer"]


def test_missing_and_malformed_registered_targets_remain_and_original_bytes_survive(
    prepared: tuple,
) -> None:
    path, *_ = prepared
    data = json.loads(path.read_text())
    data["targets"] += [
        {"id": "missing", "input_path": "missing.json"},
        {"id": "malformed", "input_path": "malformed.json"},
    ]
    path.write_text(json.dumps(data))
    (path.parent / "malformed.json").write_bytes(b'{"room":1,"room":2}')
    output, result, _ = _run(prepared)
    assert result["summary"]["registered_targets"] == 3
    assert result["summary"]["target_states"] == {"evaluated": 1, "invalid_input": 2}
    assert (output / "inputs/targets/malformed.json").read_bytes() == b'{"room":1,"room":2}'
    assert len((output / "targets.jsonl").read_text().splitlines()) == 3


@pytest.mark.parametrize("failure", ["stale_catalogue", "protected", "wrong_room", "wrong_vector"])
def test_actual_service_rejections_not_counted_as_success(prepared: tuple, failure: str) -> None:
    path, cat, target, vectors = prepared
    if failure == "stale_catalogue":
        data = json.loads(path.read_text())
        data["as_of"] = (NOW + timedelta(days=1)).isoformat()
        path.write_text(json.dumps(data))
    elif failure == "protected":
        target.target_item_id = "kept"
    elif failure == "wrong_room":
        target.room.revision += 1
    else:
        vectors.vectors["test_product"].source_hash = ev.sha256(b"changed")
    (path.parent / "target.json").write_text(target.model_dump_json())
    (path.parent / "vectors.json").write_text(vectors.model_dump_json())
    _, result, row = _run(prepared)
    assert row["service_status"] == "invalid_input"
    assert result["summary"]["targets_with_at_least_one_verified_offer"] == 0


def test_capture_before_calls_and_service_input_mutation_is_detected(
    prepared: tuple, monkeypatch: pytest.MonkeyPatch
) -> None:
    path, *_ = prepared
    original = (path.parent / "target.json").read_bytes()
    service = ev.find_similar_for_less

    def mutate(*args: object, **kwargs: object):
        (path.parent / "target.json").write_text("changed externally after capture")
        result = service(*args, **kwargs)
        args[0].revision += 1
        return result

    monkeypatch.setattr(ev, "find_similar_for_less", mutate)
    output, result, row = _run(prepared)
    assert (output / "inputs/targets/first.json").read_bytes() == original
    assert row["state"] == "audit_failed" and "service_mutated_input" in row["audit_issues"]
    assert result["summary"]["independently_valid_cheaper_offers"] == 0
    assert (output / "raw/first.json").exists()


def test_runtime_change_invalidates_run_and_cannot_be_scored(
    prepared: tuple, monkeypatch: pytest.MonkeyPatch
) -> None:
    original = ev._identity()
    identities = iter([original, {**original, "checker_version": "changed"}])
    monkeypatch.setattr(ev, "_identity", lambda: next(identities))
    output, result, row = _run(prepared)
    assert not result["summary"]["evidence_valid"]
    assert result["summary"]["independently_valid_cheaper_offers"] is None
    ratings = _ratings(output, result["run_sha256"], row)
    with pytest.raises(ValueError, match="invalidated"):
        ev.score_ratings(output, result["run_sha256"], ratings)


def test_ratings_partial_missing_and_complete_denominators(prepared: tuple) -> None:
    output, result, row = _run(prepared)
    digest = result["run_sha256"]
    ratings = _ratings(output, digest, row, all_offers=False)
    scored = ev.score_ratings(output, digest, ratings)
    assert scored["verified_offers"] == 3 and scored["rating_slots"] == 6
    assert scored["fully_rated_offers"] == 1 and scored["missing_rating_slots"] == 4
    assert scored["mean_style_fully_rated_offers"] == 4
    assert scored["fully_rated_top_three_targets"] == 0
    assert scored["mean_style_fully_rated_top_three_targets"] is None
    payload = json.loads(ratings.read_text())
    payload["ratings"] = payload["ratings"][:1]
    ratings.write_text(json.dumps(payload))
    scored = ev.score_ratings(output, digest, ratings)
    assert scored["partly_rated_offers"] == 1
    assert scored["fully_rated_offers"] == 0
    assert scored["mean_style_fully_rated_offers"] is None
    payload["ratings"] = []
    ratings.write_text(json.dumps(payload))
    scored = ev.score_ratings(output, digest, ratings)
    assert scored["mean_style_fully_rated_offers"] is None and scored["missing_rating_slots"] == 6
    ratings = _ratings(output, digest, row)
    scored = ev.score_ratings(output, digest, ratings)
    assert (
        scored["fully_rated_top_three_targets"]
        == scored["distinct_products_fully_rated_top_three"]
        == 1
    )
    assert scored["mean_style_fully_rated_top_three_targets"] == 4
    assert scored["fully_rated_top_three_targets_at_least_four"] == 1
    assert scored["rating_disagreement_offers"] == 3 and not scored["kpi_completion_certified"]


@pytest.mark.parametrize(
    "mutation",
    [
        "duplicate",
        "score_bool",
        "score_range",
        "rank_bool",
        "unknown",
        "offer_hash",
        "run_hash",
        "unregistered_rater",
        "human_claim",
    ],
)
def test_bad_ratings_are_rejected(prepared: tuple, mutation: str) -> None:
    output, result, row = _run(prepared)
    ratings = _ratings(output, result["run_sha256"], row)
    data = json.loads(ratings.read_text())
    entry = data["ratings"][0]
    if mutation == "duplicate":
        data["ratings"].append(entry)
    elif mutation == "score_bool":
        entry["score"] = True
    elif mutation == "score_range":
        entry["score"] = 6
    elif mutation == "rank_bool":
        entry["rank"] = True
    elif mutation == "unknown":
        entry["target_id"] = "missing"
    elif mutation == "offer_hash":
        entry["offer_sha256"] = ev.sha256(b"wrong")
    elif mutation == "run_hash":
        data["run_sha256"] = ev.sha256(b"wrong")
    elif mutation == "unregistered_rater":
        entry["rater_id"] = "another"
    else:
        data["purpose"] = "provided_ratings"
    ratings.write_text(json.dumps(data))
    with pytest.raises(ValueError):
        ev.score_ratings(output, result["run_sha256"], ratings)


@pytest.mark.parametrize(
    "changed",
    [
        "manifest.json",
        "inputs/targets/first.json",
        "grades/first.json",
        "raw/first.json",
        "targets.jsonl",
    ],
)
def test_changed_run_evidence_is_rejected_before_ratings(prepared: tuple, changed: str) -> None:
    output, result, row = _run(prepared)
    ratings = _ratings(output, result["run_sha256"], row)
    file = output / changed
    file.write_bytes(file.read_bytes() + b" ")
    with pytest.raises(ValueError):
        ev.score_ratings(output, result["run_sha256"], ratings)


def test_exclusive_output_and_strict_registry_paths(prepared: tuple) -> None:
    path, *_ = prepared
    output, _, _ = _run(prepared)
    with pytest.raises(ValueError):
        ev.run_development(path, output)
    data = json.loads(path.read_text())
    data["targets"].append(data["targets"][0])
    with pytest.raises(ValueError):
        ev.DevelopmentRegistry.model_validate(data)
    data["targets"].pop()
    data["targets"][0]["input_path"] = "../secret.json"
    with pytest.raises(ValueError):
        ev.DevelopmentRegistry.model_validate(data)
    data["targets"][0]["input_path"] = "target.json"
    data["partition"] = "held_out"
    with pytest.raises(ValueError):
        ev.DevelopmentRegistry.model_validate(data)


def test_cli_errors_do_not_echo_raw_values(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "registry.json"
    path.write_text('{"private_value":"do-not-echo"}')
    monkeypatch.setattr(
        ev.sys,
        "argv",
        ["alternatives", "run-dev", "--registry", str(path), "--output", str(tmp_path / "out")],
    )
    assert ev.main() == 1
    text = capsys.readouterr()
    assert "do-not-echo" not in text.err + text.out


@pytest.mark.parametrize("failure", ["exception", "malformed_result"])
def test_service_failure_is_retained_without_dropping_target(
    prepared: tuple, monkeypatch: pytest.MonkeyPatch, failure: str
) -> None:
    service = ev.find_similar_for_less

    def broken(*args: object, **kwargs: object):
        if failure == "exception":
            raise RuntimeError("private debug detail")
        result = service(*args, **kwargs)
        result.alternatives[0].delivered_savings_cents += 1
        return result

    monkeypatch.setattr(ev, "find_similar_for_less", broken)
    output, result, row = _run(prepared)
    assert result["summary"]["registered_targets"] == 1
    assert result["summary"]["independently_valid_cheaper_offers"] == 0
    assert result["summary"]["distinct_source_products"] == 1
    assert result["summary"]["unidentified_source_product_targets"] == 0
    assert result["summary"]["unassessed_source_eligibility_targets"] == 1
    assert result["summary"]["unassessed_source_currentness_targets"] == 1
    assert row["source_product_id"] == "test_product"
    assert row["state"] == ("evaluation_error" if failure == "exception" else "audit_failed")
    assert "private debug detail" not in (output / "grades/first.json").read_text()
    if failure == "malformed_result":
        assert row["reported_offers"] == 3
        assert (output / "raw/first.json").exists()


def test_distinct_products_include_a_failed_product_alongside_a_success(
    prepared: tuple, monkeypatch: pytest.MonkeyPatch
) -> None:
    path, _, target, _ = prepared
    second = target.model_copy(deep=True)
    selected = next(item for item in second.source.items if item.id == second.target_item_id)
    selected.product_id = "cheap_0"
    selected.snapshot = second.context.products["cheap_0"].model_copy(deep=True)
    second.source.id = "second_source"
    second.source.verification = None
    second = ev.TargetInput.model_validate(second.model_dump())
    (path.parent / "second.json").write_text(second.model_dump_json(indent=2))
    registry = json.loads(path.read_text())
    registry["targets"].append({"id": "second", "input_path": "second.json"})
    path.write_text(json.dumps(registry))
    service = ev.find_similar_for_less

    def fail_second(room: Room, source: Plan, *args: object, **kwargs: object):
        if source.id == "second_source":
            raise RuntimeError("synthetic service failure")
        return service(room, source, *args, **kwargs)

    monkeypatch.setattr(ev, "find_similar_for_less", fail_second)
    output, result, first_row = _run(prepared)
    assert first_row["state"] == "evaluated"
    summary = result["summary"]
    assert summary["registered_targets"] == 2
    assert summary["distinct_source_products"] == 2
    assert summary["distinct_products_with_verified_top_three"] == 1
    assert summary["unassessed_source_eligibility_targets"] == 1
    assert summary["unassessed_source_currentness_targets"] == 1
    assert summary["unidentified_source_product_targets"] == 0
    assert json.loads((output / "grades/second.json").read_text())["source_product_id"] == "cheap_0"


def test_symlink_target_is_error_and_symlink_shared_input_is_setup_failure(
    prepared: tuple,
) -> None:
    path, _, target, _ = prepared
    target_path = path.parent / "target.json"
    target_path.unlink()
    other = path.parent / "other.json"
    other.write_text(target.model_dump_json())
    try:
        target_path.symlink_to(other)
    except (OSError, NotImplementedError) as exc:
        pytest.skip(f"Symlink creation is unavailable: {exc}")
    _, result, row = _run(prepared)
    assert row["state"] == "invalid_input"
    assert result["summary"]["registered_targets"] == 1
    catalogue = path.parent / "catalogue.json"
    catalogue.unlink()
    catalogue.symlink_to(other)
    with pytest.raises(ValueError, match="symlink"):
        ev.run_development(path, path.parent / "not_created")
    assert not (path.parent / "not_created").exists()


def _multi_quote_catalogue() -> CatalogueFile:
    """Authored complete baskets; every replacement needs another approved quote."""
    cat = _catalogue()
    checked = validate_catalogue(cat, postal_code="80331", as_of=NOW)
    prices = {
        assessment.product_id: assessment.snapshot.price_cents for assessment in checked.assessments
    }
    base = cat.products[0]
    template = cat.delivery_rules[0]
    quotes = []
    base.delivery_rule_id = None
    base.delivery_rule_ids = []
    for product in cat.products:
        name = f"quote_{product.id}"
        quote = template.model_copy(deep=True)
        quote.id = quote.rule.id = name
        quote.rule.fee_cents = 1000 if product == base else 1200
        quote.rule.exact_basket = [
            DeliveryBasketLine(
                product_id=base.id,
                quantity=2 if product == base else 1,
                unit_price_cents=prices[base.id],
            )
        ]
        if product != base:
            quote.rule.exact_basket.append(
                DeliveryBasketLine(
                    product_id=product.id, quantity=1, unit_price_cents=prices[product.id]
                )
            )
            product.delivery_rule_id = None
            product.delivery_rule_ids = [name]
        base.delivery_rule_ids.append(name)
        approve_record(quote)
        quotes.append(quote)
    cat.delivery_rules = quotes
    for product in cat.products:
        approve_record(product)
    return cat


def test_quoted_baskets_run_and_score_through_captured_development_audit(prepared: tuple) -> None:
    path, *_ = prepared
    cat = _multi_quote_catalogue()
    target, vectors = _target(cat)
    (path.parent / "catalogue.json").write_text(cat.model_dump_json())
    (path.parent / "target.json").write_text(target.model_dump_json())
    (path.parent / "vectors.json").write_text(vectors.model_dump_json())
    originals = {
        name: (path.parent / name).read_bytes()
        for name in ["catalogue.json", "target.json", "vectors.json"]
    }
    output, result, row = _run(prepared)
    assert row["state"] == "evaluated" and row["source_current"] and row["audit_passed"]
    assert result["summary"]["independently_valid_cheaper_offers"] == 3
    assert [offer["delivered_savings_cents"] for offer in row["offers"]] == [800, 1300, 1800]
    raw = json.loads((output / "raw/first.json").read_text())
    assert set(target.context.delivery.product_rule_ids.values()) == {"quote_test_product"}
    for offer in raw["alternatives"]:
        assert set(offer["context"]["delivery"]["product_rule_ids"].values()) == {
            f"quote_{offer['product_id']}"
        }
    ratings = _ratings(output, result["run_sha256"], row)
    scored = ev.score_ratings(output, result["run_sha256"], ratings)
    assert scored["verified_offers"] == 3 and scored["fully_rated_offers"] == 3
    assert originals == {name: (path.parent / name).read_bytes() for name in originals}


@pytest.mark.parametrize(
    "mutation", ["source_quote", "candidate_quote", "context_hash", "removed_kept"]
)
def test_quote_option_audit_rejects_untrusted_context_and_selection(mutation: str) -> None:
    cat = _multi_quote_catalogue()
    target, vectors = _target(cat)
    raw = _search(cat, target, vectors)
    assert _audit(cat, target, vectors, raw)["audit_passed"]
    option = raw["alternatives"][0]
    if mutation == "source_quote":
        raw["source_report"]["context_hash"] = option["result"]["report"]["context_hash"]
    elif mutation == "candidate_quote":
        option["context"]["delivery"] = target.context.delivery.model_dump(mode="json")
    elif mutation == "context_hash":
        option["result"]["report"]["context_hash"] = raw["source_report"]["context_hash"]
    else:
        # Remove a protected purchase without re-solving or dropping the raw offer row.
        plan = option["result"]["plan"]
        plan["verification"] = None
        plan["delivery"] = None
        plan["items"] = plan["items"][:1]
        plan["placements"] = [p for p in plan["placements"] if p["item"] == "target"]
    row = _audit(cat, target, vectors, raw)
    assert not row["audit_passed"] and len(row["offers"]) == 3
    assert not row["offers"][0]["valid_cheaper_offer"]


def test_unavailable_current_quotes_do_not_disappear_from_evaluation_denominator(
    prepared: tuple,
) -> None:
    path, *_ = prepared
    cat = _multi_quote_catalogue()
    cat.policy.max_delivery_age_hours = 1
    approve_record(cat.policy)
    target, vectors = _target(cat)
    registry = json.loads(path.read_text())
    registry["as_of"] = (NOW + timedelta(hours=1)).isoformat()
    path.write_text(json.dumps(registry))
    (path.parent / "catalogue.json").write_text(cat.model_dump_json())
    (path.parent / "target.json").write_text(target.model_dump_json())
    (path.parent / "vectors.json").write_text(vectors.model_dump_json())
    _, result, row = _run(prepared)
    assert row["state"] == "evaluated" and row["service_status"] == "invalid_input"
    assert not row["source_current"] and not row["offers"]
    assert result["summary"]["registered_targets"] == 1
    assert result["summary"]["independently_valid_cheaper_offers"] == 0
