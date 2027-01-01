"""Planning request/response contract for ``POST /api/plans`` (ROO-94).

The browser sends the measured room, the wish profile from ``POST /api/intake/messages``, the
user's own wishes, budget and destination. The backend validates the catalogue, runs the
agent, solver and independent checker, and answers with a status. Only ``status == "verified"``
carries a plan; every other status explains why no plan was released. The one exception is the
``ai_only`` comparison pipeline (ROO-37): its failed layouts come back as ``unverified_plan``.

The check policy (including clearances) is not part of the request: the server sets it.
Prices, sizes and every number in the response come from validated catalogue data and the
verification result, never from the model.
"""

from __future__ import annotations

from datetime import date
from typing import Annotated, Literal

from pydantic import Field, HttpUrl, StrictInt, model_validator

from .catalogue import BedAccessProfile
from .checking import AccessSide
from .commerce import FulfilmentMode
from .common import Cents, Id, StrictModel
from .intake import Style, WishProfile, WishText
from .plan import ItemPlacement, OwnedRef, Plan
from .recommendations import ProductFeedback
from .room import Room

PlanStatus = Literal[
    "verified",  # released: every check passed for this exact room, selection and context
    "agent_incomplete",  # the agent did not finish a proposal within its step or time limit
    "user_action_required",  # e.g. pin + Pass on one product, or an unsupported must-have
    "agent_unavailable",  # a Gemini model (agent or style search) failed: outcome unknown
    "spend_limit",  # the request's API spend allowance is used up
    "selection_rejected",  # code rejected the agent's proposal (e.g. unmet must-have)
    "invalid_input",  # the request is inconsistent (e.g. owned furniture without access sides)
    "not_verified",  # no verified layout (infeasible, over budget, time or search limit)
    "release_check_failed",  # the solver said verified but the independent re-check did not
]

# roomcraft: the agent chooses products, the solver places them, failed checks are revised.
# ai_only: the evaluation baseline (ROO-37). The model also sets the positions, in one shot.
PlanPipeline = Literal["roomcraft", "ai_only"]


class PlanDestination(StrictModel):
    """Where the products go. Decides delivery fees and which products are eligible."""

    postal_code: str = Field(pattern=r"^[0-9]{5}$", description="German postal code.")
    fulfilment_mode: FulfilmentMode = "delivery"
    pickup_store_id: Id | None = Field(
        default=None, description="Required for self_transport (store pickup)."
    )
    bed_access_profile: BedAccessProfile = "catalogue_default"

    @model_validator(mode="after")
    def _store_for_pickup(self) -> PlanDestination:
        if (self.fulfilment_mode == "self_transport") != (self.pickup_store_id is not None):
            raise ValueError("pickup_store_id is required for self_transport and only then")
        return self


class OwnedItemInfo(StrictModel):
    """What the user confirmed about a piece of owned furniture the room keeps."""

    category: Id = Field(description="Confirmed catalogue category, e.g. 'bed'.")
    access_sides: list[AccessSide] = Field(
        min_length=1, description="Sides the user needs to reach, e.g. ['front']."
    )


class PreviousPlan(StrictModel):
    """An edit: the last verified plan the browser holds, and what the user wants changed.

    Nothing here is trusted. The server takes products, prices and sizes from the current
    catalogue by ID, keeps only the pinned items' positions as solver constraints, and verifies
    the new plan from scratch. A changed or forged plan can only fail verification.
    """

    plan: Plan
    pinned_item_ids: list[Id] = Field(
        default_factory=list, max_length=50, description="Plan items whose position stays."
    )
    change_request: WishText | None = Field(
        default=None, description="The user's edit, e.g. 'a cheaper desk'."
    )

    @model_validator(mode="after")
    def _pins_are_placed_products(self) -> PreviousPlan:
        products = {i.id for i in self.plan.items if i.source == "catalogue"}
        placed = {p.item for p in self.plan.placements}
        if bad := sorted(set(self.pinned_item_ids) - (products & placed)):
            raise ValueError(f"pinned items must be placed catalogue items of the plan: {bad}")
        return self


class PlanRequest(StrictModel):
    """One planning request. The budget is the user's; the model never sees or changes it."""

    room: Room
    profile: WishProfile = Field(description="The profile returned by the intake endpoint.")
    wishes: list[WishText] = Field(min_length=1, max_length=20)
    style: Style = "no_preference"
    budget_cents: Annotated[StrictInt, Field(gt=0, description="Budget in whole euro cents.")]
    destination: PlanDestination
    entrance_id: Id | None = Field(
        default=None,
        description="Identify the entrance if several doors are drawn. Route checks need a door.",
    )
    feedback: list[ProductFeedback] = Field(
        default_factory=list, max_length=500, description="Like/Pass votes from Picks."
    )
    owned_items: dict[Id, OwnedItemInfo] = Field(
        default_factory=dict, description="Keyed by the room's owned item IDs."
    )
    retained_product_ids: list[Id] = Field(
        default_factory=list,
        max_length=30,
        description="Explicitly selected catalogue products that must stay but may move.",
    )
    previous: PreviousPlan | None = Field(
        default=None, description="Set for an edit; omitted for a first plan."
    )
    pipeline: PlanPipeline = Field(
        default="roomcraft",
        description="ai_only is the comparison without the solver; it makes first plans only.",
    )

    @model_validator(mode="after")
    def _references(self) -> PlanRequest:
        doors = [o.id for o in self.room.openings if o.kind == "door"]
        if self.entrance_id is None and len(doors) > 1:
            raise ValueError("entrance_id is required when the room has multiple doors")
        if self.entrance_id is not None and self.entrance_id not in doors:
            raise ValueError("entrance_id must be a door of the room")
        retained = {o.id for o in self.room.owned_items if o.mode != "replace"}
        if unknown := sorted(set(self.owned_items) - retained):
            raise ValueError(f"owned_items names items the room does not keep: {unknown}")
        if len(set(self.retained_product_ids)) != len(self.retained_product_ids):
            raise ValueError("retained_product_ids must be unique")
        if self.previous is not None and (
            self.previous.plan.room_id != self.room.id
            or self.previous.plan.room_revision != self.room.revision
        ):
            # Pinned positions are only meaningful in the measurements they were verified in.
            raise ValueError("the previous plan belongs to another room or room revision")
        return self


