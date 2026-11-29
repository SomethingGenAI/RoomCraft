"""Authored fixed-side construction/reviews; no real approval or usability claim."""

from __future__ import annotations

import pytest
from catalogue_fixtures import NOW, approve_record, source_length

from api.tests.test_catalogue_assembly import make_assembly
from roomcraft_api.catalogue import catalogue_snapshot_id, review_hash, validate_catalogue
from roomcraft_schema import (
    CatalogueItem,
    CheckPolicy,
    ItemPlacement,
    Plan,
    Room,
    SolveLimits,
    VerificationContext,
    compute_input_hash,
)
from roomcraft_schema.catalogue import CatalogueFile, ClearanceEvidence, ClearanceHeuristic
from roomcraft_solver.checker import context_hash, verify_plan
from roomcraft_solver.costing import quote_delivery
from roomcraft_solver.placement import solve_layout

SIDES = ("front", "left", "back", "right")


def _fixed(catalogue: CatalogueFile, side: str, amount: int = 60) -> None:
    product = catalogue.products[0]
    catalogue.policy.heuristics["fixed"] = ClearanceHeuristic(
        id="fixed",
        method="fixed_allowance",
        categories=["storage"],
        allowance_cm=amount,
        rationale="Authored human-use allowance for source-confirmed no-motion sides only.",
        validation_evidence=["https://example.test/authored-use-policy"],
    )
    product.clearance.method = "fixed_allowance" if side == "front" else "no_motion"
    product.clearance.extent = None
    product.clearance.evidence.excerpt = "Authored fixed construction without moving mechanisms."
    if side == "front":
        product.clearance.heuristic_id = "fixed"
    else:
        product.clearance.other_sides_cm.pop(side)
        product.clearance.side_heuristic_ids = {side: "fixed"}
    approve_record(catalogue.policy)
    approve_record(product)


def _result(catalogue: CatalogueFile):
    return validate_catalogue(catalogue, postal_code="80331", as_of=NOW).assessments[0]


@pytest.mark.parametrize("side", SIDES)
@pytest.mark.parametrize("depth", ["0.1", "200.1"])
def test_fixed_use_is_exact_policy_value_independent_of_dimensions(
    catalogue: CatalogueFile,
    side: str,
    depth: str,
) -> None:
    _fixed(catalogue, side, 80)
    product = catalogue.products[0]
    product.dimensions.depth = source_length(depth)
    product.dimensions.width = source_length(depth)
    approve_record(product)
    result = _result(catalogue)
    assert result.eligible, result.issues
    assert getattr(result.snapshot, side + "_clearance_cm") == 80
    assert result.clearance.assumed
    assert result.clearance.policy_id == catalogue.policy.id
    assert result.clearance.source_url == product.clearance.evidence.url
    assert result.clearance.heuristic_id == ("fixed" if side == "front" else None)
    assert result.clearance.side_heuristic_ids == ({} if side == "front" else {side: "fixed"})
    assert all(getattr(result.snapshot, s + "_clearance_cm") == 0 for s in SIDES if s != side)


@pytest.mark.parametrize("side", ["front", "back"])
@pytest.mark.parametrize(
    "problem",
    [
        "no_rule",
        "wrong_category",
        "wrong_method",
        "policy_unreviewed",
        "product_unreviewed",
        "changed_policy",
        "changed_product",
        "unknown_side",
        "no_evidence",
        "no_dimensions",
    ],
)
def test_fixed_allowances_preserve_source_policy_category_and_approval_gates(
    catalogue: CatalogueFile,
    side: str,
    problem: str,
) -> None:
    _fixed(catalogue, side)
    product = catalogue.products[0]
    if problem == "no_rule":
        catalogue.policy.heuristics.pop("fixed")
        approve_record(catalogue.policy)
    elif problem == "wrong_category":
        product.category = "chair"
    elif problem == "wrong_method":
        catalogue.policy.heuristics["fixed"] = catalogue.policy.heuristics["equal"].model_copy(
            update={"id": "fixed"},
            deep=True,
        )
        approve_record(catalogue.policy)
    elif problem == "policy_unreviewed":
        catalogue.policy.approval = None
    elif problem == "product_unreviewed":
        product.approval = None
    elif problem == "changed_policy":
        catalogue.policy.heuristics["fixed"].allowance_cm += 1
    elif problem == "changed_product":
        product.clearance.evidence.excerpt += " New unreviewed source statement."
    elif problem == "unknown_side":
        product.clearance.other_sides_cm.pop("right")
    elif problem == "no_evidence":
        data = product.clearance.model_dump()
        del data["evidence"]
        with pytest.raises(ValueError):
            ClearanceEvidence.model_validate(data)
        return
    else:
        product.dimensions = None
    if problem not in {"changed_product", "product_unreviewed"}:
        approve_record(product)
    result = _result(catalogue)
    assert not result.eligible and result.snapshot is None
    assert result.issues


