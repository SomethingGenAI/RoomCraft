"""Offline LLM-only proposal grading. Never imported by the product path."""

from __future__ import annotations

import json
from pathlib import Path
from string import Template
from typing import Literal

from pydantic import (
    Field,
    SerializerFunctionWrapHandler,
    ValidationError,
    model_serializer,
    model_validator,
)

from roomcraft_api.catalogue_quotes import resolve_delivery
from roomcraft_schema import (
    CatalogueItem,
    CheckReport,
    DoorOpening,
    ItemPlacement,
    OwnedRef,
    Plan,
    Room,
    VerificationContext,
)
from roomcraft_schema.catalogue import CatalogueValidation
from roomcraft_schema.common import Id, StrictModel
from roomcraft_solver.checker import verify_plan
from roomcraft_solver.costing import quote_delivery

from .dataset import sha256

PROMPT_PATH = Path(__file__).parent / "prompts/llm_only_v1.txt"


class BaselineCase(StrictModel):
    id: str = Field(pattern=r"^[a-zA-Z0-9_-]{1,100}$")
    source_group: str = Field(min_length=1)
    partition: Literal["dev"] = "dev"
    room: Room
    initial_selection: Plan
    context: VerificationContext
    allowed_products: dict[Id, list[Id]]
    wish_text: str = Field(min_length=1, max_length=20000)
    catalogue_text: dict[Id, str] = Field(default_factory=dict)
    # Captured compiled authority for selection-dependent exact-basket quotes.
    # Registered studies must match this to their catalogue at their declared as_of.
    catalogue_validation: CatalogueValidation | None = None

    @model_serializer(mode="wrap")
    def _preserve_static_records(self, handler: SerializerFunctionWrapHandler) -> dict:
        value = handler(self)
        if value.get("catalogue_validation") is None:
            value.pop("catalogue_validation", None)
        return value

    @model_validator(mode="after")
    def _trusted_case(self) -> BaselineCase:
        initial, context = self.initial_selection, self.context
        if (
            initial.room_id != self.room.id
            or initial.room_revision != self.room.revision
            or initial.budget_cents != context.budget_cents
            or initial.catalogue_snapshot != context.catalogue_snapshot
        ):
            raise ValueError("baseline case identities differ")
        catalogue = {item.id: item for item in initial.items if isinstance(item, CatalogueItem)}
        if set(catalogue) != set(self.allowed_products):
            raise ValueError("every catalogue item needs its allowed product pool")
        for key, ids in self.allowed_products.items():
            if not ids or len(ids) != len(set(ids)) or not set(ids) <= context.products.keys():
                raise ValueError("allowed products must be unique trusted snapshot IDs")
            if catalogue[key].product_id not in ids:
                raise ValueError("initial selection is absent from its product pool")
            if catalogue[key].snapshot != context.products[catalogue[key].product_id]:
                raise ValueError("initial catalogue facts differ from trusted input")
        protected = {
            item.id for item in catalogue.values() if item.role == "must_have" or item.pinned
        }
        if not protected <= set(context.required_item_ids):
            raise ValueError("required original items must survive in the independent context")
        item_ids = {item.id for item in initial.items}
        if (
            not set(context.required_item_ids) <= item_ids
            or not item_ids <= context.access_sides.keys()
        ):
            raise ValueError("required slots and access must describe every input item")
        owned = {item.owned_item_id for item in initial.items if isinstance(item, OwnedRef)}
        if owned != {item.id for item in self.room.owned_items if item.mode != "replace"}:
            raise ValueError("baseline input must include every retained owned item")
        if not any(
            isinstance(opening, DoorOpening) and opening.id == context.entrance_id
            for opening in self.room.openings
        ):
            raise ValueError("baseline input requires its declared entrance")
        if not self.catalogue_text.keys() <= context.products.keys():
            raise ValueError("catalogue text cannot introduce untrusted product IDs")
        if self.catalogue_validation is not None:
            validation = self.catalogue_validation
            eligible = {a.product_id: a.snapshot for a in validation.assessments if a.eligible}
            if (
                validation.snapshot_id != context.catalogue_snapshot
                or eligible != context.products
                or resolve_delivery(initial, validation) != context.delivery
            ):
                raise ValueError("compiled catalogue authority differs from baseline input")
            access = {a.product_id: a.access_sides for a in validation.assessments if a.eligible}
            if any(
                context.access_sides[item.id] != access[item.product_id]
                for item in catalogue.values()
            ):
                raise ValueError("compiled access profiles differ from baseline input")
        return self


class BaselineChoice(StrictModel):
    id: Id
    product_id: Id | None = None  # null only for an existing owned-item reference


class BaselineReply(StrictModel):
    status: Literal["plan", "no_plan"]
    items: list[BaselineChoice] = Field(max_length=100)
    placements: list[ItemPlacement] = Field(max_length=100)

    @model_validator(mode="after")
    def _reply_contract(self) -> BaselineReply:
        if self.status == "no_plan" and (self.items or self.placements):
            raise ValueError("no_plan cannot contain a proposed layout")
        if len({item.id for item in self.items}) != len(self.items):
            raise ValueError("duplicate selected item")
        if len({placement.item for placement in self.placements}) != len(self.placements):
            raise ValueError("duplicate placement")
        return self


