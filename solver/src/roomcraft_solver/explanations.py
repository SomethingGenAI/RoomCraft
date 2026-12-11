"""Source-bound, code-owned facts; never an authority for releasing a plan.

Inputs are the shared raw models. A supplied report is independently recomputed before
its facts can be displayed. Output dataclasses are A-private: they are not agent tool
arguments or an HTTP contract. Arbitrary model prose is outside this module's scope.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from pydantic import ValidationError

from roomcraft_schema import CheckReport, Plan, Room, SolveResult, VerificationContext, Violation
from roomcraft_schema.plan import ViolationCode

from .checker import report_is_current, verify_plan

RENDERER_VERSION = "facts-0.1.0"
ExplanationState = Literal[
    "verified",
    "rejected",
    "unavailable",
    "outdated",
    "incomplete",
    "infeasible",
    "timeout",
    "search_limit",
    "invalid_input",
    "error",
]


@dataclass(frozen=True, slots=True)
class ExplanationFact:
    """A field reference and its deterministic text, including qualitative findings.

    IDs are metadata, never interpolated into text. Numeric violation values describe
    a diagnostic for the exact checked candidate, not a proposed repair.
    """

    template_id: str
    source: Literal["total", "violation", "solve_conflict"]
    violation_index: int | None
    code: ViolationCode | None
    items: tuple[str, ...]
    target: str | None
    value: int | None
    unit: Literal["cm", "cents"] | None
    text: str


@dataclass(frozen=True, slots=True)
class Explanation:
    """A facts panel, not a plan or permission to display one.

    The orchestrator must still enforce current verification for its accepted candidate.
    Neither dataclass is an authenticity token; downstream consumers must not accept
    client/model-created instances as backend verification evidence.
    """

    renderer_version: str
    state: ExplanationState
    message: str
    reason_code: str | None
    input_hash: str | None
    context_hash: str | None
    checker_version: str | None
    facts: tuple[ExplanationFact, ...]


_MESSAGES: dict[ExplanationState, str] = {
    "verified": "Current verification checks passed.",
    "rejected": "This candidate failed verification.",
    "unavailable": "Verification facts are unavailable.",
    "outdated": "Verification is outdated; check the current inputs again.",
    "incomplete": "Verification is incomplete; fit and budget are not confirmed.",
    "infeasible": "No layout satisfies the supplied constraints.",
    "timeout": "The search timed out; whether a layout fits remains unknown.",
    "search_limit": "The search limit was reached; whether a layout fits remains unknown.",
    "invalid_input": "The inputs must be corrected before a layout can be checked.",
    "error": "The search failed; no verified layout is available.",
}

_QUALITATIVE: dict[ViolationCode, str] = {
    "OUT_OF_ROOM": "Furniture extends outside the room.",
    "ITEM_OVERLAP": "Furniture envelopes overlap.",
    "OBSTACLE_OVERLAP": "Furniture overlaps an obstacle's reserved space.",
    "KEEP_FREE_BLOCKED": "Furniture blocks a keep-free zone.",
    "DOOR_SWING_BLOCKED": "Furniture blocks the reserved door swing.",
    "CLEARANCE_BLOCKED": "Operating clearance is blocked.",
    "WINDOW_BLOCKED": "Furniture blocks window clearance.",
    "CEILING_TOO_LOW": "Furniture exceeds the available ceiling height.",
    "ANCHOR_WALL_UNAVAILABLE": "The required wall anchoring is unavailable.",
    "INSTALLATION_CLEARANCE_BLOCKED": "Installation clearance exceeds the available height.",
    "NO_WALKWAY": "The required access route is unavailable.",
    "OVER_BUDGET": "The candidate exceeds the budget.",
    "MISSING_MUST_HAVE": "A required item is missing.",
    "UNPLACED_ITEM": "An item has no placement.",
}

_SEPARATION_CODES = frozenset(
    {
        "ITEM_OVERLAP",
        "OBSTACLE_OVERLAP",
        "KEEP_FREE_BLOCKED",
        "DOOR_SWING_BLOCKED",
        "WINDOW_BLOCKED",
    }
)
_HEIGHT_CODES = frozenset({"CEILING_TOO_LOW", "INSTALLATION_CLEARANCE_BLOCKED"})


def _packet(
    state: ExplanationState,
    reason_code: str | None = None,
    *,
    report: CheckReport | None = None,
    facts: tuple[ExplanationFact, ...] = (),
) -> Explanation:
    return Explanation(
        renderer_version=RENDERER_VERSION,
        state=state,
        message=_MESSAGES[state],
        reason_code=reason_code,
        input_hash=report.input_hash if report is not None else None,
        context_hash=report.context_hash if report is not None else None,
        checker_version=report.checker_version if report is not None else None,
        facts=facts,
    )


def _euros(cents: int) -> str:
    return f"€{cents // 100}.{cents % 100:02d}"


def _clearance_kind(room: Room, plan: Plan, violation: Violation) -> str | None:
    """Disambiguate the checker field's meaning using shared raw references only."""
    if violation.target is None:
        return None
    kinds = [
        *("height" for zone in room.sloped_zones if zone.id == violation.target),
        *("separation" for obstacle in room.obstacles if obstacle.id == violation.target),
        *("separation" for opening in room.openings if opening.id == violation.target),
        *(
            "separation"
            for item in plan.items
            if item.id == violation.target and item.id not in violation.items
        ),
    ]
    return kinds[0] if len(kinds) == 1 else None


