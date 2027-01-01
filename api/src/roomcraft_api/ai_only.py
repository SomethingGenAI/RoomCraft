"""AI-only comparison pipeline (ROO-37): the model chooses AND places the furniture, in one shot.

This is the LLM-only baseline of the proposal (K1, K4), not the product. It shares the request,
catalogue search, model, limits, spend ledger and checker with ``plan_room``. It differs in:

- No solver. The prompt states the rules the solver enforces and its default layout preferences,
  and each product comes with its use space, access sides and wall fixing.
- One ``propose_plan`` call, final even when code refuses it. Nothing is repaired afterwards.
  RoomCraft's agent may correct a refused tool call and has up to three revision rounds.

A layout that fails the checks is returned as ``unverified_plan``, never as ``plan``. A proposal
code cannot turn into a plan (an invented product, a missing must-have) is ``selection_rejected``:
also a failure, but with nothing to draw. Count the two separately.
"""

from __future__ import annotations

import time
from typing import Annotated, Literal

from pydantic import Field

from roomcraft_schema import ItemPlacement, Plan, Verification, can_show_plan
from roomcraft_schema.catalogue import CatalogueValidation, ProductAssessment
from roomcraft_solver.checker import verify_plan
from roomcraft_solver.costing import quote_delivery

from .agent_loop import run_agent_round
from .agent_selection import selection_from_agent
from .agent_tools import (
    TOOL_DESCRIPTIONS,
    CatalogSearch,
    ProposeSelectionArgs,
    SearchCatalogArgs,
    SelectedItem,
    ToolDispatcher,
    TurnState,
    TurnStateError,
    _Args,
    _inline_refs,
    _product_id,
    _rejected,
)
from .config import Settings
from .llm_client import LLMSpendLimitError
from .llm_messages import GenerationConfig, ToolSpec
from .llm_tasks import TextGenerator, format_eur
from .orchestrator import (
    _LLM_ERRORS,
    PlanningInputs,
    PlanningOutcome,
    _requirements,
    build_context,
)
from .prompts import load_prompt

PROMPT_VERSION = 2  # ai_only_plan.v<N>.md


_Rotation = Annotated[
    Literal[0, 90, 180, 270],
    Field(description="Direction the front faces: 0 down, 90 left, 180 up, 270 right."),
]
_X = Annotated[int, Field(ge=0, description="Left edge of the footprint after rotation.")]
_Y = Annotated[int, Field(ge=0, description="Top edge of the footprint after rotation.")]


# Field order is the order the model writes: item, then rotation, which sets the footprint that
# the position depends on.
class PlacedProduct(_Args):
    product_id: str = _product_id("A product_id returned by search_catalog or already selected.")
    rotation: _Rotation
    x_cm: _X
    y_cm: _Y


class PlacedOwnedItem(_Args):
    item_id: str = _product_id("The id of an owned item with mode place_anywhere.")
    rotation: _Rotation
    x_cm: _X
    y_cm: _Y


class ProposePlanArgs(_Args):
    products: list[PlacedProduct] = Field(
        min_length=1, max_length=30, description="Every catalogue product, most important first."
    )
    owned_items: list[PlacedOwnedItem] = Field(
        default_factory=list, max_length=30, description="Owned items with mode place_anywhere."
    )


_TOOLS: dict[str, type[_Args]] = {
    "search_catalog": SearchCatalogArgs,
    "propose_plan": ProposePlanArgs,
}
_DESCRIPTIONS = {
    "search_catalog": TOOL_DESCRIPTIONS["search_catalog"]
    + " Also returns the use space, access sides and wall fixing needed to place a product.",
    "propose_plan": "Submit the complete plan: all products and their exact positions. This call "
    "is final; the plan is checked exactly as submitted.",
}


def placement_facts(assessment: ProductAssessment) -> dict[str, object]:
    """What the solver knows about placing a product beyond its size.

    Only facts that differ from the defaults stated in the prompt are sent. Every search hit
    repeats them, and the request has to stay under the same input limit as RoomCraft's.
    """
    snapshot = assessment.snapshot
    assert snapshot is not None  # eligible assessments always carry one
    facts: dict[str, object] = {}
    if assessment.access_sides != ["front"]:
        facts["access_sides"] = list(assessment.access_sides)
    clearance = {
        "front": snapshot.front_clearance_cm,
        "left": snapshot.left_clearance_cm,
        "back": snapshot.back_clearance_cm,
        "right": snapshot.right_clearance_cm,
    }
    if needed := {side: cm for side, cm in clearance.items() if cm}:
        facts["clearance_cm"] = needed
    if snapshot.wall_anchoring is not None:
        facts["wall_anchoring"] = snapshot.wall_anchoring.model_dump(exclude_none=True)
    return facts


