"""JSON-output LLM tasks from proposal section 7: edit commands and explanations.

Each task renders a versioned prompt, asks the model for JSON that matches a Pydantic model
(``extra="forbid"``), and then applies code checks the model cannot skip:

- Edit commands may refer only to known item IDs; owned furniture is fixed, and removing it
  needs the user's confirmation (AGENTS.md, human in the loop).
- Explanations contain no digits written by the model. It writes slots such as
  ``[[amount_cm]]``; code fills them from the verification result.

A reply that is cut off, blocked or invalid raises ``LLMOutputError``. Whether to retry is the
orchestrator's decision (open choice in docs/decisions.md: separate malformed-output retries).

Wish extraction is the wish intake (``intake/``, PR #31). Categories for "add" are catalogue
category IDs (PR #29), checked in code against the categories that have products. Conflict
facts come from the shared schema's ``Violation``; money is shown as on the Review page (PR #30).
``EditCommand`` stays agent-side until edit operations are decided for ``schema/``.
"""

from __future__ import annotations

import re
import time
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Literal, Protocol, Self, runtime_checkable

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from roomcraft_schema.plan import Violation, ViolationCode

from .agent_tools import LayoutPreference, _inline_refs
from .api_cost import PlanCostLedger
from .llm_client import LLMConfigError, LLMResult
from .llm_messages import Contents, GenerationConfig
from .prompts import PromptValue, load_prompt


class LLMOutputError(ValueError):
    """The model's reply was cut off, blocked, not valid JSON or failed a code check."""

    def __init__(self, task: str, reason: str, *, result: LLMResult | None = None) -> None:
        # Preserve answered usage internally even when content cannot be accepted.
        self.result = result
        self.task = task
        self.reason = reason
        super().__init__(f"{task}: {reason}")


class TextGenerator(Protocol):
    def generate(
        self,
        contents: Contents,
        *,
        purpose: str,
        config: GenerationConfig | None = ...,
        prompt_id: str | None = ...,
        deadline: float | None = ...,
    ) -> LLMResult: ...


@runtime_checkable
class LedgerTextGenerator(TextGenerator, Protocol):
    """Planning capability: create a request view charged to the supplied ledger."""

    def with_ledger(self, ledger: PlanCostLedger) -> TextGenerator: ...


def bind_request_ledger(client: TextGenerator, ledger: PlanCostLedger) -> TextGenerator:
    """Reject unusable planning budget binding before any generation or embedding.

    The trusted adapter remains responsible for charging every attempt. Ordinary JSON
    tasks still accept generators without this planning capability.
    """
    try:
        if not isinstance(client, LedgerTextGenerator) or not callable(client.with_ledger):
            raise LLMConfigError("planning_ledger_binding_unavailable")
        bound = client.with_ledger(ledger)
        if not callable(getattr(bound, "generate", None)):
            raise LLMConfigError("planning_ledger_binding_unavailable")
    except Exception:
        # Never fall back to unbound calls or expose custom adapter exception content.
        raise LLMConfigError("planning_ledger_binding_unavailable") from None
    return bound


