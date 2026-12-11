"""Wish intake: one model call turns free text into a WishProfile; code checks the result.

The model handles language only. It never sees or returns a budget, and code enforces the
rules below regardless of what the prompt says.
"""

import html
import json
import logging
import re
import time
from collections.abc import Collection
from string import Template
from typing import Any

from pydantic import ValidationError

from ..api_cost import PlanCostLedger
from ..config import Settings
from ..llm import JsonLLM, LLMError, LLMResult, SpendLimitReached, cost_eur
from ..prompts import PROMPT_DIR
from .catalogue_terms import catalogue_terms
from .models import Category, IntakeRequest, IntakeResponse, WishExtraction, WishProfile

log = logging.getLogger("roomcraft.intake")

# JSON Schema keywords Gemini accepts (see GenerateContentConfig.response_json_schema).
_SUPPORTED = {
    "$id", "$defs", "$ref", "$anchor", "type", "format", "title", "description", "enum", "items",
    "prefixItems", "minItems", "maxItems", "minimum", "maximum", "anyOf", "oneOf", "properties",
    "additionalProperties", "required", "propertyOrdering",
}  # fmt: skip

# Shown instead of model text that breaks a rule, so the user still gets a sensible answer.
FALLBACK_REPLY = "Thanks, I noted your wishes. You can add more or adjust your preferences."
_DIGIT = re.compile(r"\d")
# ASSIGNMENT 3 (local only, never merge): prompt versions that also run without the code-side
# reply checks (digit filter, 400-character limit), to demonstrate a much weaker system.
ASSIGNMENT3_WEAK_VERSIONS = frozenset({"v97"})


class IntakeFailed(Exception):
    """The model never returned a valid profile within the allowed attempts."""


def _clean(schema: object) -> object:
    if isinstance(schema, dict):
        return {
            key: (_clean(value) if key not in ("properties", "$defs") else
                  {name: _clean(sub) for name, sub in value.items()})
            for key, value in schema.items() if key in _SUPPORTED
        }  # fmt: skip
    if isinstance(schema, list):
        return [_clean(item) for item in schema]
    return schema


def response_schema() -> dict[str, Any]:
    """The WishExtraction JSON schema, reduced to what Gemini supports."""
    cleaned = _clean(WishExtraction.model_json_schema())
    assert isinstance(cleaned, dict)
    return cleaned


def load_prompt(version: str) -> Template:
    if not re.fullmatch(r"v\d+", version):
        raise ValueError(f"invalid prompt version {version!r}")
    path = PROMPT_DIR / f"wish_intake.{version}.md"
    return Template(path.read_text(encoding="utf-8"))


def render_prompt(request: IntakeRequest, template: Template) -> str:
    """Escape user text so it cannot close the <user_wishes> delimiter."""
    wishes = "\n".join(
        f'<wish id="{index}">{html.escape(text, quote=False)}</wish>'
        for index, text in enumerate(request.wishes, start=1)
    )
    return template.substitute(
        user_wishes=wishes,
        selected_style=request.style or "not chosen",
        selected_must_haves=", ".join(request.must_have) or "none chosen",
    )


def _unique(items: list[str], exclude: set[str] | None = None) -> list[str]:
    """Drop duplicates and excluded values, keeping the model's order."""
    seen, kept = set(exclude or ()), []
    for item in items:
        if item not in seen:
            seen.add(item)
            kept.append(item)
    return kept


def check_extraction(
    extraction: WishExtraction,
    reasons: list[str],
    version: str,
    selected: list[Category] | None = None,
    *,
    available_categories: Collection[str],
) -> IntakeResponse:
    """Code-side rules; each correction is recorded as a rejection reason for the logs.

    ``selected`` are the must-haves the user ticked on the Ideas page. They always stay
    must-haves: free text cannot drop them or turn them into owned items.
    """
    reply, question = extraction.reply.strip(), extraction.follow_up_question
    question = question.strip() or None if question else None
    weak = version in ASSIGNMENT3_WEAK_VERSIONS
    if not reply or (not weak and _DIGIT.search(reply)):
        reasons.append("reply_replaced")
        reply = FALLBACK_REPLY
    if question and not weak and _DIGIT.search(question):
        reasons.append("question_dropped")
        question = None

    chosen = _unique(list(selected or []))
    if set(chosen) - set(extraction.must_haves):
        reasons.append("selected_must_have_kept")
    if set(chosen) & set(extraction.owned_items):
        reasons.append("selected_removed_from_owned")
    must_haves = _unique(chosen + extraction.must_haves)
    if (set(extraction.must_haves) & set(extraction.owned_items)) - set(chosen):
        reasons.append("must_have_kept_over_unmeasured_owned")
    owned = set(extraction.owned_items) - set(must_haves)
    if owned & set(extraction.nice_to_haves):
        reasons.append("nice_to_have_kept_over_unmeasured_owned")
    data = extraction.model_dump(include=set(WishProfile.model_fields))
    profile = WishProfile.model_validate(
        {
            **{key: _unique(value) for key, value in data.items()},
            "must_haves": must_haves,
            "nice_to_haves": _unique(extraction.nice_to_haves, set(must_haves)),
            "owned_items": _unique(extraction.owned_items, set(must_haves)),
        }
    )
    return IntakeResponse(
        reply=reply,
        follow_up_question=question,
        profile=profile,
        catalogue=catalogue_terms(profile, available=available_categories),
        prompt_version=version,
    )