def _violation_fact(
    room: Room, plan: Plan, context: VerificationContext, report: CheckReport, index: int
) -> ExplanationFact:
    violation = report.violations[index]
    code = violation.code
    template = code.lower()
    text = _QUALITATIVE[code]
    if not violation.items:
        text = {
            "DOOR_SWING_BLOCKED": "A fixed part of the room blocks the reserved door swing.",
            "WINDOW_BLOCKED": "A fixed obstacle blocks the inward window swing.",
        }.get(code, text)
    value: int | None = None
    unit: Literal["cm", "cents"] | None = None
    cm, cents = violation.amount_cm, violation.amount_cents
    if (cm is not None and cm <= 0) or (cents is not None and cents <= 0):
        raise ValueError("a diagnostic amount must be positive")
    if code == "OVER_BUDGET":
        if cm is not None:
            raise ValueError("a budget finding cannot contain centimetres")
        if cents is not None:
            if report.total_cents is None or cents != report.total_cents - context.budget_cents:
                raise ValueError("budget deficit differs from its trusted sources")
            value, unit = cents, "cents"
            text = f"Over budget by {_euros(cents)}."
    elif cents is not None:
        raise ValueError("a non-budget finding cannot contain money")
    elif cm is not None:
        kind: str | None
        if code in _SEPARATION_CODES:
            kind = "separation"
        elif code in _HEIGHT_CODES:
            kind = "height"
        elif code == "CLEARANCE_BLOCKED":
            kind = _clearance_kind(room, plan, violation)
        else:
            raise ValueError("the finding does not define a measured length")
        if kind is not None:
            value, unit = cm, "cm"
            template += f"_{kind}"
            if kind == "separation":
                text += f" Minimum axis-aligned separation for this conflict: {cm} cm (rounded up)."
            else:
                subject = {
                    "CEILING_TOO_LOW": "Furniture height",
                    "INSTALLATION_CLEARANCE_BLOCKED": "Required installation height",
                    "CLEARANCE_BLOCKED": "Required operating height",
                }[code]
                text = f"{subject} exceeds the available height by {cm} cm (rounded up)."
    return ExplanationFact(
        template_id=template,
        source="violation",
        violation_index=index,
        code=code,
        items=tuple(violation.items),
        target=violation.target,
        value=value,
        unit=unit,
        text=text,
    )


