"""Actual catalogue/resolver/recovery integration over authored basket observations."""

import pytest
from catalogue_fixtures import NOW, approve_record
from catalogue_scenario import make_scenario
from test_catalogue_quotes import _catalogue, _quote

from roomcraft_api.catalogue import validate_catalogue
from roomcraft_api.catalogue_quotes import resolve_delivery
from roomcraft_schema import OwnedItem, OwnedRef, Placement, Plan, RecoveryFeedback
from roomcraft_schema.catalogue import CatalogueFile
from roomcraft_schema.commerce import DeliveryContext
from roomcraft_solver.checker import report_is_current, verify_plan
from roomcraft_solver.recovery import solve_with_recovery


def _residual_catalogue() -> CatalogueFile:
    catalogue = _catalogue()
    catalogue.delivery_rules.append(_quote(catalogue, "a", [("test_product", 1, 4999)]))
    catalogue.products[0].delivery_rule_ids.append("a")
    approve_record(catalogue.products[0])
    return catalogue


@pytest.mark.parametrize("owned", [False, True])
def test_separately_quoted_optional_removal_resolves_and_rechecks(owned: bool) -> None:
    scenario = make_scenario(_residual_catalogue())
    source, context = scenario.source, scenario.context
    context.budget_cents = source.budget_cents = 10000
    source.items[1].pinned = False
    context.pinned_product_ids, context.pinned_placements = {}, []
    if owned:
        scenario.room.owned_items.append(
            OwnedItem(
                id="owned",
                label="authored owned furniture",
                w_cm=20,
                d_cm=20,
                height_cm=20,
                mode="fixed",
                placement=Placement(x_cm=200, y_cm=0, rotation=0),
            )
        )
        source.items.append(OwnedRef(id="owned", source="owned", owned_item_id="owned"))
        context.access_sides["owned"] = ["front"]
    before = source.model_dump_json(), context.model_dump_json(), scenario.room.model_dump_json()
    # Reproduce the previous static-context limitation: valid residual quote is not selected.
    legacy = solve_with_recovery(scenario.room, source, context, scenario.limits)
    assert legacy.status == "stopped"
    assert [a.result.status for a in legacy.attempts] == ["infeasible", "invalid_input"]
    checked = validate_catalogue(scenario.catalogue, postal_code="80331", as_of=NOW)
    calls = []

    def resolve(candidate: Plan, remaining_time_s: float) -> DeliveryContext:
        calls.append(([i.id for i in candidate.items], remaining_time_s))
        return resolve_delivery(candidate, checked)

    def forbidden(*_: object) -> Plan:
        pytest.fail("deterministic removal must precede any substitution")

    result = solve_with_recovery(
        scenario.room,
        source,
        context,
        scenario.limits,
        substitute=forbidden,
        delivery_resolver=resolve,
    )
    assert result.status == "verified"
    assert [a.resolved_by for a in result.attempts] == ["initial", "rule"]
    assert result.attempts[1].removed_item_id == "kept"
    assert result.attempts[0].result.report.total_cents == 10998
    final = result.attempts[-1].result
    assert final.report.total_cents == 5999
    assert len(calls) == 2 and 0 < calls[1][1] <= calls[0][1] <= scenario.limits.time_limit_s
    assert {i.id for i in final.plan.items} == ({"target", "owned"} if owned else {"target"})
    # Release reconstructs authority from current catalogue facts for the final basket.
    current = validate_catalogue(scenario.catalogue, postal_code="80331", as_of=NOW)
    final_context = context.model_copy(deep=True)
    final_context.delivery = resolve_delivery(final.plan, current)
    assert verify_plan(scenario.room, final.plan, final_context).passed
    assert report_is_current(final.report, scenario.room, final.plan, final_context)
    assert not report_is_current(final.report, scenario.room, final.plan, context)
    assert before == (
        source.model_dump_json(),
        context.model_dump_json(),
        scenario.room.model_dump_json(),
    )


