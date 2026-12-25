"""Numeric engine input preparation from reviewed catalogue data; no solving/scoring."""

from __future__ import annotations

from roomcraft_api.catalogue import catalogue_snapshot_id
from roomcraft_schema import CatalogueItem, Plan, Room, VerificationContext
from roomcraft_schema.catalogue import CatalogueFile, CatalogueValidation
from roomcraft_schema.checking import CheckPolicy
from roomcraft_schema.commerce import DeliverySummary

from .synthetic_scenarios import BUDGETS, PreparedRoom

POLICY = CheckPolicy(
    id="beta_60cm_200cm_v1",
    walkway_width_cm=60,
    standing_headroom_cm=200,
    window_clearance_cm=60,
    radiator_clearance_cm=10,
    allowed_rotations=[0, 90, 180, 270],
)


def prepare_requests(
    record: PreparedRoom, catalogue: CatalogueFile, assessed: CatalogueValidation
) -> dict:
    """Build actual trusted numeric inputs without solving, checking fit or calling models."""
    if catalogue_snapshot_id(catalogue) != assessed.snapshot_id:
        raise ValueError("catalogue metadata must match the exact validated snapshot")
    products = {a.product_id: a.snapshot for a in assessed.assessments if a.eligible}
    access = {a.product_id: a.access_sides for a in assessed.assessments if a.eligible}
    metadata = {product.id: product for product in catalogue.products}
    # Fixed category/priority policy; no success-dependent retries or invented product facts.
    categories = (
        ("bed", "must_have"),
        ("desk", "must_have"),
        ("chair", "must_have"),
        ("storage_trolley", "optional"),
    )
    chosen = []
    for category, role in categories:
        candidates = sorted(
            (key for key in products if metadata[key].category == category),
            key=lambda key: (products[key].price_cents, key),
        )
        if not candidates:
            if role == "must_have":
                raise ValueError(f"no currently eligible trusted {category} product")
            continue
        chosen.append((candidates[0], role))
    requests = []
    for budget in BUDGETS:
        items = [
            CatalogueItem(
                id=f"selection_{i}",
                source="catalogue",
                product_id=key,
                snapshot=products[key],
                role=role,
                priority=i + 1,
                pinned=record.recipe.pinned and i == 1,
            )
            for i, (key, role) in enumerate(chosen)
        ]
        owned = [{"id": "owned_selection", "source": "owned", "owned_item_id": "coverage_owned"}]
        plan = Plan(
            schema_version="1.0",
            id=f"eval_{record.source.source_id.split('_')[0]}_{budget}",
            room_id=record.room.id,
            room_revision=record.room.revision,
            catalogue_snapshot=assessed.snapshot_id,
            budget_cents=budget,
            items=[*items, *(owned if record.recipe.owned else [])],
            delivery=DeliverySummary(
                postal_code="80331",
                orders=[],
                fulfilment_mode="self_transport",
                product_subtotal_cents=sum(i.snapshot.price_cents for i in items),
            ),
        )
        pin = [{"item": "selection_1", "x_cm": 100, "y_cm": 120, "rotation": 0}]
        sides = {item.id: access[item.product_id] for item in items}
        if record.recipe.owned:
            sides["owned_selection"] = ["front"]
        context = VerificationContext(
            policy=POLICY,
            budget_cents=budget,
            catalogue_snapshot=assessed.snapshot_id,
            products={item.product_id: item.snapshot for item in items},
            delivery=assessed.delivery,
            required_item_ids=[item.id for item in items if item.role == "must_have"]
            + (["owned_selection"] if record.recipe.owned else []),
            access_sides=sides,
            entrance_id="entry",
            pinned_placements=pin if record.recipe.pinned else [],
            pinned_product_ids={"selection_1": items[1].product_id} if record.recipe.pinned else {},
        )
        requests.append(
            {
                "budget_cents": budget,
                "selection": plan.model_dump(mode="json"),
                "context": context.model_dump(mode="json"),
                "acceptable_outcomes": None,
            }
        )
    return {"version": "engine-room-expectations-1", "requests": requests}


def validate_request_contexts(room: Room, expected: dict) -> None:
    """Structural identity/authority QA, not fit, affordability or outcome evaluation."""
    if (
        set(expected) != {"version", "requests"}
        or expected["version"] != "engine-room-expectations-1"
    ):
        raise ValueError("use the existing engine expectation contract")
    requests = expected["requests"]
    if not isinstance(requests, list) or len(requests) != 3:
        raise ValueError("three executable budget requests are required")
    budgets = []
    for request in requests:
        selection = Plan.model_validate(request["selection"])
        context = VerificationContext.model_validate(request["context"])
        budget = request["budget_cents"]
        budgets.append(budget)
        if budget != selection.budget_cents or budget != context.budget_cents:
            raise ValueError("request budgets must agree with both trusted inputs")
        if selection.room_id != room.id or selection.room_revision != room.revision:
            raise ValueError("selection must bind the exact room revision")
        if selection.catalogue_snapshot != context.catalogue_snapshot:
            raise ValueError("selection must bind the trusted catalogue snapshot")
        if selection.placements or selection.verification is not None:
            raise ValueError("initial inputs cannot contain solved placements or verification")
        if request.get("acceptable_outcomes") is not None:
            raise ValueError("unknown feasibility cannot be invented during preparation")
        catalogue_items = [item for item in selection.items if item.source == "catalogue"]
        for item in catalogue_items:
            if context.products.get(item.product_id) != item.snapshot:
                raise ValueError("selected facts must match trusted product snapshots")
        protected = {item.id for item in catalogue_items if item.role == "must_have"}
        protected |= {item.id for item in selection.items if item.source == "owned"}
        if not protected.issubset(context.required_item_ids):
            raise ValueError("trusted requirements cannot omit must-haves or owned pieces")
        item_ids = {item.id for item in selection.items}
        if set(context.access_sides) != item_ids:
            raise ValueError("every selected/owned item needs trusted access sides")
        pinned = {item.id for item in catalogue_items if item.pinned}
        if pinned != set(context.pinned_product_ids):
            raise ValueError("pins must retain original product IDs and placements")
        if any(
            context.pinned_product_ids[item.id] != item.product_id
            for item in catalogue_items
            if item.pinned
        ):
            raise ValueError("pinned product identity must match the original selection")
        if context.entrance_id not in {o.id for o in room.openings if o.kind == "door"}:
            raise ValueError("trusted entrance must reference an actual room door")
    if sorted(budgets) != list(BUDGETS):
        raise ValueError("budget set must remain the fixed 250/500/900 EUR")
