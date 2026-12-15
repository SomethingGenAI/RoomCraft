"""Select and derive reviewed human-use bed profiles."""

import re
from collections.abc import Sequence

from roomcraft_schema.catalogue import (
    BedAccessProfile,
    CataloguePolicy,
    CatalogueProduct,
    DerivedClearance,
    EligibilityIssue,
    SingleBedAccessProfile,
)
from roomcraft_schema.checking import AccessSide

# Only explicit, affirmative user instructions can select a one-person profile.
# Never infer occupancy from the bed width, a wall preference or model output.
_BED_ACCESS = re.compile(
    r"(?:actually,? )?(?:please )?(?:i (?:only )?(?:need|want) )?"
    r"(?:bed access:?|(?:(?:a \w+ and )?a bed with )?access(?: to (?:my|the) bed)?) "
    r"(?:only )?(?:(?:on|from|to) )?(?:the )?(left|right|one|either|both)"
    r"(?:[- ]sides?)?(?: of (?:my|the) bed)?(?: only)?"
)


def requested_bed_access(wishes: Sequence[str]) -> tuple[BedAccessProfile, ...]:
    """A newer bed-access request supersedes any earlier one-sided permission."""
    for wish in reversed(wishes):
        for clause in reversed(re.split(r"[.!;\n]", wish.casefold())):
            text = " ".join(clause.split())
            match = _BED_ACCESS.fullmatch(text)
            # A correction like "I need access on both sides" can omit "bed".
            if match and match[1] == "both":
                return ("catalogue_default",)
            if not re.search(r"\bbed\b", text):
                continue
            if not match:
                # An unclear access request cannot renew one-sided permission.
                if re.search(r"\b(access|accessible|clearance|both sides)\b", text):
                    return ("catalogue_default",)
                continue
            side = match[1]
            if side in ("either", "one"):
                return ("single_left", "single_right")
            return ("single_left",) if side == "left" else ("single_right",)
    return ("catalogue_default",)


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