class _Out(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


# --- output models ------------------------------------------------------------------------


class EditOp(_Out):
    action: Literal["swap", "pin", "unpin", "add", "remove"] = Field(description="Edit kind.")
    item_id: str | None = Field(
        default=None, max_length=64, description="Plan or owned item ID; null for add."
    )
    category: str | None = Field(
        default=None,
        max_length=40,
        pattern=r"^[a-z][a-z_]*$",
        description="Catalogue category for add, from the listed categories; else null.",
    )
    change: Literal["smaller", "larger", "cheaper", "different_style", "similar", "none"] = Field(
        default="none", description="For swap: what should change. 'none' otherwise."
    )

    @model_validator(mode="after")
    def _fields_match_action(self) -> Self:
        if self.action == "add":
            if self.category is None or self.item_id is not None:
                raise ValueError("add needs a category and no item_id")
        elif self.item_id is None or self.category is not None:
            raise ValueError(f"{self.action} needs an item_id and no category")
        if (self.action == "swap") == (self.change == "none"):
            raise ValueError("change is required for swap and must be 'none' otherwise")
        return self


class EditCommand(_Out):
    operations: list[EditOp] = Field(max_length=3, description="Up to three edits, in order.")
    clarification_question: str | None = Field(
        default=None, max_length=200, description="Question to the user if unclear; else null."
    )

    @model_validator(mode="after")
    def _ops_or_question(self) -> Self:
        if bool(self.operations) == bool(self.clarification_question):
            raise ValueError("return either operations or a clarification question")
        return self


class ExplanationDraft(_Out):
    text: str = Field(min_length=1, max_length=300, description="Explanation with [[slots]].")


class LayoutReview(_Out):
    preference: LayoutPreference | None
    rationale: str = Field(min_length=1, max_length=240)

    @model_validator(mode="after")
    def _no_unverified_numbers(self) -> Self:
        if any(character.isdigit() for character in self.rationale):
            raise ValueError("layout rationale must not contain model-written numbers")
        return self


# --- shared JSON call ---------------------------------------------------------------------


def _require_every_field(schema: object) -> object:
    """Mark every property required, at every level; null stays allowed where the model has it.

    Pydantic leaves fields with a default out of ``required``, and Gemini's structured output
    may then drop them. Live on 2026-12-04, "I'd like a cheaper desk please" got
    ``{"action":"swap","category":null,"change":"cheaper"}`` with no ``item_id`` in about one
    reply in seven. The prompt already asks for every field.
    """
    if isinstance(schema, list):
        return [_require_every_field(s) for s in schema]
    if not isinstance(schema, dict):
        return schema
    out = {k: _require_every_field(v) for k, v in schema.items()}
    if isinstance(out.get("properties"), dict):
        out["required"] = list(out["properties"])
    return out


def json_config(model: type[_Out]) -> GenerationConfig:
    schema = _require_every_field(_inline_refs(model.model_json_schema()))
    return GenerationConfig(json_schema=schema)


def _run_json_task[M: _Out](
    client: TextGenerator,
    prompt_name: str,
    values: Mapping[str, PromptValue],
    model: type[M],
    purpose: str,
    *,
    deadline: float | None = None,
) -> tuple[M, LLMResult]:
    prompt = load_prompt(prompt_name, 1)
    config = json_config(model)
    if deadline is not None:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise LLMOutputError(prompt.id, "time_limit")
    result = client.generate(
        prompt.render(**values),
        purpose=purpose,
        config=config,
        prompt_id=prompt.id,
        **({"deadline": deadline} if deadline is not None else {}),
    )
    if deadline is not None and time.monotonic() >= deadline:
        raise LLMOutputError(prompt.id, "time_limit", result=result)
    if result.finish_reason != "STOP":
        raise LLMOutputError(
            prompt.id, f"incomplete reply (finish_reason={result.finish_reason})", result=result
        )
    try:
        return model.model_validate_json(result.text or ""), result
    except ValidationError as exc:
        raise LLMOutputError(
            prompt.id, f"invalid JSON output: {exc.error_count()} errors", result=result
        ) from exc


def review_layout(
    client: TextGenerator,
    layout: Mapping[str, object],
    user_wish: str,
    *,
    deadline: float | None = None,
) -> tuple[LayoutReview, LLMResult]:
    return _run_json_task(
        client,
        "layout_review",
        {"layout": layout, "user_wish": user_wish},
        LayoutReview,
        "layout_review",
        deadline=deadline,
    )


# --- edit commands ------------------------------------------------------------------------


@dataclass(frozen=True)
class PlanContext:
    """What code knows about the current plan. Built by the orchestrator, not the model."""

    plan_items: Mapping[str, str]  # item ID -> category
    owned_items: Mapping[str, str]  # owned item ID -> category
    pinned_item_ids: frozenset[str] = frozenset()
    # Source categories of the current database catalogue; no file fallback (ROO-133).
    addable_categories: frozenset[str] = field(kw_only=True)


@dataclass(frozen=True)
class EditDecision:
    command: EditCommand
    rejections: tuple[str, ...]
    needs_confirmation: tuple[str, ...]  # owned item IDs the user must confirm removing

    @property
    def accepted(self) -> bool:
        return not self.rejections


def check_edit(command: EditCommand, plan: PlanContext) -> EditDecision:
    """Code checks on a parsed edit command. Nothing here is decided by the model."""
    rejections: list[str] = []
    confirm: list[str] = []
    for n, op in enumerate(command.operations, start=1):
        if op.action == "add":
            if op.category not in plan.addable_categories:
                rejections.append(f"op {n}: no catalogue products in category {op.category}")
            continue
        item = op.item_id or ""
        if item in plan.owned_items:
            if op.action == "remove":
                confirm.append(item)
            else:
                rejections.append(f"op {n}: owned item {item} is fixed ({op.action} not allowed)")
        elif item not in plan.plan_items:
            rejections.append(f"op {n}: unknown item {item}")
        elif op.action == "unpin" and item not in plan.pinned_item_ids:
            rejections.append(f"op {n}: item {item} is not pinned")
    return EditDecision(command, tuple(rejections), tuple(confirm))


def interpret_edit(
    client: TextGenerator,
    user_message: str,
    plan: PlanContext,
    *,
    deadline: float | None = None,
) -> tuple[EditDecision, LLMResult]:
    command, result = _run_json_task(
        client,
        "edit_command",
        {
            "user_message": user_message,
            "plan_items": [{"id": i, "category": c} for i, c in sorted(plan.plan_items.items())],
            "owned_items": [{"id": i, "category": c} for i, c in sorted(plan.owned_items.items())],
            "categories": sorted(plan.addable_categories),
        },
        EditCommand,
        purpose="edit",
        deadline=deadline,
    )
    return check_edit(command, plan), result


# --- explanations -------------------------------------------------------------------------

_SLOT = re.compile(r"\[\[([a-z_]+)\]\]")
NUMERIC_SLOTS = ("amount_cm", "amount_cents")


@dataclass(frozen=True)
class ConflictFacts:
    """One structured violation from verification. Every value here comes from code."""

    code: ViolationCode
    product_name: str | None = None
    other_product_name: str | None = None
    amount_cm: int | None = None
    amount_cents: int | None = None

    @classmethod
    def from_violation(cls, violation: Violation, names: Mapping[str, str]) -> ConflictFacts:
        """Facts from a shared-schema violation. ``names`` maps plan item IDs to display names
        taken from catalogue or room data, never from the model."""
        # Keep positions: an unnamed first item must not hand its slot to the second one.
        first, second = (list(violation.items) + [None, None])[:2]
        return cls(
            code=violation.code,
            product_name=names.get(first) if first else None,
            other_product_name=names.get(second) if second else None,
            amount_cm=violation.amount_cm,
            amount_cents=violation.amount_cents,
        )

    def slots(self) -> dict[str, str]:
        """Slot name -> display value. Money as on the Review page: de-DE, e.g. "1.234,50 €"."""
        values: dict[str, str] = {}
        if self.product_name is not None:
            values["product_name"] = self.product_name
        if self.other_product_name is not None:
            values["other_product_name"] = self.other_product_name
        if self.amount_cm is not None:
            values["amount_cm"] = f"{self.amount_cm} cm"
        if self.amount_cents is not None:
            values["amount_cents"] = format_eur(self.amount_cents)
        return values


def format_eur(cents: int) -> str:
    """Money as on the Review page (PR #30): de-DE, e.g. "1.234,50 €"."""
    euros, rest = divmod(cents, 100)
    return f"{euros:,}".replace(",", ".") + f",{rest:02d}\u00a0€"


def fill_explanation(draft: str, facts: ConflictFacts) -> str:
    """Check the model's slot text and insert the measured values. Raises LLMOutputError."""
    slots = facts.slots()
    used = set(_SLOT.findall(draft))
    unknown = used - slots.keys()
    if unknown:
        raise LLMOutputError("explanation.v1", f"unknown slots {sorted(unknown)}")
    if re.search(r"\d", _SLOT.sub("", draft)):
        raise LLMOutputError("explanation.v1", "the model wrote a digit outside a slot")
    if "[[" in _SLOT.sub("", draft) or "]]" in _SLOT.sub("", draft):
        raise LLMOutputError("explanation.v1", "malformed slot")
    missing = [s for s in NUMERIC_SLOTS if s in slots and s not in used]
    if missing:
        raise LLMOutputError("explanation.v1", f"measured value not shown: {missing}")
    return _SLOT.sub(lambda m: slots[m.group(1)], draft)


def explain_conflict(client: TextGenerator, facts: ConflictFacts) -> tuple[str, LLMResult]:
    slot_names = sorted(facts.slots())
    conflict = {"code": facts.code, "available_slots": slot_names}
    draft, result = _run_json_task(
        client,
        "explanation",
        {"conflict": conflict, "slots": slot_names},
        ExplanationDraft,
        purpose="explanation",
    )
    return fill_explanation(draft.text, facts), result
