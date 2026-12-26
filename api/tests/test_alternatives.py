"""Synthetic products/vectors; replacements use the actual solver and independent checker."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta

import pytest
from catalogue_fixtures import NOW, approve_record, source_length

from roomcraft_api import alternatives
from roomcraft_api.alternatives import find_similar_for_less
from roomcraft_api.catalogue import validate_catalogue
from roomcraft_api.catalogue_quotes import resolve_delivery
from roomcraft_api.embedding_profiles import PROFILE_RECIPE_ID, product_embedding_input
from roomcraft_api.embeddings import content_hash
from roomcraft_schema import (
    CatalogueItem,
    CheckPolicy,
    DoorOpening,
    ItemPlacement,
    Plan,
    Point,
    Room,
    SolveLimits,
    SolveResult,
    VerificationContext,
    Violation,
)
from roomcraft_schema.alternatives import AlternativeSearchLimits, AlternativeSearchResult
from roomcraft_schema.catalogue import CatalogueFile
from roomcraft_schema.embeddings import EmbeddingSpace, EmbeddingVector
from roomcraft_solver.checker import report_is_current, verify_plan
from roomcraft_solver.placement import solve_layout


@dataclass
class Scenario:
    catalogue: CatalogueFile
    room: Room
    source: Plan
    context: VerificationContext
    vectors: dict[str, EmbeddingVector]
    space: EmbeddingSpace
    limits: AlternativeSearchLimits

    def search(self, **kwargs: object) -> AlternativeSearchResult:
        args = {"target_item_id": "target", "as_of": NOW, **kwargs}
        return find_similar_for_less(
            self.room,
            self.source,
            self.context,
            self.catalogue,
            self.vectors,
            self.space,
            self.limits,
            **args,
        )


def _setup(catalogue: CatalogueFile, *, keep_other: bool = True) -> Scenario:
    checked = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    room = Room(
        schema_version="1.0",
        id="synthetic_room",
        revision=1,
        ceiling_height_cm=250,
        outline=[Point(x_cm=x, y_cm=y) for x, y in [(0, 0), (300, 0), (300, 300), (0, 300)]],
        openings=[
            DoorOpening(
                id="entry",
                kind="door",
                wall=3,
                offset_cm=20,
                width_cm=80,
                hinge="start",
                swing="inward",
            )
        ],
    )
    products = {a.product_id: a.snapshot for a in checked.assessments if a.eligible}
    pin = ItemPlacement(item="kept", x_cm=200, y_cm=100, rotation=0)
    context = VerificationContext(
        policy=CheckPolicy(
            walkway_width_cm=60,
            id="synthetic",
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
        pinned_placements=[pin] if keep_other else [],
        pinned_product_ids={"kept": "test_product"} if keep_other else {},
        access_sides={key: ["front"] for key in (["target", "kept"] if keep_other else ["target"])},
    )
    items = [
        CatalogueItem(
            id="target",
            source="catalogue",
            product_id="test_product",
            snapshot=products["test_product"],
            role="must_have",
            priority=1,
        )
    ]
    if keep_other:
        items.append(
            CatalogueItem(
                id="kept",
                source="catalogue",
                product_id="test_product",
                snapshot=products["test_product"],
                role="optional",
                priority=2,
                pinned=True,
            )
        )
    selection = Plan(
        schema_version="1.0",
        id="source_plan",
        room_id=room.id,
        room_revision=1,
        budget_cents=context.budget_cents,
        catalogue_snapshot=checked.snapshot_id,
        items=items,
    )
    limits = AlternativeSearchLimits(
        max_results=3,
        max_products=10,
        solve=SolveLimits(time_limit_s=5, max_candidates=20),
    )
    context.delivery = resolve_delivery(selection, checked)
    solved = solve_layout(room, selection, context, limits.solve)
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
            values={"test_product": [1.0, 0.0], "huge": [0.999, 0.01]}.get(p.id, [0.8, 0.6]),
        )
        for p in catalogue.products
    }
    return Scenario(catalogue, room, solved.plan, context, vectors, space, limits)


@pytest.fixture
def scenario(catalogue: CatalogueFile) -> Scenario:
    base = catalogue.products[0]
    base.image_sha256 = content_hash(base.id.encode())
    cheap = base.model_copy(deep=True, update={"id": "cheap", "variant_id": "cheap"})
    cheap.price.amount = "39.99"
    cheap.image_sha256 = content_hash(b"cheap")
    cheap.dimensions.width = source_length("40")
    huge = base.model_copy(deep=True, update={"id": "huge", "variant_id": "huge"})
    huge.price.amount = "29.99"
    huge.image_sha256 = content_hash(b"huge")
    huge.dimensions.width = source_length("400")
    huge.dimensions.depth = source_length("400")
    catalogue.products.extend([cheap, huge])
    for product in catalogue.products:
        approve_record(product)
    return _setup(catalogue)


def test_only_cheaper_fitting_replacement_preserves_every_other_item(scenario: Scenario) -> None:
    before = scenario.source.model_dump()
    result = scenario.search()
    assert result.status == "complete", result
    assert [(a.product_id, a.outcome) for a in result.attempts] == [
        ("huge", "infeasible"),
        ("cheap", "verified"),
    ]
    assert len(result.alternatives) == 1
    option = result.alternatives[0]
    assert option.delivered_savings_cents == 1000
    assert option.unit_price_difference_cents == -1000
    assert option.size_difference.w_cm == -11
    plan = option.result.plan
    assert [item.id for item in plan.items] == ["target", "kept"]
    assert plan.items[0].role == "must_have" and plan.items[1] == scenario.source.items[1]
    assert (
        next(p for p in plan.placements if p.item == "kept")
        == scenario.context.pinned_placements[0]
    )
    assert verify_plan(scenario.room, plan, option.context).passed
    assert report_is_current(option.result.report, scenario.room, plan, option.context)
    assert scenario.source.model_dump() == before


@pytest.mark.parametrize("wider", [False, True])
def test_cheaper_edit_prefers_the_replaced_spot_but_never_pins_it(
    scenario: Scenario, wider: bool
) -> None:
    if wider:
        # A wider model at the same spot would overlap the pinned neighbour.
        cheap = next(p for p in scenario.catalogue.products if p.id == "cheap")
        cheap.dimensions.width = source_length("90")
        approve_record(cheap)
        scenario = _setup(scenario.catalogue)
    scenario.context.policy.require_walkway = False
    before = ItemPlacement(item="target", x_cm=117, y_cm=115, rotation=180)
    kept = scenario.context.pinned_placements[0]
    scenario.source.placements = [before, kept]
    scenario.source.verification = None
    assert verify_plan(scenario.room, scenario.source, scenario.context).passed
    result = scenario.search(require_lower_item_price=True)
    assert len(result.alternatives) == 1
    option = result.alternatives[0]
    plan = option.result.plan
    assert verify_plan(scenario.room, plan, option.context).passed
    assert kept in plan.placements
    if wider:
        assert before not in plan.placements
    else:
        assert before in plan.placements


def test_lost_free_shipping_is_not_a_saving(scenario: Scenario) -> None:
    tariff = scenario.catalogue.delivery_rules[0]
    tariff.rule.fee_cents = 2000
    tariff.rule.free_at_subtotal_cents = 9000
    approve_record(tariff)
    scenario = _setup(scenario.catalogue)
    result = scenario.search()
    assert result.status == "complete" and not result.alternatives
    assert {a.outcome for a in result.attempts} == {"not_cheaper"}


def test_expensive_matches_do_not_use_the_placement_product_limit(scenario: Scenario) -> None:
    catalogue = scenario.catalogue
    expensive = catalogue.products[2]
    expensive.price.amount = "99.99"
    approve_record(expensive)
    scenario = _setup(catalogue)
    scenario.limits.max_products = 1
    result = scenario.search()
    assert [(a.product_id, a.outcome) for a in result.attempts] == [
        ("huge", "not_cheaper"),
        ("cheap", "verified"),
    ]
    assert result.status == "complete"
    assert [a.product_id for a in result.alternatives] == ["cheap"]


@pytest.mark.parametrize("status", ["error", "invalid_input"])
def test_isolated_candidate_failure_keeps_verified_options(
    scenario: Scenario, monkeypatch: pytest.MonkeyPatch, status: str
) -> None:
    scenario.vectors["cheap"].values = [1.0, 0.0]

    def failed_candidate(
        room: Room, plan: Plan, context: VerificationContext, limits: SolveLimits, **kwargs: object
    ):
        if plan.items[0].product_id == "huge":
            return SolveResult(status=status, reason="Candidate failed", attempts=0, elapsed_s=0)
        return solve_layout(room, plan, context, limits, **kwargs)

    monkeypatch.setattr(alternatives, "solve_layout", failed_candidate)
    result = scenario.search()
    assert result.status == "limited"
    assert [a.product_id for a in result.alternatives] == ["cheap"]
    option = result.alternatives[0]
    assert verify_plan(scenario.room, option.result.plan, option.context).passed
    assert [a.outcome for a in result.attempts] == ["verified", status]


@pytest.mark.parametrize("failure", ["catalogue", "incomplete", "geometry"])
def test_shared_context_failure_blocks_even_earlier_options(
    scenario: Scenario, monkeypatch: pytest.MonkeyPatch, failure: str
) -> None:
    scenario.vectors["cheap"].values = [1.0, 0.0]

    def failed_context(
        room: Room, plan: Plan, context: VerificationContext, limits: SolveLimits, **kwargs: object
    ):
        if plan.items[0].product_id == "huge":
            bad = context.model_copy(update={"catalogue_snapshot": "changed"})
            report = verify_plan(room, plan, bad)
            if failure == "incomplete":
                report.complete = False
            elif failure == "geometry":
                report = verify_plan(room, scenario.source, scenario.context)
                assert report.passed
                report.passed = False
                report.violations = [Violation(code="ITEM_OVERLAP", items=["target", "kept"])]
            return SolveResult(
                status="invalid_input",
                reason="Shared context changed",
                attempts=0,
                elapsed_s=0,
                report=report,
            )
        return solve_layout(room, plan, context, limits, **kwargs)

    monkeypatch.setattr(alternatives, "solve_layout", failed_context)
    result = scenario.search()
    assert result.status == "error"
    assert not result.alternatives


def test_higher_unit_price_can_still_reduce_delivered_total(scenario: Scenario) -> None:
    catalogue = scenario.catalogue
    cheap = catalogue.products[1]
    tariff = catalogue.delivery_rules[0].model_copy(deep=True)
    tariff.id = tariff.rule.id = "other_tariff"
    tariff.rule.retailer_id = cheap.retailer_id = "other_shop"
    tariff.rule.fee_cents = 0
    cheap.delivery_rule_id = tariff.id
    cheap.price.amount = "54.99"
    approve_record(tariff)
    approve_record(cheap)
    catalogue.delivery_rules.append(tariff)
    edited = _setup(catalogue, keep_other=False)
    result = edited.search()
    option = result.alternatives[0]
    assert option.unit_price_difference_cents == 500
    assert option.delivered_savings_cents == 500
    assert not edited.search(require_lower_item_price=True).alternatives


@pytest.mark.parametrize("target", ["kept", "absent"])
def test_pinned_or_missing_targets_are_never_replaced(scenario: Scenario, target: str) -> None:
    result = scenario.search(target_item_id=target)
    assert result.status == "invalid_input" and not result.attempts and not result.alternatives


def test_source_plan_rechecked_against_current_geometry(scenario: Scenario) -> None:
    next(p for p in scenario.source.placements if p.item == "target").x_cm = 600
    result = scenario.search()
    assert result.status == "invalid_input" and not result.source_report.passed
    assert not result.alternatives


def test_stale_catalogue_cannot_supply_alternatives(scenario: Scenario) -> None:
    result = scenario.search(as_of=NOW + timedelta(days=1))
    assert result.status == "invalid_input" and not result.alternatives


def test_changed_catalogue_requires_replanning_source(scenario: Scenario) -> None:
    scenario.catalogue.products[0].price.amount = "1.00"
    result = scenario.search()
    assert result.status == "invalid_input" and result.source_report is None


@pytest.mark.parametrize("failure", ["missing", "hash", "space", "text"])
def test_missing_or_stale_source_embedding_is_not_faked(scenario: Scenario, failure: str) -> None:
    vector = scenario.vectors["test_product"]
    if failure == "missing":
        del scenario.vectors["test_product"]
    elif failure == "hash":
        vector.source_hash = content_hash(b"changed")
    elif failure == "space":
        vector.space = vector.space.model_copy(update={"model_revision": "changed"})
    else:
        vector.input_kind = "text"
    result = scenario.search()
    assert result.status == "invalid_input" and not result.alternatives


def test_candidate_limit_does_not_claim_no_fitting_alternative(scenario: Scenario) -> None:
    scenario.limits.max_products = 1
    result = scenario.search()
    assert result.status == "limited" and not result.alternatives
    assert '"placements"' not in result.model_dump_json()
    assert len(result.attempts) == 1 and result.attempts[0].outcome == "infeasible"


def test_late_verified_candidate_is_not_released(
    scenario: Scenario, monkeypatch: pytest.MonkeyPatch
) -> None:
    del scenario.vectors["huge"]
    clock = [0.0]
    monkeypatch.setattr(alternatives, "monotonic", lambda: clock[0])

    def late(*args: object, **kwargs: object):
        result = solve_layout(*args, **kwargs)
        assert result.status == "verified"
        clock[0] = scenario.limits.solve.time_limit_s + 1
        return result

    monkeypatch.setattr(alternatives, "solve_layout", late)
    result = scenario.search()
    assert result.status == "limited" and not result.alternatives
    assert '"placements"' not in result.model_dump_json()


def test_replacement_without_applicable_delivery_band_is_skipped(scenario: Scenario) -> None:
    from roomcraft_schema.commerce import DeliveryBand

    tariff = scenario.catalogue.delivery_rules[0]
    tariff.rule.fee_cents = None
    # Original two-product order is covered; cheaper replacements fall below the known range.
    tariff.rule.subtotal_bands = [DeliveryBand(min_subtotal_cents=9500, fee_cents=1000)]
    approve_record(tariff)
    scenario = _setup(scenario.catalogue)
    before = scenario.source.model_dump()
    result = scenario.search()
    assert result.status == "complete" and not result.alternatives
    assert len(result.attempts) == 2 and {a.outcome for a in result.attempts} == {"invalid_input"}
    assert scenario.source.model_dump() == before


def _profiles(scenario: Scenario) -> None:
    # Invented vectors exercise the profile contract, not provider/subjective style quality.
    scenario.space = scenario.space.model_copy(update={"recipe_id": PROFILE_RECIPE_ID})
    scenario.vectors = {
        product.id: EmbeddingVector(
            space=scenario.space,
            input_kind="image_text",
            product_input=(provenance := product_embedding_input(product)),
            source_hash=provenance.source_hash,
            values=scenario.vectors[product.id].values,
            created_at=NOW,
        )
        for product in scenario.catalogue.products
    }


def test_profile_ranking_still_requires_cheaper_verified_baskets(scenario: Scenario) -> None:
    _profiles(scenario)
    result = scenario.search()
    assert result.status == "complete" and len(result.alternatives) == 1
    option = result.alternatives[0]
    assert option.product_id == "cheap" and option.delivered_savings_cents == 1000
    assert option.result.report.passed
    assert option.result.plan.placements[-1] == scenario.source.placements[-1]


def test_profile_target_with_changed_descriptor_is_not_reused(scenario: Scenario) -> None:
    _profiles(scenario)
    product = scenario.catalogue.products[0].model_copy(update={"title": "Changed source title"})
    provenance = product_embedding_input(product)
    scenario.vectors[product.id] = scenario.vectors[product.id].model_copy(
        update={"product_input": provenance, "source_hash": provenance.source_hash}
    )
    result = scenario.search()
    assert result.status == "invalid_input" and not result.alternatives
    assert not result.attempts