class AiOnlyDispatcher(ToolDispatcher):
    """``search_catalog`` plus one final ``propose_plan``, with the product agent's checks."""

    tool_args = _TOOLS

    def __init__(
        self,
        state: TurnState,
        search: CatalogSearch,
        *,
        validation: CatalogueValidation,
        movable_owned_ids: frozenset[str] = frozenset(),
    ) -> None:
        super().__init__(state, search)
        self._movable_owned_ids = movable_owned_ids
        self._eligible = {a.product_id: a for a in validation.assessments if a.eligible}
        delivery = validation.delivery
        self._delivery_rules = delivery.product_rule_ids if len(delivery.rules) > 1 else {}
        self.placements: list[ItemPlacement] = []
        self.rejection: dict[str, object] | None = None

    def product_facts(self, product_id: str) -> dict[str, object]:
        facts = placement_facts(self._eligible[product_id])
        if rule := self._delivery_rules.get(product_id):
            facts["delivery_rule"] = rule
        return facts

    def selected_products(self) -> list[dict[str, object]]:
        """Products the user already chose; the model never searches for them."""
        products = []
        for key in sorted(self.state.retained_product_ids):
            snapshot = self._eligible[key].snapshot
            assert snapshot is not None  # eligible assessments always carry one
            products.append(
                {
                    "product_id": key,
                    "category": self.state.product_categories[key],
                    "price_cents": snapshot.price_cents,
                    "size_cm": {
                        "width": snapshot.w_cm,
                        "depth": snapshot.d_cm,
                        "height": snapshot.height_cm,
                    },
                    **self.product_facts(key),
                }
            )
        return products

    def _search_catalog(self, args: SearchCatalogArgs) -> dict[str, object]:
        result = super()._search_catalog(args)
        for hit in result.get("results", []):  # type: ignore[attr-defined]
            # The link and variant number do not help the model choose or place. Leaving them out
            # makes room for the placement facts under the input limit both pipelines share.
            hit.pop("product_url", None)
            hit.pop("variant_id", None)
            hit.update(self.product_facts(hit["product_id"]))
        return result

    def _propose_plan(self, args: ProposePlanArgs) -> dict[str, object]:
        # The list order is the priority; it only decides which product covers a must-have.
        result = self._propose_selection(
            ProposeSelectionArgs(
                items=[
                    SelectedItem(product_id=p.product_id, priority=rank)
                    for rank, p in enumerate(args.products, start=1)
                ]
            )
        )
        placed = [p.item_id for p in args.owned_items]
        if result["status"] != "rejected" and (
            len(set(placed)) != len(placed) or not set(placed) <= self._movable_owned_ids
        ):
            result = _rejected("propose_plan", "invalid_owned_items", ids=sorted(set(placed)))
        if result["status"] == "rejected":
            self.rejection = {**result, "tool": "propose_plan"}
            return self.rejection
        self.state.preferences = []  # the model places items itself; there is nothing to prefer
        self.placements = [
            ItemPlacement(item=item, x_cm=p.x_cm, y_cm=p.y_cm, rotation=p.rotation)
            for item, p in [
                *((p.product_id, p) for p in args.products),
                *((p.item_id, p) for p in args.owned_items),
            ]
        ]
        return {"status": "received", "tool": "propose_plan"}


def _room(inputs: PlanningInputs) -> dict[str, object]:
    """The complete measured room. Owned items carry the access sides the user confirmed."""
    room = inputs.room.model_dump(
        mode="json",
        exclude_none=True,
        include={
            "outline": True,
            "ceiling_height_cm": True,
            "openings": True,
            "obstacles": {"__all__": {"id", "kind", "x_cm", "y_cm", "w_cm", "d_cm", "height_cm"}},
            "sloped_zones": True,
            "keep_free_zones": True,
        },
    )
    room["entrance_id"] = inputs.entrance_id
    room["owned_items"] = [
        {
            **item.model_dump(mode="json", exclude_none=True),
            "access_sides": inputs.owned_access_sides.get(item.id),
            "category": inputs.owned_item_categories.get(item.id),
        }
        for item in inputs.room.owned_items
        if item.mode != "replace"
    ]
    return room


def _policy(inputs: PlanningInputs) -> dict[str, object]:
    policy = inputs.policy
    return {
        "radiator_clearance_cm": policy.radiator_clearance_cm,
        "window_clearance_cm": policy.window_clearance_cm,
        "standing_headroom_cm": policy.standing_headroom_cm,
        "require_walkway": policy.require_walkway,
        "walkway_width_cm": policy.walkway_width_cm,
    }


