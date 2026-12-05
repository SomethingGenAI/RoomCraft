"""Authored bed-use profiles; no retailer evidence or physical-use claims."""

from copy import deepcopy

import pytest
from catalogue_fixtures import NOW, approve_record, make_catalogue, source_length
from test_catalogue_assembly import make_assembly

from roomcraft_api.catalogue import catalogue_snapshot_id, review_hash, validate_catalogue
from roomcraft_api.catalogue_quotes import resolve_delivery
from roomcraft_schema import (
    CatalogueItem,
    CheckPolicy,
    DoorOpening,
    ItemPlacement,
    Obstacle,
    Plan,
    Point,
    Room,
    SolveLimits,
    VerificationContext,
)
from roomcraft_schema.catalogue import CatalogueFile, ClearanceEvidence, ClearanceHeuristic
from roomcraft_schema.commerce import PurchaseIdentity
from roomcraft_solver.checker import report_is_current, verify_plan
from roomcraft_solver.costing import quote_delivery
from roomcraft_solver.placement import solve_layout

PROFILES = ["single_left", "single_right"]


def bed_catalogue() -> CatalogueFile:
    """An explicit fixed synthetic recipe with two pure human-use allowances."""
    catalogue = make_catalogue()
    make_assembly(catalogue)
    product = catalogue.products[0]
    product.category = "bed"
    product.access_sides = ["left", "right"]
    product.allowed_bed_access_profiles = list(PROFILES)
    rule_id = "fixed_bed_long_side_approach_v1"
    product.clearance = ClearanceEvidence(
        method="no_motion",
        other_sides_cm={"back": 0},
        side_heuristic_ids={"left": rule_id, "right": rule_id},
        evidence=product.identity_evidence.model_copy(deep=True),
    )
    catalogue.policy.heuristics[rule_id] = ClearanceHeuristic(
        id=rule_id,
        method="fixed_allowance",
        categories=["bed"],
        allowance_cm=80,
        rationale="Authored use assumption for software tests only.",
        validation_evidence=["https://example.test/use-policy"],
    )
    catalogue.policy.allowed_bed_access_profiles = list(PROFILES)
    approve_record(catalogue.policy)
    approve_record(product)
    return catalogue


