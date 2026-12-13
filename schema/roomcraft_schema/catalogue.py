"""Catalogue candidates and evidence. Presence in a file never implies solver eligibility."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import (
    AwareDatetime,
    Field,
    HttpUrl,
    SerializerFunctionWrapHandler,
    StrictBool,
    StrictInt,
    model_serializer,
    model_validator,
)

from .checking import AccessSide
from .commerce import DeliveryContext, DeliveryRule
from .common import Cm, Id, StrictModel
from .plan import ProductSnapshot

DecimalText = Annotated[str, Field(pattern=r"^[0-9]{1,9}([.][0-9]{1,6})?$")]


class Evidence(StrictModel):
    url: HttpUrl
    observed_at: AwareDatetime
    locator: str = Field(min_length=1)
    excerpt: str = Field(
        min_length=1,
        max_length=4000,
        description="Untrusted source text; never executable instructions.",
    )


class Approval(StrictModel):
    """An assertion from the catalogue review process, not an agent tool argument.

    A hash binds the assertion to the exact content reviewed. It is not a signature;
    the import/API boundary must control who can supply approval records.
    """

    content_hash: str = Field(pattern=r"^sha256:[0-9a-f]{64}$")
    reviewed_by: str = Field(min_length=1)
    reviewed_at: AwareDatetime
    rationale: str = Field(min_length=1)


class SourceLength(StrictModel):
    value: DecimalText
    unit: Literal["mm", "cm", "m"]


class DimensionsEvidence(StrictModel):
    width: SourceLength
    depth: SourceLength
    height: SourceLength
    kind: Literal["assembled", "packaging"]
    evidence: Evidence


class PriceEvidence(StrictModel):
    amount: DecimalText
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    evidence: Evidence
    valid_from: AwareDatetime | None = None
    valid_until: AwareDatetime | None = Field(
        default=None, description="Exclusive end of a sourced price validity interval."
    )

    @model_validator(mode="after")
    def _valid_interval(self) -> PriceEvidence:
        if self.valid_from and self.valid_until and self.valid_from >= self.valid_until:
            raise ValueError("price validity must end after it starts")
        return self


class AvailabilityEvidence(StrictModel):
    state: Literal["available", "unavailable", "unknown"]
    postal_codes: list[str] = Field(default_factory=list)
    evidence: Evidence


class SourceMass(StrictModel):
    value: DecimalText
    unit: Literal["g", "kg"]


class PackageEvidence(StrictModel):
    dimensions: DimensionsEvidence
    weight: SourceMass
    quantity: Annotated[StrictInt, Field(ge=1)] = 1
    evidence: Evidence


class FulfilmentEvidence(StrictModel):
    reference_price: PriceEvidence | None = None
    surcharge: PriceEvidence | None = None
    packages: list[PackageEvidence] = Field(default_factory=list, max_length=100)
    packages_complete: StrictBool = Field(
        default=False,
        description="Source package enumeration is complete; product approval is still required.",
    )


class ClearanceEvidence(StrictModel):
    method: Literal[
        "measured",
        "no_motion",
        "door_leaf",
        "equal_leaves",
        "depth_ratio",
        "fixed_allowance",
        "motion_with_allowance",
    ] = Field(
        description="fixed_allowance asserts a source-reviewed mechanically fixed front plus "
        "assumed human-use space; motion_with_allowance adds an explicit source-reviewed "
        "mechanical upper bound to that policy's fixed human-use allowance. Neither method "
        "bounds unknown mechanism movement.",
    )
    extent: SourceLength | None = Field(
        default=None,
        description="For motion_with_allowance, the reviewed upper bound on mechanical extension "
        "beyond the complete closed assembly, distinct from human-use space. Explicit zero "
        "requires review establishing internally sliding motion with no external extension; "
        "missing or unknown motion is not zero.",
    )
    leaf_count: Annotated[StrictInt, Field(ge=1)] | None = None
    equal_leaves_confirmed: StrictBool = False
    heuristic_id: Id | None = None
    other_sides_cm: dict[Literal["left", "back", "right"], Cm] = Field(default_factory=dict)
    side_heuristic_ids: dict[Literal["left", "back", "right"], Id] = Field(
        default_factory=dict,
        description="Policy use allowance for a side without a direct measurement. A fixed "
        "allowance requires source-reviewed no-motion construction on that side.",
    )
    evidence: Evidence

    @model_validator(mode="after")
    def _fixed_front(self) -> ClearanceEvidence:
        if self.method == "fixed_allowance" and (
            self.extent is not None or self.leaf_count is not None or self.equal_leaves_confirmed
        ):
            raise ValueError("fixed human-use allowance cannot replace a mechanical derivation")
        if self.method == "motion_with_allowance":
            if self.extent is None or self.heuristic_id is None:
                raise ValueError("compound clearance requires a mechanical bound and use heuristic")
            if self.leaf_count is not None or self.equal_leaves_confirmed:
                raise ValueError("compound clearance cannot also derive a door leaf or leaf count")
        return self


class WallAnchoringEvidence(StrictModel):
    """Sourced final wall gaps and any additional permanent installed headroom.

    clearance_above preserves a known manufacturer minimum-ceiling requirement as
    its excess above assembled height. None records no additional installed limit;
    temporary assembly/tool workspace is outside the final-layout contract.
    """

    side: AccessSide
    min_gap: SourceLength
    max_gap: SourceLength
    clearance_above: SourceLength | None = None
    evidence: Evidence


class ClearanceHeuristic(StrictModel):
    id: Id
    method: Literal["equal_leaves", "depth_ratio", "fixed_allowance"]
    categories: list[Id] = Field(min_length=1)
    numerator: Annotated[StrictInt, Field(ge=1)] | None = None
    denominator: Annotated[StrictInt, Field(ge=1)] | None = None
    minimum_cm: Cm = Field(
        default=0, description="Explicit policy minimum for a depth-derived use allowance."
    )
    allowance_cm: Cm | None = Field(
        default=None,
        description="Explicit assumed human-use space on a source-reviewed mechanically fixed "
        "side, or the human term of motion_with_allowance. Only fixed_allowance rules use "
        "this field; unknown movement remains unknown.",
    )
    rationale: str = Field(min_length=1)
    validation_evidence: list[HttpUrl] = Field(min_length=1)

    @model_validator(mode="after")
    def _ratio(self) -> ClearanceHeuristic:
        has_ratio = self.numerator is not None and self.denominator is not None
        if self.method == "fixed_allowance":
            if self.allowance_cm is None:
                raise ValueError("fixed allowance requires explicit whole centimetres")
            if self.numerator is not None or self.denominator is not None or self.minimum_cm != 0:
                raise ValueError("fixed allowance does not take a ratio or depth minimum")
        elif self.allowance_cm is not None:
            raise ValueError("only fixed allowance takes allowance_cm")
        if self.method == "depth_ratio" and not has_ratio:
            raise ValueError("depth heuristic requires an explicit ratio")
        if self.method == "equal_leaves" and (
            self.numerator is not None or self.denominator is not None or self.minimum_cm != 0
        ):
            raise ValueError("equal-leaf derivation does not take a depth ratio")
        return self


BedAccessProfile = Literal["catalogue_default", "single_left", "single_right"]
SingleBedAccessProfile = Literal["single_left", "single_right"]


class CataloguePolicy(StrictModel):
    id: Id
    max_price_age_hours: Annotated[StrictInt, Field(ge=1)]
    max_availability_age_hours: Annotated[StrictInt, Field(ge=1)]
    max_delivery_age_hours: Annotated[StrictInt, Field(ge=1)]
    style_tags: list[Id] = Field(min_length=1)
    heuristics: dict[Id, ClearanceHeuristic] = Field(default_factory=dict)
    allowed_bed_access_profiles: list[SingleBedAccessProfile] = Field(default_factory=list)
    approval: Approval | None = None

    @model_validator(mode="after")
    def _keys(self) -> CataloguePolicy:
        if any(key != value.id for key, value in self.heuristics.items()):
            raise ValueError("heuristic keys must match their ids")
        if len(set(self.allowed_bed_access_profiles)) != len(self.allowed_bed_access_profiles):
            raise ValueError("bed access profiles must be unique")
        return self


class AssemblyPart(StrictModel):
    """Additional purchase, embedded in the parent product's content-bound review.

    This is not a standalone solver item. All facts, quantity and compatibility must be
    reviewed with the complete assembly. Parts cannot contain further assemblies.
    """

    product_id: Id
    retailer_id: Id
    variant_id: str = Field(min_length=1)
    title: str = Field(min_length=1, max_length=240)
    product_url: HttpUrl
    quantity: Annotated[StrictInt, Field(ge=1, le=100)]
    identity_evidence: Evidence
    dimensions: DimensionsEvidence
    price: PriceEvidence
    availability: AvailabilityEvidence
    use_evidence: list[Evidence] = Field(min_length=1, max_length=32)
    fulfilment: FulfilmentEvidence | None = None
    delivery_rule_id: Id | None = Field(
        default=None,
        description="Unknown delivery may be retained in research; it blocks assembly eligibility.",
    )
    delivery_rule_ids: list[Id] = Field(default_factory=list, max_length=100)

    @model_validator(mode="after")
    def _delivery_references(self) -> AssemblyPart:
        _check_delivery_references(self.delivery_rule_id, self.delivery_rule_ids)
        return self


class AssemblyEvidence(StrictModel):
    """One reviewed use configuration, including the base product and all required parts.

    Dimensions describe the complete usable assembly in the base product's axes. Source
    evidence must establish compatibility and the complete envelope; frame height alone
    or the sum of unrelated component heights does not establish it.
    """

    configuration: str = Field(min_length=1, max_length=160)
    dimensions: DimensionsEvidence
    parts: list[AssemblyPart] = Field(min_length=1, max_length=32)
    compatibility_evidence: list[Evidence] = Field(min_length=1, max_length=32)

    @model_validator(mode="after")
    def _unique_parts(self) -> AssemblyEvidence:
        ids = [p.product_id for p in self.parts]
        variants = [(p.retailer_id, p.variant_id) for p in self.parts]
        if len(set(ids)) != len(ids) or len(set(variants)) != len(variants):
            raise ValueError("assembly parts must be unique; use explicit quantities")
        return self


class CatalogueProduct(StrictModel):
    id: Id
    retailer_id: Id
    variant_id: str = Field(min_length=1)
    product_url: HttpUrl
    title: str = Field(min_length=1, max_length=240)
    configuration_note: str | None = Field(
        default=None,
        max_length=240,
        description="Reviewed use configuration or a material difference from the retailer image.",
    )
    category: Id | None = None
    style_tags: list[Id] = Field(default_factory=list)
    image_url: HttpUrl | None = None
    image_sha256: str | None = Field(default=None, pattern=r"^sha256:[0-9a-f]{64}$")
    identity_evidence: Evidence | None = None
    dimensions: DimensionsEvidence | None = None
    price: PriceEvidence | None = None
    availability: AvailabilityEvidence | None = None
    clearance: ClearanceEvidence | None = None
    access_sides: list[AccessSide] = Field(default_factory=list)
    allowed_bed_access_profiles: list[SingleBedAccessProfile] = Field(
        default_factory=list,
        description="Reviewed one-person access choices for this exact complete fixed bed. "
        "Only the unused human-use allowance may be removed; source mechanics stay enforced.",
    )
    access_evidence: Evidence | None = None
    complete_for_use: StrictBool | None = None
    required_component_ids: list[Id] = Field(default_factory=list)
    assembly: AssemblyEvidence | None = None
    installation: Literal["freestanding", "wall_anchored", "wall_mounted", "other"] | None = None
    wall_anchoring: WallAnchoringEvidence | None = None
    use_evidence: list[Evidence] = Field(
        default_factory=list,
        max_length=32,
        description="Source notes for component and installation review; not approval.",
    )
    fulfilment: FulfilmentEvidence | None = None
    delivery_rule_id: Id | None = None
    delivery_rule_ids: list[Id] = Field(
        default_factory=list,
        max_length=100,
        description="Explicit alternative exact-basket quote references. Use this list or the "
        "legacy single reference, never both. Selection must resolve a complete current quote.",
    )
    approval: Approval | None = None

    @model_validator(mode="after")
    def _delivery_references(self) -> CatalogueProduct:
        _check_delivery_references(self.delivery_rule_id, self.delivery_rule_ids)
        if len(set(self.allowed_bed_access_profiles)) != len(self.allowed_bed_access_profiles):
            raise ValueError("bed access profiles must be unique")
        if self.allowed_bed_access_profiles and self.category != "bed":
            raise ValueError("bed access profiles apply only to beds")
        return self


def _check_delivery_references(single: str | None, options: list[str]) -> None:
    if single is not None and options:
        raise ValueError("use a single delivery reference or quote options, not both")
    if len(options) != len(set(options)):
        raise ValueError("delivery quote references must be unique")


class CatalogueDelivery(StrictModel):
    id: Id
    rule: DeliveryRule | None = None
    evidence: Evidence
    approval: Approval | None = None

    @model_validator(mode="after")
    def _same_id(self) -> CatalogueDelivery:
        if self.rule is not None and self.rule.id != self.id:
            raise ValueError("delivery evidence must identify its rule")
        return self


class CatalogueFile(StrictModel):
    schema_version: Literal["1.0"]
    policy: CataloguePolicy
    products: list[CatalogueProduct]
    delivery_rules: list[CatalogueDelivery]

    @model_validator(mode="after")
    def _unique(self) -> CatalogueFile:
        for records in (self.products, self.delivery_rules):
            ids = [r.id for r in records]
            if len(ids) != len(set(ids)):
                raise ValueError("catalogue ids must be unique within each collection")
        variants = [(p.retailer_id, p.variant_id) for p in self.products]
        if len(variants) != len(set(variants)):
            raise ValueError("one exact retailer variant must not have multiple catalogue ids")
        return self


class EligibilityIssue(StrictModel):
    field: str
    code: Literal[
        "MISSING",
        "UNREVIEWED",
        "REVIEW_OUTDATED",
        "FUTURE_EVIDENCE",
        "STALE",
        "UNSUPPORTED",
        "UNAVAILABLE",
        "DESTINATION",
        "INCOMPLETE_PRODUCT",
        "INVALID_VALUE",
    ]
    detail: str


class DerivedClearance(StrictModel):
    front_cm: Cm
    other_sides_cm: dict[Literal["left", "back", "right"], Cm] = Field(default_factory=dict)
    side_heuristic_ids: dict[Literal["left", "back", "right"], Id] = Field(default_factory=dict)
    method: str
    assumed: bool
    heuristic_id: Id | None
    policy_id: Id
    source_url: HttpUrl


class ProductAssessment(StrictModel):
    product_id: Id
    eligible: bool
    issues: list[EligibilityIssue]
    clearance: DerivedClearance | None = None
    snapshot: ProductSnapshot | None = None
    access_sides: list[AccessSide] = Field(default_factory=list)

    @model_validator(mode="after")
    def _closed_gate(self) -> ProductAssessment:
        if self.eligible != (
            not self.issues and self.snapshot is not None and self.clearance is not None
        ):
            raise ValueError("eligible requires complete data and no eligibility issues")
        if not self.eligible and self.snapshot is not None:
            raise ValueError("ineligible products must not release solver snapshots")
        return self


class CatalogueQuoteOptions(StrictModel):
    """Current approved quote choices, deliberately not a resolved DeliveryContext."""

    rules: dict[Id, DeliveryRule]
    product_rule_ids: dict[Id, list[Id]]
    rejected: dict[Id, dict[Id, list[EligibilityIssue]]] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _references(self) -> CatalogueQuoteOptions:
        if any(key != rule.id for key, rule in self.rules.items()):
            raise ValueError("quote option keys must match their rule IDs")
        if any(
            rule.exact_basket is None or rule.limits is not None for rule in self.rules.values()
        ):
            raise ValueError(
                "quote options require complete exact flat quotes without package terms"
            )
        for ids in self.product_rule_ids.values():
            if not ids or len(ids) != len(set(ids)) or not set(ids).issubset(self.rules):
                raise ValueError("product quote options must name unique validated rules")
        return self


class CatalogueValidation(StrictModel):
    snapshot_id: str = Field(pattern=r"^sha256:[0-9a-f]{64}$")
    validated_at: AwareDatetime
    assessments: list[ProductAssessment]
    delivery: DeliveryContext
    quote_options: CatalogueQuoteOptions | None = None
    bed_access_profile: BedAccessProfile = "catalogue_default"

    @model_serializer(mode="wrap")
    def _preserve_default_records(self, handler: SerializerFunctionWrapHandler) -> dict:
        value = handler(self)
        if value.get("bed_access_profile") == "catalogue_default":
            value.pop("bed_access_profile", None)
        return value