def test_unquoted_removal_stops_without_substitution_or_plan() -> None:
    scenario = make_scenario(_catalogue())
    scenario.source.items[1].pinned = False
    scenario.context.pinned_placements, scenario.context.pinned_product_ids = [], {}
    scenario.context.budget_cents = scenario.source.budget_cents = 10000
    checked = validate_catalogue(scenario.catalogue, postal_code="80331", as_of=NOW)

    def forbidden(*_: object) -> Plan:
        pytest.fail("unknown quotation must stop recovery")

    result = solve_with_recovery(
        scenario.room,
        scenario.source,
        scenario.context,
        scenario.limits,
        substitute=forbidden,
        delivery_resolver=lambda plan, _: resolve_delivery(plan, checked),
    )
    assert result.status == "stopped"
    assert [a.resolved_by for a in result.attempts] == ["initial", "rule"]
    assert result.attempts[-1].result.status == "invalid_input"
    assert "no valid quotation" in result.feedback.reason
    assert all(attempt.result.plan is None for attempt in result.attempts)


@pytest.mark.parametrize("shipping,expected", [(1200, "verified"), (2500, "needs_substitution")])
def test_substitution_requotes_and_cannot_hide_higher_shipping(
    shipping: int, expected: str
) -> None:
    catalogue = _catalogue()
    catalogue.delivery_rules[1].rule.fee_cents = shipping
    approve_record(catalogue.delivery_rules[1])
    scenario = make_scenario(catalogue)
    scenario.context.budget_cents = scenario.source.budget_cents = 10300
    original = scenario.source.model_dump_json(), scenario.context.model_dump_json()
    checked = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)

    def substitute(candidate: Plan, feedback: RecoveryFeedback) -> Plan | None:
        assert feedback.protected_item_ids == ["kept", "target"]
        if candidate.items[0].product_id == "cheap":
            return None
        candidate.items[0].product_id = "cheap"
        candidate.items[0].snapshot = scenario.context.products["cheap"].model_copy(deep=True)
        return candidate

    result = solve_with_recovery(
        scenario.room,
        scenario.source,
        scenario.context,
        scenario.limits,
        substitute=substitute,
        delivery_resolver=lambda plan, _: resolve_delivery(plan, checked),
    )
    assert result.status == expected
    assert [a.resolved_by for a in result.attempts] == ["initial", "agent"]
    last = result.attempts[-1].result
    assert last.report.total_cents == 8998 + shipping
    if expected == "verified":
        final_context = scenario.context.model_copy(deep=True)
        final_context.delivery = resolve_delivery(last.plan, checked)
        assert verify_plan(scenario.room, last.plan, final_context).passed
        assert report_is_current(last.report, scenario.room, last.plan, final_context)
        assert not report_is_current(last.report, scenario.room, last.plan, scenario.context)
        kept = next(p for p in last.plan.placements if p.item == "kept")
        assert kept == scenario.context.pinned_placements[0]
    else:
        assert last.plan is None and last.status == "infeasible"
        assert "OVER_BUDGET" in {v.code for v in last.report.violations}
    assert original == (scenario.source.model_dump_json(), scenario.context.model_dump_json())


@pytest.mark.parametrize("protection", ["pinned", "must_have", "required"])
def test_reviewed_residual_quote_cannot_authorize_protected_removal(protection: str) -> None:
    scenario = make_scenario(_residual_catalogue())
    scenario.context.budget_cents = scenario.source.budget_cents = 10000
    if protection != "pinned":
        scenario.source.items[1].pinned = False
        scenario.context.pinned_product_ids, scenario.context.pinned_placements = {}, []
        scenario.context.required_item_ids.append("kept")
        if protection == "must_have":
            scenario.source.items[1].role = "must_have"
    checked = validate_catalogue(scenario.catalogue, postal_code="80331", as_of=NOW)
    result = solve_with_recovery(
        scenario.room,
        scenario.source,
        scenario.context,
        scenario.limits,
        delivery_resolver=lambda plan, _: resolve_delivery(plan, checked),
    )
    assert result.status == "needs_substitution"
    assert len(result.attempts) == 1 and result.feedback.removable_item_ids == []
    assert result.feedback.protected_item_ids == ["kept", "target"]