class BaselineGrade(StrictModel):
    outcome: Literal[
        "valid", "invalid", "no_plan", "malformed", "invalid_selection", "checker_error"
    ]
    raw_sha256: str
    candidate: Plan | None = None
    report: CheckReport | None = None
    error_code: str | None = None


def selection_context(case: BaselineCase, selection: Plan) -> VerificationContext:
    """Retain all hard constraints and resolve only trusted fees for this exact selection."""
    case = type(case).model_validate(case.model_dump())
    context = case.context.model_copy(deep=True)
    if case.catalogue_validation is not None:
        context.delivery = resolve_delivery(selection, case.catalogue_validation)
        access = {
            a.product_id: a.access_sides
            for a in case.catalogue_validation.assessments
            if a.eligible
        }
        for item in selection.items:
            if isinstance(item, CatalogueItem):
                context.access_sides[item.id] = list(access[item.product_id])
    # Validate legacy conditional/exact tariffs too; a context with unknown fees
    # must not become a positively bound style selection. No layout is changed.
    quote_delivery(selection, context)
    return context


def render_prompt(case: BaselineCase) -> str:
    """One-pass substitution; retailer/user strings remain escaped JSON inside data delimiters."""
    case = type(case).model_validate(case.model_dump())
    if case.initial_selection.placements or case.initial_selection.verification is not None:
        raise ValueError("baseline generation requires an unsolved initial selection")
    payload = json.dumps(case.model_dump(mode="json"), sort_keys=True, ensure_ascii=True)
    for char, escape in (("<", "u003c"), (">", "u003e"), ("&", "u0026")):
        payload = payload.replace(char, chr(92) + escape)
    return Template(PROMPT_PATH.read_text(encoding="utf-8")).substitute(
        baseline_payload=payload,
        reply_schema=json.dumps(BaselineReply.model_json_schema(), sort_keys=True),
    )


def _unique_object(pairs: list[tuple[str, object]]) -> dict:
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError("duplicate JSON key")
        value[key] = item
    return value


def _reject_constant(value: str) -> None:
    raise ValueError("nonfinite JSON constant")


def grade_raw(case: BaselineCase, raw: str) -> BaselineGrade:
    """Parse once, attach only trusted facts, and check once. Never solve, retry or repair."""
    case = type(case).model_validate(case.model_dump())
    digest = sha256(raw.encode())
    try:
        if len(raw.encode()) > 200000:
            raise ValueError("response exceeds grading limit")
        data = json.loads(raw, object_pairs_hook=_unique_object, parse_constant=_reject_constant)
        json.dumps(data, allow_nan=False)
        reply = BaselineReply.model_validate(data)
    except (ValueError, RecursionError):
        return BaselineGrade(outcome="malformed", raw_sha256=digest, error_code="REPLY_SCHEMA")
    if reply.status == "no_plan":
        return BaselineGrade(outcome="no_plan", raw_sha256=digest)
    originals = {item.id: item for item in case.initial_selection.items}
    selected = []
    try:
        for choice in reply.items:
            original = originals.get(choice.id)
            if original is None:
                raise ValueError("unknown slot")
            if isinstance(original, CatalogueItem):
                if choice.product_id not in case.allowed_products[choice.id]:
                    raise ValueError("product outside the candidate pool")
                selected.append(
                    CatalogueItem.model_validate(
                        {
                            **original.model_dump(),
                            "product_id": choice.product_id,
                            "snapshot": case.context.products[choice.product_id].model_dump(),
                        }
                    )
                )
            else:
                if choice.product_id is not None:
                    raise ValueError("owned reference cannot become a purchased product")
                selected.append(original.model_copy(deep=True))
        candidate = Plan.model_validate(
            {
                **case.initial_selection.model_dump(exclude={"verification", "delivery"}),
                "items": selected,
                "placements": reply.placements,
                # Preferences for omitted optional slots do not become dangling schema references.
                # Their omission never changes geometry, requirements, pins or the budget.
                "preferences": [
                    p
                    for p in case.initial_selection.preferences
                    if p.item in {i.id for i in selected}
                    and (p.target not in originals or p.target in {i.id for i in selected})
                ],
            }
        )
    except (ValueError, KeyError, ValidationError):
        return BaselineGrade(
            outcome="invalid_selection", raw_sha256=digest, error_code="SELECTION_SCHEMA"
        )
    quote_error = None
    context = case.context.model_copy(deep=True)
    if case.catalogue_validation is not None:
        # An unsupported basket is checked against unresolved trusted delivery,
        # never the initial basket's fee. Geometry and raw failures remain visible.
        context.delivery = case.catalogue_validation.delivery.model_copy(deep=True)
    try:
        try:
            # The reply contains no fee claim. Attach code-owned charges for its exact
            # selection, never the initial selection's possibly stale quotation.
            context = selection_context(case, candidate)
            candidate.delivery = quote_delivery(candidate, context)
        except ValueError:
            # Retain the unquoted candidate and raw coordinates. The independent checker
            # still records delivery/input and geometry failures; unknown is not free.
            quote_error = "DELIVERY_QUOTE_UNAVAILABLE"
        report = verify_plan(case.room, candidate, context)
    except Exception as exc:
        return BaselineGrade(
            outcome="checker_error",
            raw_sha256=digest,
            candidate=candidate,
            error_code=type(exc).__name__,
        )
    return BaselineGrade(
        outcome="valid" if report.passed and quote_error is None else "invalid",
        raw_sha256=digest,
        candidate=candidate,
        report=report,
        error_code=quote_error,
    )