def _unsupported_delivery(validation: CatalogueValidation) -> bool:
    """Tariffs the prompt cannot state. Stop before a paid call instead of hiding the rule."""
    return validation.delivery.fulfilment_mode != "self_transport" and any(
        rule.exact_basket is not None
        or rule.product_surcharges
        or (rule.subtotal_basis == "reference" and not rule.regular_price_only)
        for rule in validation.delivery.rules.values()
    )


def _delivery(validation: CatalogueValidation) -> dict[str, object]:
    delivery = validation.delivery
    if delivery.fulfilment_mode == "self_transport":
        return {"mode": "self_transport"}
    fields = {"id", "mode", "fee_cents", "free_at_subtotal_cents", "subtotal_bands"}
    return {
        "mode": "delivery",
        "rules": [
            {
                **rule.model_dump(mode="json", include=fields, exclude_none=True),
                "destination_surcharge_cents": rule.postal_code_surcharges.get(
                    delivery.postal_code, 0
                ),
            }
            for rule in delivery.rules.values()
        ],
    }


def plan_room_ai_only(
    client: TextGenerator,
    dispatcher: AiOnlyDispatcher,
    inputs: PlanningInputs,
    *,
    settings: Settings,
    deadline: float | None,
) -> PlanningOutcome:
    """One model round, then the independent checker. ``run_planning`` handles the rest."""
    started = time.monotonic()
    if _unsupported_delivery(inputs.validation):
        return PlanningOutcome("invalid_input", "ai_only_delivery_rule_unsupported")
    prompt = load_prompt("ai_only_plan", PROMPT_VERSION)
    system = prompt.render(
        room=_room(inputs),
        requirements=_requirements(dispatcher.state, inputs.catalogue),
        selected_products=dispatcher.selected_products(),
        budget=format_eur(inputs.original.budget_cents),
        delivery=_delivery(inputs.validation),
        policy=_policy(inputs),
        user_wish=inputs.user_wish,
    )
    config = GenerationConfig(
        system=system,
        tools=tuple(
            ToolSpec(name, _DESCRIPTIONS[name], _inline_refs(model.model_json_schema()))
            for name, model in _TOOLS.items()
        ),
        force_tools=tuple(_TOOLS),
    )
    try:
        round_ = run_agent_round(
            client,
            dispatcher,
            system,
            prompt_id=prompt.id,
            settings=settings,
            deadline=deadline,
            config=config,
            final_tool="propose_plan",
        )
    except LLMSpendLimitError:
        return PlanningOutcome("spend_limit", "PLAN_API_SPEND_LIMIT")
    except _LLM_ERRORS as exc:
        return PlanningOutcome("agent_unavailable", type(exc).__name__)

    def done(status: str, reason: str, **values: object) -> PlanningOutcome:
        return PlanningOutcome(
            status,  # type: ignore[arg-type]
            reason,
            agent_rounds=[round_],
            elapsed_s=time.monotonic() - started,
            **values,  # type: ignore[arg-type]
        )

    if dispatcher.rejection is not None:
        reason = str(dispatcher.rejection["reason"])
        return done("selection_rejected", reason, rejection=dispatcher.rejection)
    if round_.stop_reason == "proposal_rejected":  # malformed arguments, e.g. a negative position
        return done("selection_rejected", round_.rejections[-1])
    if not round_.complete:
        return done("agent_incomplete", round_.stop_reason)

    try:
        plan = selection_from_agent(
            dispatcher.state, inputs.original, inputs.catalogue, inputs.validation
        )
        fixed = [
            ItemPlacement(item=item.id, **item.placement.model_dump())
            for item in inputs.room.owned_items
            if item.mode == "fixed" and item.placement is not None
        ]
        fixed_ids = {p.item for p in fixed}
        plan.placements = fixed + [p for p in dispatcher.placements if p.item not in fixed_ids]
        context = build_context(inputs, plan)
        try:
            plan.delivery = quote_delivery(plan, context)
        except ValueError:
            return done("selection_rejected", "delivery_quote_failed")
        plan = Plan.model_validate(plan.model_dump())
    except TurnStateError:
        raise  # a conflict in the user's input; run_planning reports it
    except ValueError as exc:
        return done("selection_rejected", str(exc))

    report = verify_plan(inputs.room, plan, context)
    if report.total_cents is not None and not report.input_issues:
        plan.verification = Verification(
            passed=report.passed,
            checker_version=report.checker_version,
            checked_at=report.checked_at,
            input_hash=report.input_hash,
            context_hash=report.context_hash,
            total_cents=report.total_cents,
            violations=report.violations,
        )
    if report.passed and can_show_plan(plan, inputs.room, context):
        return done("verified", "all checks passed", plan=plan, report=report, context=context)
    failed = [*report.input_issues, *report.violations]
    reason = failed[0].code if failed else "check_incomplete"
    return done("not_verified", reason, unverified_plan=plan, report=report, context=context)
