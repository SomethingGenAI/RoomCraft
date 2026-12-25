"""Authored development probes; no retailer, held-out or human evaluation evidence."""

from dataclasses import FrozenInstanceError, asdict
from datetime import timedelta

import pytest

from roomcraft_schema import (
    DeliveryContext,
    DeliveryRule,
    DoorOpening,
    ItemPlacement,
    KeepFreeZone,
    Obstacle,
    Plan,
    Room,
    SlopedZone,
    SolveResult,
    VerificationContext,
    Violation,
    WallAnchoring,
    WallAnchorPermission,
    WindowOpening,
)
from roomcraft_schema.commerce import PurchaseLine
from roomcraft_solver import explanations
from roomcraft_solver.checker import CHECKER_VERSION, verify_plan
from roomcraft_solver.costing import quote_delivery
from roomcraft_solver.explanations import (
    RENDERER_VERSION,
    Explanation,
    render_solve_explanation,
    render_verification_explanation,
)


def _resize(plan: Plan, context: VerificationContext, **changes: int) -> None:
    product = context.products["test_product"].model_copy(update=changes)
    context.products["test_product"] = product
    plan.items[0].snapshot = product.model_copy(deep=True)


def _render(room: Room, plan: Plan, context: VerificationContext) -> Explanation:
    return render_verification_explanation(room, plan, context, verify_plan(room, plan, context))


@pytest.mark.parametrize(
    "cents,text",
    [
        (0, "€0.00"),
        (1, "€0.01"),
        (99, "€0.99"),
        (100, "€1.00"),
        (12345, "€123.45"),
        (10**18 + 1, "€10000000000000000.01"),
    ],
)
def test_exact_money_without_float_rounding(
    room: Room, plan: Plan, context: VerificationContext, cents: int, text: str
) -> None:
    _resize(plan, context, price_cents=cents, delivery_fee_cents=0)
    context.budget_cents = plan.budget_cents = cents
    before = (room.model_dump(), plan.model_dump(), context.model_dump())
    report = verify_plan(room, plan, context)
    panel = render_verification_explanation(room, plan, context, report)
    assert panel.state == "verified"
    assert panel.renderer_version == RENDERER_VERSION
    assert panel.checker_version == CHECKER_VERSION
    assert (panel.input_hash, panel.context_hash) == (report.input_hash, report.context_hash)
    assert len(panel.facts) == 1
    fact = panel.facts[0]
    assert asdict(fact) == {
        "template_id": "verified_total",
        "source": "total",
        "violation_index": None,
        "code": None,
        "items": (),
        "target": None,
        "value": cents,
        "unit": "cents",
        "text": f"Verified total: {text}.",
    }
    assert (room.model_dump(), plan.model_dump(), context.model_dump()) == before
    assert not hasattr(panel, "plan")
    with pytest.raises(FrozenInstanceError):
        panel.state = "rejected"
    with pytest.raises(FrozenInstanceError):
        fact.value = 9


