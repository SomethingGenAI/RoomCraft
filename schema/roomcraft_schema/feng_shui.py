"""Optional confirmed spatial preferences; never fit or release authority."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field, StrictBool, StrictInt, model_validator

from .common import Cm, Id, Rotation, StrictModel

FengShuiProfile = Literal["spatial-bedroom-v1"]
FengShuiRuleId = Literal[
    "solid_headboard_support", "avoid_headboard_window", "avoid_foot_door_alignment"
]
FengShuiObjectiveMode = Literal[
    "spatial_soft_objective", "grid_feasibility_without_soft_objective", "recheck_only"
]


class FengShuiBed(StrictModel):
    """User-designated bed/headboard edge, bound to the confirmed source version."""

    item_id: Id
    product_id: Id | None = None
    owned_item_id: Id | None = None
    catalogue_snapshot: str | None = Field(default=None, min_length=1)
    room_revision: Annotated[StrictInt, Field(ge=1)] | None = None
    headboard_side: Literal["front", "left", "back", "right"] | None = None
    semantics_confirmed: StrictBool = False

    @model_validator(mode="after")
    def _one_identity(self) -> FengShuiBed:
        if (self.product_id is None) == (self.owned_item_id is None):
            raise ValueError("a bed target requires exactly one product or owned identity")
        if self.product_id is not None and self.room_revision is not None:
            raise ValueError("catalogue bed confirmation uses a catalogue snapshot")
        if self.owned_item_id is not None and self.catalogue_snapshot is not None:
            raise ValueError("owned bed confirmation uses a room revision")
        return self


class FengShuiConfig(StrictModel):
    profile: FengShuiProfile = "spatial-bedroom-v1"
    beds: list[FengShuiBed] = Field(default_factory=list)

    @model_validator(mode="after")
    def _unique_targets(self) -> FengShuiConfig:
        ids = [bed.item_id for bed in self.beds]
        if len(ids) != len(set(ids)):
            raise ValueError("bed target item ids must be unique")
        return self


class FengShuiFacts(StrictModel):
    """Measured geometry; missing semantics leaves the measurements absent."""

    headboard_direction: Rotation | None = None
    edge_length_cm: Cm | None = None
    minimum_wall_gap_cm: Cm | None = None
    maximum_opening_overlap_cm: Cm | None = None
    wall_ids: list[Annotated[StrictInt, Field(ge=0)]] = Field(default_factory=list)
    opening_ids: list[Id] = Field(default_factory=list)
    support_gap_limit_cm: Literal[5] = 5


class FengShuiRuleResult(StrictModel):
    item_id: Id
    rule_id: FengShuiRuleId
    status: Literal["satisfied", "unsatisfied", "not_assessed"]
    reason: str
    weight: Annotated[StrictInt, Field(ge=1, le=3)]
    source_ids: list[str]
    facts: FengShuiFacts


class FengShuiReport(StrictModel):
    """Soft preferences for a checked layout, separate from hard verification."""

    profile: FengShuiProfile
    input_hash: str
    context_hash: str
    objective_mode: FengShuiObjectiveMode
    rules: list[FengShuiRuleResult]
    satisfied: Annotated[StrictInt, Field(ge=0)]
    unsatisfied: Annotated[StrictInt, Field(ge=0)]
    not_assessed: Annotated[StrictInt, Field(ge=0)]
    weighted_penalty: Annotated[StrictInt, Field(ge=0)]
    limitations: list[str]

    @model_validator(mode="after")
    def _counts(self) -> FengShuiReport:
        for status in ("satisfied", "unsatisfied", "not_assessed"):
            if getattr(self, status) != sum(r.status == status for r in self.rules):
                raise ValueError("rule counts must match the individual results")
        if self.weighted_penalty != sum(r.weight for r in self.rules if r.status == "unsatisfied"):
            raise ValueError("penalty must match assessed unsatisfied rules")
        return self
