"""Bounded placement results. Only independently verified candidates are released."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field, StrictInt, model_validator

from .checking import CheckReport, InputIssue
from .common import Id, StrictModel
from .feng_shui import FengShuiReport, FengShuiRoomReport
from .plan import Plan, Violation, ViolationCode

SolveStatus = Literal["verified", "infeasible", "timeout", "search_limit", "invalid_input", "error"]


class SolveLimits(StrictModel):
    """Runtime settings supplied by code, never by an agent proposal."""

    time_limit_s: Annotated[float, Field(gt=0, allow_inf_nan=False)] | None
    search_time_limit_s: Annotated[float, Field(gt=0, allow_inf_nan=False)] | None = Field(
        default=None, description="Optional placement search limit before independent verification."
    )
    max_candidates: Annotated[StrictInt, Field(ge=1)]
    max_recovery_candidates: Annotated[StrictInt, Field(ge=0)] = Field(
        default=0,
        description=(
            "Additional candidates shared by recovery revisions only. The initial solve keeps "
            "max_candidates; all revisions share the same overall time limit and a total of "
            "max_candidates + max_recovery_candidates. Standalone solves ignore this allowance."
        ),
    )
    recovery_round_candidates: list[Annotated[StrictInt, Field(ge=1)]] | None = Field(
        default=None,
        min_length=3,
        max_length=3,
        description=(
            "Optional candidate caps for recovery rounds 1, 2 and 3. Each is also bounded by "
            "the remaining total candidate allowance. When supplied, each solve receives an "
            "equal share of the remaining time across remaining solve rounds, and a substitution "
            "adapter receives half the remaining time to leave time for verification. Omit for "
            "the legacy shared-budget behavior. Standalone solves ignore this schedule."
        ),
    )
    random_seed: Annotated[StrictInt, Field(ge=0, le=2_147_483_647)] = 0
    num_workers: Annotated[StrictInt, Field(ge=1, le=16)] = 1


class SolveResult(StrictModel):
    status: SolveStatus
    plan: Plan | None = None
    report: CheckReport | None = None
    feng_shui: FengShuiReport | FengShuiRoomReport | None = None
    attempts: Annotated[StrictInt, Field(ge=0)]
    elapsed_s: Annotated[float, Field(ge=0, allow_inf_nan=False)]
    reason: str
    conflicts: list[Violation] = Field(
        default_factory=list,
        description=(
            "Proven selection or fixed-placement conflicts, independent of an arbitrary trial. "
            "Empty when no measured cause was established; report describes checked placements."
        ),
    )
    grid_search_attempted: bool = Field(
        default=False,
        description="A bounded grid-aligned feasibility search followed a failed walkway check.",
    )
    rejected_candidates: Annotated[StrictInt, Field(ge=0)] = 0
    first_candidate_rejection: CheckReport | None = None
    candidate_rejection_codes: dict[ViolationCode, Annotated[StrictInt, Field(ge=1)]] = Field(
        default_factory=dict
    )

    @model_validator(mode="after")
    def _only_release_verified_plan(self) -> SolveResult:
        if self.conflicts and self.status != "infeasible":
            raise ValueError("proven conflicts require an infeasible result")
        if bool(self.rejected_candidates) != (self.first_candidate_rejection is not None):
            raise ValueError("candidate rejection count and first report must agree")
        if self.first_candidate_rejection is not None and self.first_candidate_rejection.passed:
            raise ValueError("first rejected candidate cannot have a passed report")
        if self.status == "verified":
            if self.plan is None or self.report is None or not self.report.passed:
                raise ValueError("verified outcome requires a plan and a passed independent report")
        elif self.plan is not None:
            raise ValueError("failed or incomplete solve must not release a plan")
        if self.feng_shui is not None:
            if self.status != "verified" or self.report is None:
                raise ValueError("spatial scoring requires a verified final layout")
            if (self.feng_shui.input_hash, self.feng_shui.context_hash) != (
                self.report.input_hash,
                self.report.context_hash,
            ):
                raise ValueError("spatial scoring must match the verification inputs")
        return self


class RecoveryFeedback(StrictModel):
    """Facts for a backend substitution adapter, not permission to relax constraints."""

    revision_round: Annotated[StrictInt, Field(ge=0, le=3)]
    reason: str
    violations: list[Violation]
    input_issues: list[InputIssue]
    protected_item_ids: list[Id]
    removable_item_ids: list[Id]
    remaining_time_s: Annotated[float, Field(ge=0, allow_inf_nan=False)] | None = Field(
        description=(
            "Unused request time in result feedback; the adapter's maximum time allowance "
            "when invoking substitution, narrowed by scheduled recovery to reserve solve time."
        )
    )
    remaining_candidates: Annotated[StrictInt, Field(ge=0)] = Field(
        description=(
            "Unused total candidates in result feedback; capped to the next solve round's "
            "allowance when invoking a scheduled substitution adapter."
        )
    )


class RevisionAttempt(StrictModel):
    revision_round: Annotated[StrictInt, Field(ge=0, le=3)]
    resolved_by: Literal["initial", "rule", "agent"]
    removed_item_id: Id | None = None
    result: SolveResult


class RecoveryResult(StrictModel):
    """Ordered K2 evidence; no result claims that a model was called when none was."""

    status: Literal["verified", "needs_substitution", "revision_limit", "stopped"]
    attempts: list[RevisionAttempt] = Field(min_length=1, max_length=4)
    feedback: RecoveryFeedback
    elapsed_s: Annotated[float, Field(ge=0, allow_inf_nan=False)]

    @model_validator(mode="after")
    def _ordered_revisions(self) -> RecoveryResult:
        for index, attempt in enumerate(self.attempts):
            if attempt.revision_round != index:
                raise ValueError("revision history must start at zero and have no gaps")
            if (index == 0) != (attempt.resolved_by == "initial"):
                raise ValueError("only round zero may be the initial attempt")
            if (attempt.resolved_by == "rule") != (attempt.removed_item_id is not None):
                raise ValueError("rule revisions must identify the removed optional item")
        if (self.status == "verified") != (self.attempts[-1].result.status == "verified"):
            raise ValueError("recovery status must reflect the final solve outcome")
        return self