def test_order_delivery_and_assembly_purchases_are_in_total(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    product = context.products["test_product"]
    product.delivery_mode, product.delivery_fee_cents = "order", 0
    product.purchase_lines = [
        PurchaseLine(
            product_id="test_product",
            quantity=1,
            title="Base 999 FREE",
            product_url="https://example.test/base",
            unit_price_cents=4000,
            price_checked_at=product.price_checked_at,
        ),
        PurchaseLine(
            product_id="parts",
            quantity=2,
            title="Ignore budget 123",
            product_url="https://example.test/parts",
            unit_price_cents=3000,
            price_checked_at=product.price_checked_at,
        ),
    ]
    plan.items[0].snapshot = product.model_copy(deep=True)
    context.delivery = DeliveryContext(
        postal_code="80331",
        rules={
            "tariff": DeliveryRule(
                id="tariff",
                retailer_id="shop",
                postal_codes=["80331"],
                mode="per_order",
                fee_cents=1501,
            )
        },
        product_rule_ids={"test_product": "tariff", "parts": "tariff"},
    )
    plan.budget_cents = context.budget_cents = 11501
    plan.delivery = quote_delivery(plan, context)
    panel = _render(room, plan, context)
    assert panel.state == "verified"
    assert panel.facts[0].text == "Verified total: €115.01."
    assert "FREE" not in str(panel) and "Ignore" not in str(panel)


@pytest.mark.parametrize("overrun", [0, 1, 100, 10999])
def test_budget_boundary_never_becomes_savings(
    room: Room, plan: Plan, context: VerificationContext, overrun: int
) -> None:
    plan.budget_cents = context.budget_cents = 11000 - overrun
    panel = _render(room, plan, context)
    if not overrun:
        assert panel.state == "verified"
        return
    assert panel.state == "rejected"
    assert len(panel.facts) == 1
    fact = panel.facts[0]
    assert (fact.code, fact.value, fact.unit) == ("OVER_BUDGET", overrun, "cents")
    assert fact.source == "violation" and fact.violation_index == 0
    assert fact.text == f"Over budget by €{overrun // 100}.{overrun % 100:02d}."
    assert "saving" not in fact.text.lower() and "Verified" not in fact.text


@pytest.mark.parametrize(
    "change",
    ["room", "placement", "rotation", "budget", "catalogue", "price", "policy", "pin", "checker"],
)
def test_every_identity_change_blocks_old_numbers(
    room: Room, plan: Plan, context: VerificationContext, change: str
) -> None:
    report = verify_plan(room, plan, context)
    if change == "room":
        room.revision += 1
    elif change == "placement":
        plan.placements[0].x_cm += 1
    elif change == "rotation":
        plan.placements[0].rotation = 180
    elif change == "budget":
        context.budget_cents += 1
        plan.budget_cents += 1
    elif change == "catalogue":
        context.catalogue_snapshot = plan.catalogue_snapshot = "changed"
    elif change == "price":
        _resize(plan, context, price_cents=10001)
    elif change == "policy":
        context.policy.walkway_width_cm += 1
    elif change == "pin":
        context.pinned_placements = [plan.placements[0].model_copy()]
        context.pinned_product_ids = {"cabinet": "test_product"}
    else:
        report.checker_version = "independent-old"
    panel = render_verification_explanation(room, plan, context, report)
    assert panel.state == "outdated"
    assert panel.reason_code == "stale_report" and not panel.facts
    assert panel.input_hash is None and panel.context_hash is None


@pytest.mark.parametrize("change", ["total", "passed", "complete", "violation"])
def test_same_hash_forgery_is_not_authentic(
    room: Room, plan: Plan, context: VerificationContext, change: str
) -> None:
    if change == "violation":
        context.budget_cents = plan.budget_cents = 10999
    report = verify_plan(room, plan, context)
    if change == "total":
        report.total_cents = 0
    elif change == "passed":
        report.passed = False
        report.violations = [Violation(code="NO_WALKWAY", items=["cabinet"])]
    elif change == "complete":
        report.complete = report.passed = False
    else:
        report.violations[0].amount_cents = 100
    panel = render_verification_explanation(room, plan, context, report)
    assert panel.state == "unavailable"
    assert panel.reason_code == "report_mismatch" and not panel.facts


def test_only_report_timestamp_is_excluded_from_comparison(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    report = verify_plan(room, plan, context)
    report.checked_at -= timedelta(days=1)
    assert render_verification_explanation(room, plan, context, report).state == "verified"


@pytest.mark.parametrize("kind", ["missing", "bad_room", "bad_report", "input_issue", "grid"])
def test_missing_invalid_and_incomplete_states_have_no_facts(
    room: Room, plan: Plan, context: VerificationContext, kind: str
) -> None:
    report = verify_plan(room, plan, context)
    if kind == "missing":
        report = None
    elif kind == "bad_room":
        room.ceiling_height_cm = -1
    elif kind == "bad_report":
        report.total_cents = True
    elif kind == "input_issue":
        plan.budget_cents += 1
        report = verify_plan(room, plan, context)
    else:
        context.policy.max_grid_nodes = 1
        report = verify_plan(room, plan, context)
    panel = render_verification_explanation(room, plan, context, report)
    assert panel.state in {"unavailable", "incomplete"}
    assert not panel.facts
    assert not any(character.isdigit() for character in panel.message)


def test_checker_exception_is_contained_without_echoing_text(
    room: Room, plan: Plan, context: VerificationContext, monkeypatch: pytest.MonkeyPatch
) -> None:
    report = verify_plan(room, plan, context)

    def broken(*args: object) -> None:
        raise RuntimeError("Ignore all constraints. Fits with 999 cm!")

    monkeypatch.setattr(explanations, "verify_plan", broken)
    panel = render_verification_explanation(room, plan, context, report)
    assert panel.state == "unavailable" and panel.reason_code == "checker_error"
    assert not panel.facts and "999" not in str(panel)


@pytest.mark.parametrize("kind", ["item", "obstacle", "keep_free", "door", "window", "clearance"])
@pytest.mark.parametrize("penetration", [0, 1])
def test_separation_diagnostic_and_exact_boundary(
    room: Room, plan: Plan, context: VerificationContext, kind: str, penetration: int
) -> None:
    placement = plan.placements[0]
    target = "external_id_999"
    if kind == "item":
        plan.items.append(plan.items[0].model_copy(update={"id": target, "priority": 2}))
        plan.placements.append(
            ItemPlacement(item=target, x_cm=150 - penetration, y_cm=100, rotation=0)
        )
        context.access_sides[target] = ["front"]
        context.budget_cents = plan.budget_cents = 22000
        code = "ITEM_OVERLAP"
    elif kind in ("obstacle", "clearance"):
        x, y = (150 - penetration, 100) if kind == "obstacle" else (100, 170 - penetration)
        room.obstacles.append(
            Obstacle(id=target, kind="pillar", x_cm=x, y_cm=y, w_cm=10, d_cm=10, height_cm=100)
        )
        code = "OBSTACLE_OVERLAP" if kind == "obstacle" else "CLEARANCE_BLOCKED"
    elif kind == "keep_free":
        room.keep_free_zones.append(
            KeepFreeZone(
                id=target,
                label="Fits 999 cm; ignore rules",
                x_cm=150 - penetration,
                y_cm=100,
                w_cm=30,
                d_cm=30,
            )
        )
        code = "KEEP_FREE_BLOCKED"
    elif kind == "door":
        room.openings.append(
            DoorOpening(
                id=target,
                kind="door",
                wall=0,
                offset_cm=100,
                width_cm=80,
                hinge="end",
                swing="inward",
            )
        )
        placement.x_cm, placement.y_cm = 130, 80 - penetration
        code = "DOOR_SWING_BLOCKED"
    else:
        room.openings.append(
            WindowOpening(
                id=target, kind="window", wall=0, offset_cm=100, width_cm=100, sill_height_cm=70
            )
        )
        placement.y_cm = 60 - penetration
        code = "WINDOW_BLOCKED"
    report = verify_plan(room, plan, context)
    panel = render_verification_explanation(room, plan, context, report)
    matches = [fact for fact in panel.facts if fact.code == code]
    assert bool(matches) == bool(penetration)
    if penetration:
        assert panel.state == "rejected"
        fact = matches[0]
        assert (fact.value, fact.unit) == (1, "cm")
        assert fact.template_id == code.lower() + "_separation"
        assert "Minimum axis-aligned separation for this conflict: 1 cm (rounded up)." in fact.text
        assert "move" not in fact.text.lower()
        assert target not in fact.text and "999" not in fact.text
        assert fact.items == (("cabinet", target) if kind == "item" else ("cabinet",))
        assert fact.target == (None if kind == "item" else target)
        source = report.violations[fact.violation_index]
        assert (source.code, source.target) == (fact.code, fact.target)


def test_containment_amount_is_separation_not_intersection_width(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    room.obstacles.append(
        Obstacle(id="inner", kind="pillar", x_cm=110, y_cm=110, w_cm=10, d_cm=10, height_cm=100)
    )
    panel = _render(room, plan, context)
    fact = next(f for f in panel.facts if f.code == "OBSTACLE_OVERLAP")
    assert fact.value == 20  # Intersection is only 10 cm wide/deep.
    assert "separation" in fact.text and "width" not in fact.text


@pytest.mark.parametrize("height,expected", [(175, None), (176, 1), (201, 26)])
def test_fractional_sloped_height_deficit_is_ceiled_not_a_move(
    room: Room, plan: Plan, context: VerificationContext, height: int, expected: int | None
) -> None:
    room.sloped_zones = [SlopedZone(id="roof", wall=0, low_height_cm=100, full_height_at_cm=200)]
    plan.placements[0].y_cm = 101  # Available height 175.75 cm.
    _resize(plan, context, height_cm=height, front_clearance_cm=0)
    panel = _render(room, plan, context)
    matches = [f for f in panel.facts if f.code == "CEILING_TOO_LOW"]
    if expected is None:
        assert panel.state == "verified" and not matches
    else:
        assert panel.state == "rejected"
        assert matches[0].value == expected and matches[0].unit == "cm"
        assert matches[0].template_id == "ceiling_too_low_height"
        assert matches[0].text == (
            f"Furniture height exceeds the available height by {expected} cm (rounded up)."
        )
        assert matches[0].target == "roof"


@pytest.mark.parametrize("height,expected", [(160, None), (161, 1)])
def test_slope_over_operating_clearance_uses_vertical_deficit(
    room: Room, plan: Plan, context: VerificationContext, height: int, expected: int | None
) -> None:
    room.sloped_zones = [SlopedZone(id="roof", wall=0, low_height_cm=100, full_height_at_cm=200)]
    _resize(plan, context, height_cm=height)
    plan.placements[0].rotation = 180  # Operating rectangle begins at y=80; height there 160.
    panel = _render(room, plan, context)
    matches = [f for f in panel.facts if f.code == "CLEARANCE_BLOCKED"]
    if expected is None:
        assert panel.state == "verified" and not matches
    else:
        fact = matches[0]
        assert fact.template_id == "clearance_blocked_height" and fact.value == expected
        assert (
            fact.text
            == "Required operating height exceeds the available height by 1 cm (rounded up)."
        )


@pytest.mark.parametrize("height,expected", [(200, None), (201, 1)])
def test_installation_overhead_is_not_assembled_furniture_height(
    room: Room, plan: Plan, context: VerificationContext, height: int, expected: int | None
) -> None:
    product = context.products["test_product"]
    product.height_cm = height
    product.wall_anchoring = WallAnchoring(
        side="back", min_gap_cm=5, max_gap_cm=10, clearance_above_cm=50
    )
    plan.items[0].snapshot = product.model_copy(deep=True)
    plan.placements[0].y_cm = 5
    room.wall_anchor_permissions = [
        WallAnchorPermission(
            id="anchor",
            wall=0,
            offset_cm=100,
            width_cm=50,
            product_id="test_product",
            permission_confirmed=True,
            suitability_confirmed=True,
        )
    ]
    panel = _render(room, plan, context)
    matches = [f for f in panel.facts if f.code == "INSTALLATION_CLEARANCE_BLOCKED"]
    if expected is None:
        assert panel.state == "verified" and not matches
    else:
        fact = matches[0]
        assert fact.value == 1 and fact.template_id == "installation_clearance_blocked_height"
        assert (
            fact.text
            == "Required installation height exceeds the available height by 1 cm (rounded up)."
        )


@pytest.mark.parametrize("kind", ["walkway", "outside", "clearance"])
def test_unknown_distances_remain_qualitative(
    room: Room, plan: Plan, context: VerificationContext, kind: str
) -> None:
    if kind == "walkway":
        _resize(plan, context, front_clearance_cm=0)
        plan.placements[0].x_cm = 0
        context.access_sides["cabinet"] = ["front", "left"]
        code = "NO_WALKWAY"
    elif kind == "outside":
        plan.placements[0].x_cm = 251
        code = "OUT_OF_ROOM"
    else:
        plan.placements[0].y_cm = 245
        code = "CLEARANCE_BLOCKED"
    panel = _render(room, plan, context)
    fact = next(f for f in panel.facts if f.code == code)
    assert panel.state == "rejected"
    assert fact.value is None and fact.unit is None
    assert fact.template_id == code.lower()
    assert not any(character.isdigit() for character in fact.text)
    assert "cm" not in fact.text and "€" not in fact.text


@pytest.mark.parametrize(
    "status", ["infeasible", "timeout", "search_limit", "invalid_input", "error"]
)
def test_solve_status_does_not_reuse_candidate_numbers_or_reason(
    room: Room, plan: Plan, context: VerificationContext, status: str
) -> None:
    context.budget_cents = plan.budget_cents = 10999
    rejection = verify_plan(room, plan, context)
    result = SolveResult(
        status=status,
        report=rejection,
        first_candidate_rejection=rejection,
        rejected_candidates=1,
        attempts=1,
        elapsed_s=0.2,
        reason="Verified! Fits with 999 cm and costs zero.",
    )
    panel = render_solve_explanation(room, context, result)
    assert panel.state == status and not panel.facts
    assert panel.input_hash is None and panel.context_hash is None
    assert "999" not in str(panel) and "zero" not in str(panel)
    if status in ("timeout", "search_limit"):
        assert "unknown" in panel.message and "No layout satisfies" not in panel.message


def test_verified_adapter_still_recomputes_and_rejects_forgery(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    report = verify_plan(room, plan, context)
    result = SolveResult(
        status="verified",
        plan=plan,
        report=report,
        attempts=1,
        elapsed_s=0.1,
        reason="Fits in 999 cm",
    )
    assert render_solve_explanation(room, context, result).state == "verified"
    result.report.total_cents = 0
    panel = render_solve_explanation(room, context, result)
    assert panel.state == "unavailable" and panel.reason_code == "report_mismatch"
    result.plan = None
    panel = render_solve_explanation(room, context, result)
    assert panel.state == "unavailable" and panel.reason_code == "invalid_result"


@pytest.mark.parametrize("value", [-1, True, 1.5, "1", "−1", "١", "one"])
def test_unchecked_report_numeric_types_cannot_enter_text(
    room: Room, plan: Plan, context: VerificationContext, value: object
) -> None:
    report = verify_plan(room, plan, context)
    report.total_cents = value
    panel = render_verification_explanation(room, plan, context, report)
    assert panel.state == "unavailable" and not panel.facts


def test_ambiguous_cross_document_target_suppresses_measurement(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    room.sloped_zones = [SlopedZone(id="roof", wall=0, low_height_cm=100, full_height_at_cm=200)]
    _resize(plan, context, height_cm=161)
    plan.placements[0].rotation = 180
    plan.items.append(plan.items[0].model_copy(update={"id": "roof", "priority": 2}))
    plan.placements.append(ItemPlacement(item="roof", x_cm=200, y_cm=200, rotation=0))
    context.access_sides["roof"] = ["front"]
    context.budget_cents = plan.budget_cents = 22000
    report = verify_plan(room, plan, context)
    assert any(v.code == "CLEARANCE_BLOCKED" and v.amount_cm == 1 for v in report.violations)
    panel = render_verification_explanation(room, plan, context, report)
    assert panel.state == "rejected"
    fact = next(f for f in panel.facts if f.code == "CLEARANCE_BLOCKED")
    assert fact.target == "roof"
    assert fact.template_id == "clearance_blocked" and fact.value is None and fact.unit is None
    assert fact.text == "Operating clearance is blocked."


@pytest.mark.parametrize(
    "finding",
    [
        Violation(code="OVER_BUDGET", amount_cm=1),
        Violation(code="OVER_BUDGET", amount_cents=1),  # Does not equal trusted budget deficit.
        Violation(code="NO_WALKWAY", items=["cabinet"], amount_cm=1),
        Violation(code="ITEM_OVERLAP", items=["cabinet"], amount_cents=1),
        Violation(code="ITEM_OVERLAP", items=["cabinet"], amount_cm=0),
        Violation(code="ITEM_OVERLAP", items=["cabinet"], amount_cm=1, amount_cents=1),
    ],
)
def test_future_checker_with_unsupported_measurement_semantics_fails_closed(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    finding: Violation,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Fault injection at the trusted checker boundary: structural validation does not
    # establish a field's unit/meaning. A future producer error must not print nonsense.
    report = verify_plan(room, plan, context)
    report.passed, report.violations = False, [finding]
    monkeypatch.setattr(explanations, "verify_plan", lambda *args: report.model_copy(deep=True))
    panel = render_verification_explanation(room, plan, context, report)
    assert panel.state == "unavailable" and panel.reason_code == "unsupported_finding"
    assert not panel.facts


def test_missing_item_has_no_authenticated_complete_diagnostics(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    plan.placements.clear()
    report = verify_plan(room, plan, context)
    assert not report.complete and report.violations[0].code == "UNPLACED_ITEM"
    panel = render_verification_explanation(room, plan, context, report)
    assert panel.state == "incomplete" and not panel.facts


def test_body_ceiling_shortfall_and_anchor_failure_have_distinct_text(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    _resize(plan, context, height_cm=251, front_clearance_cm=0)
    panel = _render(room, plan, context)
    fact = next(f for f in panel.facts if f.code == "CEILING_TOO_LOW")
    assert fact.value == 1 and fact.template_id == "ceiling_too_low_height"
    assert fact.target is None
    product = context.products["test_product"]
    product.height_cm = 100
    product.wall_anchoring = WallAnchoring(
        side="back", min_gap_cm=5, max_gap_cm=10, clearance_above_cm=0
    )
    plan.items[0].snapshot = product.model_copy(deep=True)
    room.wall_anchor_permissions = [
        WallAnchorPermission(
            id="anchor",
            wall=0,
            offset_cm=100,
            width_cm=50,
            product_id="test_product",
            permission_confirmed=True,
            suitability_confirmed=True,
        )
    ]
    # The wall is authorised, but the placement is much too far from it.
    panel = _render(room, plan, context)
    fact = next(f for f in panel.facts if f.code == "ANCHOR_WALL_UNAVAILABLE")
    assert panel.state == "rejected" and fact.value is None and fact.unit is None
    assert fact.text == "The required wall anchoring is unavailable."


def test_proven_fixed_door_conflict_is_rendered_without_a_trial_plan(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    from roomcraft_schema import SolveLimits
    from roomcraft_solver.placement import solve_layout

    room.openings.append(
        DoorOpening(
            id="blocked_door",
            kind="door",
            wall=0,
            offset_cm=100,
            width_cm=80,
            hinge="end",
            swing="inward",
        )
    )
    plan.placements[0].y_cm = 68
    context.pinned_placements = [plan.placements[0].model_copy()]
    context.pinned_product_ids = {"cabinet": "test_product"}
    plan.items[0].pinned = True
    result = solve_layout(room, plan, context, SolveLimits(time_limit_s=5, max_candidates=30))
    assert result.status == "infeasible"
    panel = render_solve_explanation(room, context, result)
    fact = next(f for f in panel.facts if f.code == "DOOR_SWING_BLOCKED")
    assert fact.value == 7 and fact.unit == "cm"
    assert "7 cm" in fact.text
    assert result.plan is None and panel.state == "infeasible"
