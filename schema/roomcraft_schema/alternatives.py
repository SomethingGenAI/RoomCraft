"""Backend results for style-ranked replacements that reduce the delivered total."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field, StrictInt, model_validator

from .checking import CheckReport, VerificationContext
from .common import Id, StrictModel
from .embeddings import FiniteFloat
from .solving import SolveLimits, SolveResult


class AlternativeSearchLimits(StrictModel):
    max_results: Annotated[StrictInt, Field(ge=1, le=20)]
    max_products: Annotated[
        StrictInt, Field(ge=1, le=500, description="Maximum products submitted to placement.")
    ]
    solve: SolveLimits


class SizeDifference(StrictModel):
    """Replacement minus original dimensions; positive means larger."""

    w_cm: StrictInt
    d_cm: StrictInt
    height_cm: StrictInt


class CheaperAlternative(StrictModel):
    product_id: Id
    cosine_similarity: Annotated[FiniteFloat, Field(ge=-1, le=1)]
    delivered_savings_cents: Annotated[StrictInt, Field(ge=1)]
    unit_price_difference_cents: StrictInt
    size_difference: SizeDifference
    result: SolveResult
    # Backend-owned context for this exact replacement. Never accept it back from a client
    # as authority; the API reconstructs facts from current catalogue and user state.
    context: VerificationContext

    @model_validator(mode="after")
    def _verified_only(self) -> CheaperAlternative:
        if self.result.status != "verified":
            raise ValueError("an offered alternative must be independently verified")
        return self


class AlternativeAttempt(StrictModel):
    product_id: Id
    outcome: str
    reason: str | None = None
    report: CheckReport | None = None
    solver_candidates: Annotated[StrictInt, Field(ge=0)] = 0
    elapsed_s: Annotated[float, Field(ge=0, allow_inf_nan=False)] = 0


class AlternativeSearchResult(StrictModel):
    status: Literal["complete", "limited", "invalid_input", "error"]
    reason: str
    source_report: CheckReport | None = None
    alternatives: list[CheaperAlternative] = Field(default_factory=list)
    attempts: list[AlternativeAttempt] = Field(default_factory=list)
    excluded: dict[Id, str] = Field(default_factory=dict)
    elapsed_s: Annotated[float, Field(ge=0, allow_inf_nan=False)]

    @model_validator(mode="after")
    def _source_and_savings(self) -> AlternativeSearchResult:
        if self.status in {"invalid_input", "error"} and self.alternatives:
            raise ValueError("failed searches must not release alternatives")
        if self.status in {"complete", "limited"} and (
            self.source_report is None or not self.source_report.passed
        ):
            raise ValueError("successful searches require a verified source plan")
        for option in self.alternatives:
            if self.source_report is None or option.delivered_savings_cents != (
                self.source_report.total_cents - option.result.report.total_cents
            ):
                raise ValueError("savings must match the independently verified totals")
        return self