class ShoppingLine(StrictModel):
    """One thing to buy. A plan item sold as several parts (e.g. bed frame, slats, mattress)
    has one line per part; ``item_id`` groups them."""

    item_id: Id
    product_id: Id
    title: str
    product_url: HttpUrl
    quantity: Annotated[StrictInt, Field(ge=1)]
    unit_price_cents: Cents
    price_checked_at: date | None = Field(
        default=None, description="Source price observation for this purchase, not the plan date."
    )


class ManualCatalogueItem(StrictModel):
    """A user's product choice; catalogue facts are loaded by the server."""

    id: Id
    source: Literal["catalogue"]
    product_id: Id
    priority: Annotated[StrictInt, Field(ge=1, le=99)]
    pinned: bool = False


class ManualPlanDraft(StrictModel):
    """Initial manual draft: stable IDs and exact geometry, with no fabricated snapshots."""

    id: Id
    room_id: Id
    room_revision: Annotated[StrictInt, Field(ge=1)]
    items: list[Annotated[ManualCatalogueItem | OwnedRef, Field(discriminator="source")]] = Field(
        max_length=50
    )
    placements: list[ItemPlacement] = Field(default_factory=list, max_length=50)

    @model_validator(mode="after")
    def _references(self) -> ManualPlanDraft:
        ids = [item.id for item in self.items]
        placed = [position.item for position in self.placements]
        if len(set(ids)) != len(ids) or len(set(placed)) != len(placed):
            raise ValueError("manual item IDs and placement IDs must be unique")
        if not set(placed) <= set(ids):
            raise ValueError("manual placements must reference selected items")
        return self


class ManualPlanRequest(StrictModel):
    """Check user-selected products and exact positions without calling a model.

    Candidate product facts, budget, delivery and verification are untrusted and rebuilt.
    Clear candidate.delivery/verification after edits so stale totals cannot fail parsing.
    Previous-plan pins constrain edits; candidate pins additionally declare new user pins.
    """

    request: PlanRequest
    candidate: Plan | ManualPlanDraft

    @model_validator(mode="after")
    def _current_room(self) -> ManualPlanRequest:
        if (self.candidate.room_id, self.candidate.room_revision) != (
            self.request.room.id,
            self.request.room.revision,
        ):
            raise ValueError("candidate must reference the current request room and revision")
        if len(self.candidate.items) > 50:
            raise ValueError("manual candidates have at most 50 items")
        return self


class ExplanationFactOut(StrictModel):
    """One code-written fact, e.g. a verified total or a blocked door swing."""

    text: str
    code: str | None = None
    items: list[Id] = Field(default_factory=list)
    value: StrictInt | None = None
    unit: Literal["cm", "cents"] | None = None


class PlanExplanation(StrictModel):
    """Code-owned facts panel for the final solve attempt; never model prose."""

    state: str
    message: str
    facts: list[ExplanationFactOut] = Field(default_factory=list)


class PlanResponse(StrictModel):
    """Show ``plan`` only when ``status == "verified"``; it is None for every other status."""

    status: PlanStatus
    reason: str
    plan: Plan | None = None
    unverified_plan: Plan | None = Field(
        default=None,
        description="ai_only pipeline: the layout that FAILED the checks, with its violations. "
        "Never show it as a RoomCraft plan or without saying that it is not verified.",
    )
    verified_against: Room | None = Field(
        default=None, description="The measurements the released plan was verified against."
    )
    shopping_list: list[ShoppingLine] = Field(default_factory=list)
    delivery_cents: Cents | None = Field(
        default=None, description="Delivery for the whole order: total minus product prices."
    )
    total_cents: Cents | None = Field(default=None, description="Verified total incl. delivery.")
    explanation: PlanExplanation | None = None
    design_rationale: str | None = Field(default=None, max_length=240)
    rejection_reason: str | None = None
    rejection_ids: list[Id] = Field(default_factory=list)
    rejection_categories: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _only_verified_carries_a_plan(self) -> PlanResponse:
        released = self.plan is not None
        if released != (self.status == "verified"):
            raise ValueError("a plan is returned exactly when the status is verified")
        if released and (self.verified_against is None or self.total_cents is None):
            raise ValueError("a released plan needs its measurements and total")
        if self.unverified_plan is not None and self.status != "not_verified":
            raise ValueError("an unverified plan is returned only when the checks failed")
        return self