def run_intake(
    request: IntakeRequest,
    llm: JsonLLM,
    settings: Settings,
    *,
    available_categories: Collection[str],
    ledger: PlanCostLedger | None = None,
) -> IntakeResponse:
    """One intake turn. With ``ledger``, every model attempt reserves from it first."""
    version = settings.wish_intake_prompt_version
    prompt = render_prompt(request, load_prompt(version))
    schema = response_schema()
    reasons: list[str] = []
    calls: list[LLMResult] = []
    # Requests sent to Gemini: the client's busy retries and fallback included, and failed
    # calls too (their count comes with the error). A refused attempt sent nothing.
    requests, failure, started = 0, None, time.monotonic()
    try:
        for _ in range(1 + settings.llm_max_malformed_retries):
            try:
                calls.append(llm.generate_json(prompt, schema, ledger=ledger))
            except SpendLimitReached as error:
                failure = "spend_limit"
                requests += error.requests_sent
                raise
            except LLMError as error:
                failure = f"llm_error:{type(error.__cause__ or error).__name__}"
                requests += error.requests_sent
                raise
            requests += calls[-1].requests
            try:
                extraction = WishExtraction.model_validate_json(
                    calls[-1].text,
                    context={"assignment3_weak": version in ASSIGNMENT3_WEAK_VERSIONS},
                )
                break
            except ValidationError:
                reasons.append("malformed_output")
        else:
            failure = "malformed_output_exhausted"
            raise IntakeFailed
        return check_extraction(
            extraction,
            reasons,
            version,
            request.must_have,
            available_categories=available_categories,
        )
    finally:
        elapsed_ms = round((time.monotonic() - started) * 1000)
        _log(version, calls, requests, elapsed_ms, reasons, failure, settings, ledger)


def _known_sum(values: list[int | None], complete: bool) -> int | None:
    """Sum of measured values, or None when any attempt's value is unknown (never a fake 0)."""
    if not complete or not values or None in values:
        return None
    return sum(value for value in values if value is not None)


def _log(
    version: str,
    calls: list[LLMResult],
    requests: int,
    elapsed_ms: int,
    reasons: list[str],
    failure: str | None,
    settings: Settings,
    ledger: PlanCostLedger | None = None,
) -> None:
    """Per-request metrics for K6. No wish text or other personal data.

    ``model_calls`` counts every request sent, including the client's busy retries, the
    fallback and calls that failed before a response. Usage and cost are None (unknown) when
    any request returned no usage, e.g. a retried or timed-out one; ``ledger_eur`` still holds
    the conservative reservation for it.
    """
    complete = len(calls) == requests
    costs = [cost_eur(call, settings) for call in calls]
    record = {
        "event": "wish_intake",
        "prompt_version": version,
        "model": calls[-1].model if calls else settings.llm_model,
        "model_calls": requests,
        "latency_ms": elapsed_ms,
        "model_latency_ms": sum(call.latency_ms for call in calls),
        "prompt_tokens": _known_sum([call.prompt_tokens for call in calls], complete),
        "output_tokens": _known_sum([call.output_tokens for call in calls], complete),
        "cost_eur": None
        if not complete or not costs or None in costs
        else round(sum(c for c in costs if c is not None), 6),
        "rejection_reasons": reasons,
        "failure": failure,
        # Reserved plus settled EUR on this request's ledger: an upper bound, not an invoice.
        "ledger_eur": None if ledger is None else str(ledger.accounted_eur),
        "resolved_by": "rule" if reasons and failure is None else None,
    }
    log.info(json.dumps(record))