@pytest.mark.parametrize("value", [None, -1, True, 1.5, "60"])
def test_fixed_rule_requires_explicit_nonnegative_whole_centimetres(
    catalogue: CatalogueFile,
    value: object,
) -> None:
    _fixed(catalogue, "front")
    raw = catalogue.policy.heuristics["fixed"].model_dump()
    raw["allowance_cm"] = value
    with pytest.raises(ValueError):
        ClearanceHeuristic.model_validate(raw)
    del raw["allowance_cm"]
    with pytest.raises(ValueError):
        ClearanceHeuristic.model_validate(raw)


@pytest.mark.parametrize(
    "field,value",
    [
        ("numerator", 1),
        ("denominator", 1),
        ("minimum_cm", 60),
        ("leaf_count", 2),
    ],
)
def test_fixed_rule_rejects_formula_fields(
    catalogue: CatalogueFile,
    field: str,
    value: object,
) -> None:
    _fixed(catalogue, "front")
    raw = catalogue.policy.heuristics["fixed"].model_dump()
    raw[field] = value
    with pytest.raises(ValueError):
        ClearanceHeuristic.model_validate(raw)


@pytest.mark.parametrize("rule", ["equal", "depth"])
def test_old_methods_reject_fixed_field(catalogue: CatalogueFile, rule: str) -> None:
    raw = catalogue.policy.heuristics[rule].model_dump()
    raw["allowance_cm"] = 0
    with pytest.raises(ValueError):
        ClearanceHeuristic.model_validate(raw)


@pytest.mark.parametrize(
    "field,value",
    [
        ("extent", {"value": "10", "unit": "cm"}),
        ("leaf_count", 2),
        ("equal_leaves_confirmed", True),
    ],
)
def test_fixed_front_is_not_an_alias_for_unknown_or_measured_mechanism(
    catalogue: CatalogueFile,
    field: str,
    value: object,
) -> None:
    _fixed(catalogue, "front")
    raw = catalogue.products[0].clearance.model_dump()
    raw[field] = value
    with pytest.raises(ValueError):
        ClearanceEvidence.model_validate(raw)


def test_fixed_side_cannot_disguise_measured_motion(catalogue: CatalogueFile) -> None:
    _fixed(catalogue, "back")
    catalogue.products[0].clearance.other_sides_cm["back"] = 10
    approve_record(catalogue.products[0])
    result = _result(catalogue)
    assert not result.eligible
    assert any(i.code == "INVALID_VALUE" and i.field == "clearance" for i in result.issues)


def test_zero_is_explicit_assumed_policy_value_not_unknown(catalogue: CatalogueFile) -> None:
    _fixed(catalogue, "front", 0)
    result = _result(catalogue)
    assert result.eligible and result.clearance.front_cm == 0 and result.clearance.assumed


@pytest.mark.parametrize("side", ["front", "left"])
def test_complete_assembly_retains_fixed_allowance_and_requires_compatibility(
    catalogue: CatalogueFile,
    side: str,
) -> None:
    make_assembly(catalogue)
    _fixed(catalogue, side, 80)
    product = catalogue.products[0]
    product.assembly.dimensions.depth = source_length("240")
    approve_record(product)
    result = _result(catalogue)
    assert result.eligible, result.issues
    assert result.snapshot.d_cm == 240
    assert result.snapshot.purchase_lines and getattr(result.snapshot, side + "_clearance_cm") == 80
    product.assembly.compatibility_evidence[0].excerpt += " Changed unreviewed configuration."
    result = _result(catalogue)
    assert not result.eligible and result.snapshot is None
    assert any(i.code == "REVIEW_OUTDATED" for i in result.issues)


