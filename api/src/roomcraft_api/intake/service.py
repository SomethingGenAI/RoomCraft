"""Wish intake: the model turns free text into a WishProfile and code checks the result.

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
_GERMAN_FALLBACK = "Danke, ich habe deine Wünsche notiert. Du kannst sie ergänzen oder ändern."

# Only flag clear English/German conflicts. Shared style names and place names
# give no evidence about the user's language.
_ENGLISH = frozenset(
    "i you your my the and with for to would like need want please thanks what which do have "
    "room desk bed chair furniture".split()
)
_GERMAN = frozenset(
    "ich du dein deine mein meine der die das ein eine einen und mit für möchte möchtest "
    "brauche brauchst bitte danke welche welchen hast zimmer schreibtisch bett stuhl".split()
)


def _language(text: str) -> str | None:
    words = set(re.findall(r"\w+", text.casefold()))
    english, german = words & _ENGLISH, words & _GERMAN
    # For instance, "du" also occurs in French and "die" in English.
    if len(german) == 1 and german <= {"du", "die", "der", "mit"}:
        return None
    if english and not german:
        return "en"
    if german and not english:
        return "de"
    return None


def _language_mismatch(text: str | None, language: str | None) -> bool:
    return bool(language and text and _language(text) not in (None, language))


def _wish_language(request: IntakeRequest) -> str | None:
    # Only a fragment such as "Minimal." can inherit the previous language.
    for wish in reversed(request.wishes):
        if language := _language(wish):
            return language
        if len(wish.split()) > 1:
            break
    return None


# Intake cannot confirm a budget change or a fit check. Keep instructions such as
# "set your budget in the budget field" and "RoomCraft will check fit" intact.
_UNSUPPORTED_TEXT = re.compile(
    r"\d|(?:^|[.!?;,]|\b(?:and|und|so|yes|ja)\b)\s*"
    r"(?:(?:everything|it all|all the furniture)\s+(?:will fit|fits)|alles\s+passt)\b"
    r"|(?<!\bnot )(?<!\bnever )(?<!n['’]t )"
    r"\b(?:raised|increased|changed|updated|lowered)\s+(?:(?:the|your)\s+)?budget\b"
    r"|\bbudget\s+"
    r"(?!is (?:changed|updated) (?:in|via|using) (?:the|your) budget field\b)"
    r"(?:(?:has been|was|is|wurde)\s+)?"
    r"(?:raised|increased|changed|updated|lowered|erhöht|geändert|angepasst)\b",
    re.IGNORECASE,
)


def _unsupported_text(text: str) -> bool:
    # Normalize whitespace for the local negation checks. Still check every other claim.
    return bool(_UNSUPPORTED_TEXT.search(" ".join(text.split())))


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
        reply_language={"en": "English", "de": "German"}.get(
            _wish_language(request), "the language of the latest wish"
        ),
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
    language: str | None = None,
) -> IntakeResponse:
    """Code-side rules; each correction is recorded as a rejection reason for the logs.

    ``selected`` are the must-haves the user ticked on the Ideas page. They always stay
    must-haves: free text cannot drop them or turn them into owned items.
    """
    reply, question = extraction.reply.strip(), extraction.follow_up_question
    question = question.strip() or None if question else None
    wrong_language = _language_mismatch(reply, language)
    if not reply or wrong_language or _unsupported_text(reply):
        reasons.append("reply_language_mismatch" if wrong_language else "reply_replaced")
        reply = _GERMAN_FALLBACK if language == "de" else FALLBACK_REPLY
    wrong_question = _language_mismatch(question, language)
    if question and (wrong_question or _unsupported_text(question)):
        reasons.append("question_language_mismatch" if wrong_question else "question_dropped")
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
    language = _wish_language(request)
    requests, failure, started = 0, None, time.monotonic()

    def generate(text: str) -> WishExtraction:
        # Count transport retries too. A refused reservation sends no request.
        nonlocal requests
        try:
            result = llm.generate_json(text, schema, ledger=ledger)
        except LLMError as error:
            requests += error.requests_sent
            raise
        requests += result.requests
        calls.append(result)
        return WishExtraction.model_validate_json(result.text)

    max_calls = 1 + settings.llm_max_malformed_retries
    try:
        for _ in range(max_calls):
            try:
                extraction = generate(prompt)
                break
            except ValidationError:
                reasons.append("malformed_output")
        else:
            failure = "malformed_output_exhausted"
            raise IntakeFailed
        # Use at most one remaining validation retry for text. The first valid
        # profile is authoritative even if the language repair extracts different fields.
        if (
            version == "v2"
            and len(calls) < max_calls
            and _language_mismatch(extraction.reply, language)
        ):
            reasons.append("language_retry_v5")
            repair = render_prompt(request, load_prompt("v5"))
            try:
                corrected = generate(repair)
                extraction = extraction.model_copy(
                    update=corrected.model_dump(include={"reply", "follow_up_question"})
                )
            except ValidationError:
                reasons.append("malformed_language_retry")
            except LLMError:
                reasons.append("language_retry_unavailable")
        return check_extraction(
            extraction,
            reasons,
            version,
            request.must_have,
            available_categories=available_categories,
            language=language,
        )
    except SpendLimitReached:
        failure = "spend_limit"
        raise
    except LLMError as error:
        failure = f"llm_error:{type(error.__cause__ or error).__name__}"
        raise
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
        "model": calls[-1].model if calls else settings.models_for("intake").primary,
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