def bed_case(catalogue: CatalogueFile, profile: str, rotation: int = 0) -> tuple:
    checked = validate_catalogue(
        catalogue, postal_code="80331", as_of=NOW, bed_access_profile=profile
    )
    assessment = checked.assessments[0]
    assert assessment.eligible, assessment.issues
    room = Room(
        schema_version="1.0",
        id="bed_room",
        revision=1,
        ceiling_height_cm=250,
        outline=[Point(x_cm=x, y_cm=y) for x, y in [(0, 0), (500, 0), (500, 500), (0, 500)]],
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
    product = assessment.snapshot
    placement = ItemPlacement(item="bed", x_cm=200, y_cm=200, rotation=rotation)
    plan = Plan(
        schema_version="1.0",
        id="bed_plan",
        room_id=room.id,
        room_revision=1,
        catalogue_snapshot=checked.snapshot_id,
        budget_cents=20000,
        items=[
            CatalogueItem(
                id="bed",
                source="catalogue",
                product_id=assessment.product_id,
                snapshot=product,
                role="must_have",
                priority=1,
                pinned=True,
            )
        ],
        placements=[placement],
    )
    context = VerificationContext(
        policy=CheckPolicy(
            id="authored_bed_use",
            walkway_width_cm=60,
            window_clearance_cm=60,
            radiator_clearance_cm=0,
            allowed_rotations=[0, 90, 180, 270],
        ),
        catalogue_snapshot=checked.snapshot_id,
        budget_cents=20000,
        products={a.product_id: a.snapshot for a in checked.assessments if a.eligible},
        delivery=resolve_delivery(plan, checked),
        required_item_ids=["bed"],
        pinned_placements=[placement],
        pinned_product_ids={"bed": assessment.product_id},
        pinned_assemblies={
            "bed": [
                PurchaseIdentity(product_id=line.product_id, quantity=line.quantity)
                for line in product.purchase_lines
            ]
        },
        access_sides={"bed": assessment.access_sides},
        entrance_id="entry",
    )
    plan.delivery = quote_delivery(plan, context)
    return room, plan, context, checked


@pytest.mark.parametrize("profile", PROFILES)
def test_profile_changes_only_reviewed_human_use(catalogue: CatalogueFile, profile: str) -> None:
    catalogue = bed_catalogue()
    before = deepcopy(catalogue.model_dump())
    default = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    current = validate_catalogue(
        catalogue, postal_code="80331", as_of=NOW, bed_access_profile=profile
    )
    base, selected = default.assessments[0], current.assessments[0]
    assert base.eligible and selected.eligible
    active = profile.removeprefix("single_")
    unused = "right" if active == "left" else "left"
    expected = base.snapshot.model_dump()
    expected[f"{unused}_clearance_cm"] = 0
    assert selected.snapshot.model_dump() == expected
    assert selected.access_sides == [active]
    assert set(selected.clearance.side_heuristic_ids) == {active}
    assert selected.clearance.assumed
    assert current.bed_access_profile == profile
    assert current.snapshot_id == default.snapshot_id == catalogue_snapshot_id(catalogue)
    assert catalogue.model_dump() == before
    assert default.delivery == current.delivery and default.quote_options == current.quote_options
    assert "bed_access_profile" not in default.model_dump()


@pytest.mark.parametrize(
    "change",
    [
        "capability",
        "policy_capability",
        "mechanism",
        "measured_side",
        "assembly",
        "installation",
        "rule",
        "review",
        "policy_review",
        "source",
        "commerce",
    ],
)
def test_single_profile_never_erases_missing_or_mechanical_facts(change: str) -> None:
    catalogue = bed_catalogue()
    product = catalogue.products[0]
    if change == "capability":
        product.allowed_bed_access_profiles = []
    elif change == "policy_capability":
        catalogue.policy.allowed_bed_access_profiles = []
    elif change == "mechanism":
        product.clearance.method = "measured"
        product.clearance.extent = source_length("10")
    elif change == "measured_side":
        del product.clearance.side_heuristic_ids["right"]
        product.clearance.other_sides_cm["right"] = 20
    elif change == "assembly":
        product.assembly = None
    elif change == "installation":
        product.installation = "wall_anchored"
    elif change == "rule":
        catalogue.policy.heuristics["fixed_bed_long_side_approach_v1"].allowance_cm = 79
    elif change == "review":
        product.approval = None
    elif change == "policy_review":
        catalogue.policy.approval = None
    elif change == "source":
        product.clearance.evidence = None
    else:
        product.assembly.parts[0].availability.state = "unknown"
    if change == "source":
        with pytest.raises(ValueError):
            validate_catalogue(
                catalogue, postal_code="80331", as_of=NOW, bed_access_profile="single_left"
            )
        return
    if change not in ("review", "policy_review"):
        approve_record(product)
        approve_record(catalogue.policy)
    checked = validate_catalogue(
        catalogue, postal_code="80331", as_of=NOW, bed_access_profile="single_left"
    )
    assert not checked.assessments[0].eligible
    assert checked.assessments[0].snapshot is None


def test_capability_and_policy_edits_invalidate_existing_review() -> None:
    catalogue = bed_catalogue()
    catalogue.products[0].allowed_bed_access_profiles.remove("single_right")
    checked = validate_catalogue(
        catalogue, postal_code="80331", as_of=NOW, bed_access_profile="single_left"
    )
    assert any(i.code == "REVIEW_OUTDATED" for i in checked.assessments[0].issues)
    with pytest.raises(ValueError, match="unknown bed access profile"):
        validate_catalogue(catalogue, postal_code="80331", as_of=NOW, bed_access_profile="none")


@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
@pytest.mark.parametrize("profile", PROFILES)
@pytest.mark.parametrize("distance, valid", [(79, False), (80, True)])
def test_rotated_access_79_blocks_80_passes(
    rotation: int, profile: str, distance: int, valid: bool
) -> None:
    room, plan, context, checked = bed_case(bed_catalogue(), profile, rotation)
    product = checked.assessments[0].snapshot
    width, depth = (
        (product.w_cm, product.d_cm) if rotation in (0, 180) else (product.d_cm, product.w_cm)
    )
    x, y = 200, 200
    direction = (rotation + (90 if profile == "single_left" else 270)) % 360
    # Obstacle begins exactly at/before the outer edge of the required local side strip.
    bounds = {
        0: (x, y + depth + distance, width, 10),
        90: (x - distance - 10, y, 10, depth),
        180: (x, y - distance - 10, width, 10),
        270: (x + width + distance, y, 10, depth),
    }[direction]
    room.obstacles = [
        Obstacle(
            id="limit",
            kind="other",
            x_cm=bounds[0],
            y_cm=bounds[1],
            w_cm=bounds[2],
            d_cm=bounds[3],
            height_cm=100,
        )
    ]
    report = verify_plan(room, plan, context)
    assert report.passed == valid, report
    assert ("CLEARANCE_BLOCKED" in {v.code for v in report.violations}) != valid
    result = solve_layout(room, plan, context, SolveLimits(time_limit_s=2, max_candidates=5))
    assert (result.status == "verified") == valid, result


def test_changed_profile_cannot_reuse_report_or_quote_validation() -> None:
    catalogue = bed_catalogue()
    room, plan, context, checked = bed_case(catalogue, "single_left")
    report = verify_plan(room, plan, context)
    assert report.passed
    changed = validate_catalogue(
        catalogue, postal_code="80331", as_of=NOW, bed_access_profile="single_right"
    )
    context.access_sides["bed"] = changed.assessments[0].access_sides
    context.products[plan.items[0].product_id] = changed.assessments[0].snapshot
    assert not report_is_current(report, room, plan, context)
    with pytest.raises(ValueError, match="identical currently eligible"):
        resolve_delivery(plan, changed)
    assert resolve_delivery(plan, checked)


def test_empty_capabilities_keep_legacy_hashes(catalogue: CatalogueFile) -> None:
    assert catalogue.products[0].allowed_bed_access_profiles == []
    assert catalogue.policy.allowed_bed_access_profiles == []
    raw = catalogue.model_dump(mode="json")
    for record in [raw["policy"], *raw["products"]]:
        record.pop("allowed_bed_access_profiles", None)
    legacy = CatalogueFile.model_validate(raw)
    assert review_hash(legacy.products[0]) == catalogue.products[0].approval.content_hash
    assert review_hash(legacy.policy) == catalogue.policy.approval.content_hash
    assert catalogue_snapshot_id(legacy) == catalogue_snapshot_id(catalogue)


@pytest.mark.parametrize("profile", PROFILES)
def test_profile_survives_alternatives_audit_and_registered_baseline(profile: str) -> None:
    import json

    from evaluation import alternatives as evaluation
    from evaluation.baseline_contract import BaselineCase, grade_raw, selection_context
    from evaluation.k4_pairing import CaseRejected, _case_authority
    from roomcraft_api.alternatives import find_similar_for_less
    from roomcraft_api.embeddings import content_hash
    from roomcraft_schema.alternatives import AlternativeSearchLimits
    from roomcraft_schema.embeddings import EmbeddingSpace, EmbeddingVector

    catalogue = bed_catalogue()
    cheap = catalogue.products[0].model_copy(deep=True)
    cheap.id = cheap.variant_id = "cheap_bed"
    cheap.price.amount = "29.99"
    cheap.image_sha256 = content_hash(b"authored-cheap-bed")
    approve_record(cheap)
    catalogue.products.append(cheap)
    room, plan, context, checked = bed_case(catalogue, profile)
    plan.items[0].pinned = False
    context.pinned_placements = []
    context.pinned_product_ids = {}
    context.pinned_assemblies = {}
    assert verify_plan(room, plan, context).passed
    space = EmbeddingSpace(
        provider="google", model="authored", model_revision="test", recipe_id="test", dimensions=2
    )
    vectors = {
        p.id: EmbeddingVector(
            space=space,
            input_kind="image",
            source_hash=p.image_sha256,
            created_at=NOW,
            values=[1.0, 0.0],
        )
        for p in catalogue.products
    }
    limits = AlternativeSearchLimits(
        max_results=3, max_products=5, solve=SolveLimits(time_limit_s=4, max_candidates=10)
    )
    result = find_similar_for_less(
        room,
        plan,
        context,
        catalogue,
        vectors,
        space,
        limits,
        target_item_id="bed",
        as_of=NOW,
        bed_access_profile=profile,
    )
    assert result.status == "complete" and len(result.alternatives) == 1, result
    option = result.alternatives[0]
    assert option.context.access_sides["bed"] == [profile.removeprefix("single_")]
    assert option.delivered_savings_cents == 2000
    target = evaluation.TargetInput(
        room=room,
        source=plan,
        context=context,
        target_item_id="bed",
        limits=limits,
        bed_access_profile=profile,
    )
    audited = evaluation.audit_result(
        target,
        catalogue,
        evaluation.VectorBundle(space=space, vectors=vectors),
        NOW,
        result.model_dump(),
        target_id="authored",
        input_sha256=content_hash(b"authored-profile-input"),
    )
    assert audited["source_current"]
    assert len(audited["offers"]) == 1 and audited["offers"][0]["valid_cheaper_offer"], audited
    assert audited["audit_passed"], audited
    case = BaselineCase(
        id="profile_baseline",
        source_group="authored_profile_dev",
        room=room,
        initial_selection=plan,
        context=context,
        allowed_products={"bed": list(vectors)},
        wish_text="Authored one-person bed profile.",
        catalogue_validation=checked,
    )
    _case_authority(case, catalogue, NOW)
    candidate = option.result.plan
    raw = json.dumps(
        {
            "status": "plan",
            "items": [{"id": i.id, "product_id": i.product_id} for i in candidate.items],
            "placements": [p.model_dump() for p in candidate.placements],
        }
    )
    grade = grade_raw(case, raw)
    assert grade.outcome == "valid", grade
    assert selection_context(case, grade.candidate).access_sides["bed"] == [
        profile.removeprefix("single_")
    ]
    mismatched = case.model_copy(deep=True)
    mismatched.catalogue_validation.bed_access_profile = "catalogue_default"
    with pytest.raises(CaseRejected, match="AUTHORITY_MISMATCH"):
        _case_authority(mismatched, catalogue, NOW)
    # Default revalidation must not silently reduce the double-sided requirement.
    default_search = find_similar_for_less(
        room, plan, context, catalogue, vectors, space, limits, target_item_id="bed", as_of=NOW
    )
    assert default_search.status == "invalid_input"


@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
@pytest.mark.parametrize("profile", PROFILES)
def test_single_profile_allows_unused_long_side_at_wall(rotation: int, profile: str) -> None:
    catalogue = bed_catalogue()
    room, plan, context, checked = bed_case(catalogue, profile, rotation)
    product = checked.assessments[0].snapshot
    width, depth = (
        (product.w_cm, product.d_cm) if rotation in (0, 180) else (product.d_cm, product.w_cm)
    )
    unused_direction = (rotation + (270 if profile == "single_left" else 90)) % 360
    x, y = {0: (200, 500 - depth), 90: (0, 200), 180: (200, 0), 270: (500 - width, 200)}[
        unused_direction
    ]
    plan.placements[0].x_cm = x
    plan.placements[0].y_cm = y
    context.pinned_placements = [plan.placements[0].model_copy(deep=True)]
    assert verify_plan(room, plan, context).passed
    solved = solve_layout(room, plan, context, SolveLimits(time_limit_s=2, max_candidates=5))
    assert solved.status == "verified", solved
    default = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    context.products[plan.items[0].product_id] = default.assessments[0].snapshot
    context.access_sides["bed"] = default.assessments[0].access_sides
    plan.items[0].snapshot = default.assessments[0].snapshot
    assert not verify_plan(room, plan, context).passed
    assert (
        solve_layout(room, plan, context, SolveLimits(time_limit_s=2, max_candidates=5)).status
        != "verified"
    )


def test_single_profile_needs_standing_height_only_at_selected_side() -> None:
    from roomcraft_schema import SlopedZone

    catalogue = bed_catalogue()
    room, plan, context, checked = bed_case(catalogue, "single_left")
    context.policy.standing_headroom_cm = 200
    room.sloped_zones = [SlopedZone(id="roof", wall=1, low_height_cm=100, full_height_at_cm=300)]
    assert verify_plan(room, plan, context).passed
    right = validate_catalogue(
        catalogue, postal_code="80331", as_of=NOW, bed_access_profile="single_right"
    ).assessments[0]
    context.products[plan.items[0].product_id] = right.snapshot
    context.access_sides["bed"] = right.access_sides
    plan.items[0].snapshot = right.snapshot
    report = verify_plan(room, plan, context)
    assert not report.passed
    assert any(v.code == "CLEARANCE_BLOCKED" and v.target == "roof" for v in report.violations), (
        report
    )
