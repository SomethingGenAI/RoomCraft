"""JSON-output LLM tasks from proposal section 7: wish extraction, edit commands, explanations.

Each task renders a versioned prompt, asks Gemini for JSON that matches a Pydantic model
(``extra="forbid"``), and then applies code checks the model cannot skip:

- Wish extraction has no budget field: the budget comes only from validated form input.
- Edit commands may refer only to known item IDs; owned furniture is fixed, and removing it
  needs the user's confirmation (AGENTS.md, human in the loop).
- Explanations contain no digits written by the model. It writes slots such as
  ``[[amount_cm]]``; code fills them from the verification result.

A reply that is cut off, blocked or invalid raises ``LLMOutputError``. Whether to retry is the
orchestrator's decision (open choice in docs/decisions.md: separate malformed-output retries).

``WishExtraction`` and ``EditCommand`` are agent-side models until the Wish model and edit
operations are decided for ``schema/`` (ROO-16 review items 6 and 8). ``CATEGORIES`` is a v1
vocabulary until the catalogue (ROO-18) defines categories.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal, Protocol, Self, get_args

from google.genai import types
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from .agent_tools import _inline_refs
from .llm_client import LLMResult
from .prompts import PromptValue, load_prompt

Category = Literal[
    "bed",
    "desk",
    "chair",
    "armchair",
    "sofa",
    "wardrobe",
    "dresser",
    "shelf",
    "nightstand",
    "table",
    "lamp",
    "rug",
]
CATEGORIES: tuple[str, ...] = get_args(Category)


class LLMOutputError(ValueError):
    """The model's reply was cut off, blocked, not valid JSON or failed a code check."""

    def __init__(self, task: str, reason: str) -> None:
        self.task = task
        self.reason = reason
        super().__init__(f"{task}: {reason}")


class TextGenerator(Protocol):
    def generate(
        self,
        contents: types.ContentListUnionDict,
        *,
        purpose: str,
        config: object = ...,
        prompt_id: str | None = ...,
    ) -> LLMResult: ...


class _Out(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


# --- output models ------------------------------------------------------------------------


class WishExtraction(_Out):
    room_use: list[
        Literal["sleeping", "working", "studying", "relaxing", "storage", "guests", "hobby"]
    ] = Field(max_length=7, description="Activities the room is for.")
    must_have_categories: list[Category] = Field(
        max_length=12, description="Furniture categories the user explicitly requires."
    )
    owned_items_mentioned: list[str] = Field(
        max_length=10, description="Short descriptions of furniture the user already owns."
    )
    style_tags: list[str] = Field(max_length=10, description="Short lowercase style words.")
    priorities: list[str] = Field(max_length=5, description="What matters most, first first.")
    dislikes: list[str] = Field(max_length=10, description="Rejected styles, colours, materials.")

    @model_validator(mode="after")
    def _short_lowercase_words(self) -> Self:
        for name in ("owned_items_mentioned", "style_tags", "priorities", "dislikes"):
            for value in getattr(self, name):
                if not 0 < len(value) <= 60:
                    raise ValueError(f"{name}: entries must have 1-60 characters")
        self.style_tags = [t.lower() for t in self.style_tags]
        self.dislikes = [t.lower() for t in self.dislikes]
        return self


class EditOp(_Out):
    action: Literal["swap", "pin", "unpin", "add", "remove"] = Field(description="Edit kind.")
    item_id: str | None = Field(
        default=None, max_length=64, description="Plan or owned item ID; null for add."
    )
    category: Category | None = Field(default=None, description="Category for add; else null.")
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


# --- shared JSON call ---------------------------------------------------------------------


def json_config(model: type[_Out]) -> types.GenerateContentConfig:
    return types.GenerateContentConfig(
        response_mime_type="application/json",
        response_json_schema=_inline_refs(model.model_json_schema()),
    )


def _run_json_task[M: _Out](
    client: TextGenerator,
    prompt_name: str,
    values: Mapping[str, PromptValue],
    model: type[M],
    purpose: str,
) -> tuple[M, LLMResult]:
    prompt = load_prompt(prompt_name, 1)
    result = client.generate(
        prompt.render(**values), purpose=purpose, config=json_config(model), prompt_id=prompt.id
    )
    if result.finish_reason != "STOP":
        raise LLMOutputError(prompt.id, f"incomplete reply (finish_reason={result.finish_reason})")
    try:
        return model.model_validate_json(result.text or ""), result
    except ValidationError as exc:
        raise LLMOutputError(prompt.id, f"invalid JSON output: {exc.error_count()} errors") from exc


# --- wish extraction ----------------------------------------------------------------------


def extract_wish(client: TextGenerator, user_wish: str) -> tuple[WishExtraction, LLMResult]:
    return _run_json_task(
        client,
        "wish_extraction",
        {"user_wish": user_wish, "categories": list(CATEGORIES)},
        WishExtraction,
        purpose="wish_extraction",
    )


# --- edit commands ------------------------------------------------------------------------


@dataclass(frozen=True)
class PlanContext:
    """What code knows about the current plan. Built by the orchestrator, not the model."""

    plan_items: Mapping[str, str]  # item ID -> category
    owned_items: Mapping[str, str]  # owned item ID -> category
    pinned_item_ids: frozenset[str] = frozenset()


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
    client: TextGenerator, user_message: str, plan: PlanContext
) -> tuple[EditDecision, LLMResult]:
    command, result = _run_json_task(
        client,
        "edit_command",
        {
            "user_message": user_message,
            "plan_items": [{"id": i, "category": c} for i, c in sorted(plan.plan_items.items())],
            "owned_items": [{"id": i, "category": c} for i, c in sorted(plan.owned_items.items())],
            "categories": list(CATEGORIES),
        },
        EditCommand,
        purpose="edit",
    )
    return check_edit(command, plan), result


# --- explanations -------------------------------------------------------------------------

_SLOT = re.compile(r"\[\[([a-z_]+)\]\]")
NUMERIC_SLOTS = ("amount_cm", "amount_cents")


@dataclass(frozen=True)
class ConflictFacts:
    """One structured violation from verification. Every value here comes from code."""

    code: str
    product_name: str | None = None
    other_product_name: str | None = None
    amount_cm: int | None = None
    amount_cents: int | None = None

    def slots(self) -> dict[str, str]:
        """Slot name -> display value. Money format is provisional (open in decisions)."""
        values: dict[str, str] = {}
        if self.product_name is not None:
            values["product_name"] = self.product_name
        if self.other_product_name is not None:
            values["other_product_name"] = self.other_product_name
        if self.amount_cm is not None:
            values["amount_cm"] = f"{self.amount_cm} cm"
        if self.amount_cents is not None:
            euros, cents = divmod(self.amount_cents, 100)
            values["amount_cents"] = f"{euros}.{cents:02d} €"
        return values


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