def _geometry(catalogue: CatalogueFile, side: str, rotation: int, overrun: int = 0) -> tuple:
    checked = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    product = checked.assessments[0]
    assert product.eligible
    snapshot = product.snapshot
    room = Room(
        schema_version="1.0",
        id="fixed_use_room",
        revision=1,
        ceiling_height_cm=250,
        outline=[{"x_cm": x, "y_cm": y} for x, y in [(0, 0), (400, 0), (400, 400), (0, 400)]],
        openings=[
            dict(
                id="entry",
                kind="door",
                wall=0,
                offset_cm=20,
                width_cm=80,
                hinge="start",
                swing="outward",
            )
        ],
    )
    w, d = (
        (snapshot.d_cm, snapshot.w_cm) if rotation in (90, 270) else (snapshot.w_cm, snapshot.d_cm)
    )
    direction = (rotation + SIDES.index(side) * 90) % 360
    x, y = {
        0: (180, 400 - d - 60 + overrun),
        90: (60 - overrun, 180),
        180: (180, 60 - overrun),
        270: (400 - w - 60 + overrun, 180),
    }[direction]
    placement = ItemPlacement(item="cabinet", x_cm=x, y_cm=y, rotation=rotation)
    context = VerificationContext(
        policy=CheckPolicy(
            id="authored",
            walkway_width_cm=60,
            window_clearance_cm=60,
            radiator_clearance_cm=10,
            allowed_rotations=[0, 90, 180, 270],
        ),
        budget_cents=6000,
        catalogue_snapshot=checked.snapshot_id,
        products={product.product_id: snapshot},
        delivery=checked.delivery,
        required_item_ids=["cabinet"],
        access_sides={"cabinet": [side]},
        entrance_id="entry",
        pinned_placements=[placement],
        pinned_product_ids={"cabinet": product.product_id},
    )
    plan = Plan(
        schema_version="1.0",
        id="fixed_use_plan",
        room_id=room.id,
        room_revision=1,
        budget_cents=6000,
        catalogue_snapshot=checked.snapshot_id,
        placements=[placement],
        items=[
            CatalogueItem(
                id="cabinet",
                source="catalogue",
                product_id=product.product_id,
                snapshot=snapshot,
                role="must_have",
                priority=1,
                pinned=True,
            )
        ],
    )
    plan.delivery = quote_delivery(plan, context)
    return room, plan, context


@pytest.mark.parametrize("side", SIDES)
@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
@pytest.mark.parametrize("overrun", [0, 1])
def test_compiled_fixed_allowances_rotate_into_actual_solver_and_independent_checker(
    catalogue: CatalogueFile,
    side: str,
    rotation: int,
    overrun: int,
) -> None:
    _fixed(catalogue, side)
    room, plan, context = _geometry(catalogue, side, rotation, overrun)
    report = verify_plan(room, plan, context)
    assert not report.input_issues, report
    assert report.passed == (overrun == 0), report
    result = solve_layout(room, plan, context, SolveLimits(time_limit_s=3, max_candidates=20))
    if overrun:
        assert "CLEARANCE_BLOCKED" in {v.code for v in report.violations}
        assert result.plan is None and result.status == "infeasible", result
    else:
        assert result.status == "verified", result
        assert verify_plan(room, result.plan, context).passed


def test_fixed_rule_change_invalidates_policy_snapshot_and_verification_inputs(
    catalogue: CatalogueFile,
) -> None:
    _fixed(catalogue, "back")
    room, plan, context = _geometry(catalogue, "back", 0)
    policy_hash = review_hash(catalogue.policy)
    snapshot_hash = catalogue_snapshot_id(catalogue)
    original_input = compute_input_hash(plan, room)
    original_context = context_hash(context)
    catalogue.policy.heuristics["fixed"].allowance_cm += 1
    assert review_hash(catalogue.policy) != policy_hash
    assert catalogue_snapshot_id(catalogue) != snapshot_hash
    assert not _result(catalogue).eligible
    approve_record(catalogue.policy)
    changed = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    assert changed.assessments[0].eligible
    plan.items[0].snapshot = changed.assessments[0].snapshot
    plan.catalogue_snapshot = changed.snapshot_id
    context.products["test_product"] = changed.assessments[0].snapshot
    context.catalogue_snapshot = changed.snapshot_id
    assert compute_input_hash(plan, room) != original_input
    assert context_hash(context) != original_context
    assert not verify_plan(room, plan, context).passed
