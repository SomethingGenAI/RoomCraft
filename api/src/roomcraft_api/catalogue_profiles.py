"""Derive reviewed human-use bed profiles after normal catalogue eligibility checks."""

from roomcraft_schema.catalogue import (
    CataloguePolicy,
    CatalogueProduct,
    DerivedClearance,
    EligibilityIssue,
    SingleBedAccessProfile,
)
from roomcraft_schema.checking import AccessSide


def apply_bed_access_profile(
    product: CatalogueProduct,
    policy: CataloguePolicy,
    clearance: DerivedClearance,
    profile: SingleBedAccessProfile,
) -> tuple[DerivedClearance, list[AccessSide], EligibilityIssue | None]:
    """Remove only an unused, explicitly reviewed fixed-bed human approach allowance.

    Called by the compiler only after current approvals, source, complete assembly and
    commerce pass. The capability is part of that product's reviewable content. It
    establishes mechanically fixed sides; category or a client's zero never does.
    """
    data = product.clearance
    heuristic_id = "fixed_bed_long_side_approach_v1"
    rule = policy.heuristics.get(heuristic_id)
    if (
        profile not in product.allowed_bed_access_profiles
        or profile not in policy.allowed_bed_access_profiles
        or product.category != "bed"
        or product.installation != "freestanding"
        or product.complete_for_use is not True
        or product.assembly is None
        or set(product.access_sides) != {"left", "right"}
        or data is None
        or data.method != "no_motion"
        or data.side_heuristic_ids != {"left": heuristic_id, "right": heuristic_id}
        or set(data.other_sides_cm) != {"back"}
        or rule is None
        or rule.method != "fixed_allowance"
        or "bed" not in rule.categories
        or rule.allowance_cm != 80
    ):
        return (
            clearance,
            list(product.access_sides),
            EligibilityIssue(
                field="bed_access_profile",
                code="UNSUPPORTED",
                detail="This exact fixed-bed recipe and policy do not authorize the requested "
                "one-person access profile without reducing source mechanics.",
            ),
        )
    active: AccessSide = "left" if profile == "single_left" else "right"
    inactive = "right" if active == "left" else "left"
    derived = clearance.model_copy(deep=True)
    derived.other_sides_cm[inactive] = 0
    del derived.side_heuristic_ids[inactive]
    return derived, [active], None