def render_verification_explanation(
    room: Room, plan: Plan, context: VerificationContext, report: CheckReport | None
) -> Explanation:
    """Render only facts authenticated by a fresh independent check of exact inputs.

    Missing, stale, malformed, mismatching or incomplete reports yield no numeric facts.
    A complete failed check may yield diagnostics, never an accepted plan or total.
    Supplied model instances are copied/revalidated to reject unchecked mutations.
    """
    if report is None:
        return _packet("unavailable", "missing_report")
    try:
        room = Room.model_validate(room.model_dump(warnings="none"))
        plan = Plan.model_validate(plan.model_dump(exclude={"verification"}, warnings="none"))
        context = VerificationContext.model_validate(context.model_dump(warnings="none"))
        report = CheckReport.model_validate(report.model_dump(warnings="none"))
    except (ValidationError, AttributeError, TypeError, ValueError):
        return _packet("unavailable", "invalid_input")
    if not report_is_current(report, room, plan, context):
        return _packet("outdated", "stale_report")
    try:
        fresh = verify_plan(room, plan, context)
    except Exception:
        # A checker failure must block facts; do not leak untrusted exception text.
        return _packet("unavailable", "checker_error")
    if fresh.model_dump(exclude={"checked_at"}) != report.model_dump(exclude={"checked_at"}):
        return _packet("unavailable", "report_mismatch")
    if not fresh.complete or fresh.input_issues:
        return _packet("incomplete", "incomplete_check", report=fresh)
    if fresh.passed:
        assert fresh.total_cents is not None  # CheckReport enforces this invariant.
        fact = ExplanationFact(
            template_id="verified_total",
            source="total",
            violation_index=None,
            code=None,
            items=(),
            target=None,
            value=fresh.total_cents,
            unit="cents",
            text=f"Verified total: {_euros(fresh.total_cents)}.",
        )
        return _packet("verified", report=fresh, facts=(fact,))
    try:
        facts = tuple(
            _violation_fact(room, plan, context, fresh, index)
            for index in range(len(fresh.violations))
        )
    except (KeyError, ValueError):
        return _packet("unavailable", "unsupported_finding")
    return _packet("rejected", report=fresh, facts=facts)


def _solve_conflict_fact(violation: Violation, index: int) -> ExplanationFact:
    """Render a backend-proven selection/fixed-placement fact, not a trial rejection."""
    code = violation.code
    value, unit = None, None
    text = _QUALITATIVE[code]
    if not violation.items:
        text = {
            "DOOR_SWING_BLOCKED": "A fixed part of the room blocks the reserved door swing.",
            "WINDOW_BLOCKED": "A fixed obstacle blocks the inward window swing.",
        }.get(code, text)
    cm, cents = violation.amount_cm, violation.amount_cents
    if code == "OVER_BUDGET" and cents is not None and cm is None and cents > 0:
        value, unit = cents, "cents"
        text = f"Over budget by {_euros(cents)}."
    elif cm is not None and cents is None and cm > 0:
        value, unit = cm, "cm"
        if code in _SEPARATION_CODES:
            text += f" Minimum axis-aligned separation for this conflict: {cm} cm (rounded up)."
        elif code in _HEIGHT_CODES:
            text += f" Required height exceeds the available height by {cm} cm (rounded up)."
        elif code == "OUT_OF_ROOM":
            text = f"The item envelope exceeds the room bounds by at least {cm} cm."
        elif code == "NO_WALKWAY":
            text = f"The entrance is {cm} cm narrower than the required access route."
        else:
            # CLEARANCE_BLOCKED can be horizontal or vertical: retain a qualitative
            # fact until the producer supplies an unambiguous measurement kind.
            value, unit = None, None
    elif cm is not None or cents is not None:
        raise ValueError("unsupported conflict measurement")
    return ExplanationFact(
        template_id="solve_" + code.lower(),
        source="solve_conflict",
        violation_index=index,
        code=code,
        items=tuple(violation.items),
        target=violation.target,
        value=value,
        unit=unit,
        text=text,
    )


def render_solve_explanation(
    room: Room, context: VerificationContext, result: SolveResult
) -> Explanation:
    """Keep solve outcomes distinct; never reuse an unreleased candidate's amounts.

    SolveResult must come from the backend. Revalidation checks structure, not the
    authenticity of a solver's infeasibility claim. No arbitrary reason is displayed.
    """
    try:
        result = SolveResult.model_validate(result.model_dump(warnings="none"))
    except (ValidationError, AttributeError, TypeError, ValueError):
        return _packet("unavailable", "invalid_result")
    if result.status != "verified":
        try:
            facts = tuple(_solve_conflict_fact(v, i) for i, v in enumerate(result.conflicts))
        except (KeyError, ValueError):
            return _packet("unavailable", "unsupported_finding")
        return _packet(result.status, facts=facts)
    assert result.plan is not None and result.report is not None
    return render_verification_explanation(room, result.plan, context, result.report)
