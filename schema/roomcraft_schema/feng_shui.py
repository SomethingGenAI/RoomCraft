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


FengShuiRole = Literal[
    "bed",
    "desk",
    "chair",
    "sofa",
    "stool",
    "coffee_table",
    "side_table",
    "open_storage_table",
    "storage",
    "mirror",
    "floor_lamp",
]
FengShuiSide = Literal["front", "left", "back", "right"]
FengShuiRoomRuleId = Literal[
    "clear_entrance",
    "headboard_support",
    "headboard_away_from_window",
    "feet_away_from_door",
    "entrance_in_front",
    "away_from_door_line",
    "sofa_back_support",
    "chair_at_desk",
    "seating_faces_together",
    "coffee_table_near_seating",
    "side_table_beside",
    "storage_contents",
    "mirror_reflection",
    "lighting_quality",
    "role_confirmation",
]
FengShuiRelationKind = Literal[
    "desk_chair",
    "conversation",
    "coffee_table_seating",
    "side_table_support",
]


class FengShuiTarget(StrictModel):
    """Confirmed use of one current item; no role or human gaze inferred from its name."""

    item_id: Id
    product_id: Id | None = None
    owned_item_id: Id | None = None
    catalogue_snapshot: str | None = Field(default=None, min_length=1)
    room_revision: Annotated[StrictInt, Field(ge=1)] | None = None
    role: FengShuiRole
    semantics_confirmed: StrictBool = False
    support_side: FengShuiSide | None = None
    facing_side: FengShuiSide | None = None
    use_side: FengShuiSide | None = None

    @model_validator(mode="after")
    def _identity(self) -> FengShuiTarget:
        if (self.product_id is None) == (self.owned_item_id is None):
            raise ValueError("a spatial target requires exactly one product or owned identity")
        if self.product_id is not None and self.room_revision is not None:
            raise ValueError("catalogue confirmation uses a catalogue snapshot")
        if self.owned_item_id is not None and self.catalogue_snapshot is not None:
            raise ValueError("owned confirmation uses a room revision")
        return self


class FengShuiRelationship(StrictModel):
    """An explicit functional pairing, never an inferred nearest neighbour."""

    kind: FengShuiRelationKind
    item_id: Id
    target_item_id: Id
    confirmed: StrictBool = False

    @model_validator(mode="after")
    def _different_items(self) -> FengShuiRelationship:
        if self.item_id == self.target_item_id:
            raise ValueError("a relationship needs two different items")
        return self


class FengShuiRoomPolicy(StrictModel):
    """Provisional layout preferences, not sourced standards or hard access limits."""

    id: Literal["roomcraft-spatial-room-v2"] = "roomcraft-spatial-room-v2"
    support_gap_cm: Annotated[StrictInt, Field(ge=0, le=100)] = 5
    desk_use_offset_cm: Annotated[StrictInt, Field(ge=0, le=100)] = 30
    entry_depth_cm: Annotated[StrictInt, Field(ge=0, le=500)] = 100
    desk_chair_max_gap_cm: Annotated[StrictInt, Field(ge=0, le=500)] = 80
    conversation_max_gap_cm: Annotated[StrictInt, Field(ge=0, le=1000)] = 250
    coffee_gap_min_cm: Annotated[StrictInt, Field(ge=0, le=500)] = 40
    coffee_gap_max_cm: Annotated[StrictInt, Field(ge=0, le=500)] = 60
    side_table_max_gap_cm: Annotated[StrictInt, Field(ge=0, le=500)] = 40

    @model_validator(mode="after")
    def _ordered_gaps(self) -> FengShuiRoomPolicy:
        if self.coffee_gap_min_cm > self.coffee_gap_max_cm:
            raise ValueError("minimum table gap exceeds maximum table gap")
        return self


class FengShuiRoomConfig(StrictModel):
    """Optional role-aware spatial profile. Existing bedroom-v1 remains a separate contract."""

    profile: Literal["spatial-room-v2"] = "spatial-room-v2"
    targets: list[FengShuiTarget] = Field(default_factory=list)
    relationships: list[FengShuiRelationship] = Field(default_factory=list)
    policy: FengShuiRoomPolicy = Field(default_factory=FengShuiRoomPolicy)

    @model_validator(mode="after")
    def _unique_targets_and_pairs(self) -> FengShuiRoomConfig:
        ids = [target.item_id for target in self.targets]
        if len(set(ids)) != len(ids):
            raise ValueError("spatial target item ids must be unique")
        pairs = [
            (r.kind, *sorted((r.item_id, r.target_item_id)))
            if r.kind == "conversation"
            else (r.kind, r.item_id, r.target_item_id)
            for r in self.relationships
        ]
        if len(set(pairs)) != len(pairs):
            raise ValueError("spatial relationships must be unique")
        return self


class FengShuiRoomFacts(StrictModel):
    role: FengShuiRole | None = None
    related_item_id: Id | None = None
    direction: Rotation | None = None
    gap_cm: Cm | None = None
    minimum_gap_cm: Cm | None = None
    maximum_gap_cm: Cm | None = None
    wall_ids: list[Annotated[StrictInt, Field(ge=0)]] = Field(default_factory=list)
    opening_ids: list[Id] = Field(default_factory=list)


class FengShuiRoomRuleResult(StrictModel):
    item_id: Id
    rule_id: FengShuiRoomRuleId
    title: str
    status: Literal["satisfied", "unsatisfied", "not_assessed"]
    reason: str
    weight: Annotated[StrictInt, Field(ge=1, le=3)]
    source_ids: list[str]
    facts: FengShuiRoomFacts


class FengShuiRoomReport(StrictModel):
    profile: Literal["spatial-room-v2"] = "spatial-room-v2"
    input_hash: str
    context_hash: str
    objective_mode: FengShuiObjectiveMode
    policy: FengShuiRoomPolicy
    rules: list[FengShuiRoomRuleResult]
    satisfied: Annotated[StrictInt, Field(ge=0)]
    unsatisfied: Annotated[StrictInt, Field(ge=0)]
    not_assessed: Annotated[StrictInt, Field(ge=0)]
    weighted_penalty: Annotated[StrictInt, Field(ge=0)]
    limitations: list[str]

    @model_validator(mode="after")
    def _counts(self) -> FengShuiRoomReport:
        for status in ("satisfied", "unsatisfied", "not_assessed"):
            if getattr(self, status) != sum(r.status == status for r in self.rules):
                raise ValueError("rule counts must match the individual results")
        if self.weighted_penalty != sum(r.weight for r in self.rules if r.status == "unsatisfied"):
            raise ValueError("penalty must match assessed unsatisfied rules")
        return self
