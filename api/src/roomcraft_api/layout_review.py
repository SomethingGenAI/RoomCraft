"""Optional design feedback for a verified layout with a fixed set of furniture."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from math import hypot

from roomcraft_schema import CatalogueFile, CatalogueItem, Plan, Preference, Room, SolveLimits
from roomcraft_schema.checking import CheckReport, VerificationContext
from roomcraft_schema.common import footprint
from roomcraft_solver.checker import report_is_current
from roomcraft_solver.placement import solve_layout

from .llm_client import (
    LLMConfigError,
    LLMDeadlineError,
    LLMRequestError,
    LLMResult,
    LLMSpendLimitError,
    LLMUnavailableError,
)
from .llm_tasks import LLMOutputError, TextGenerator, review_layout

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ReviewedLayout:
    plan: Plan
    report: CheckReport
    rationale: str | None = None
    generation: LLMResult | None = None
    failed_requests: int = 0


def _preference_cost(
    preference: Preference, plan: Plan, room: Room, sizes: dict[str, tuple[int, int]]
) -> float:
    """Compare the geometry of the same requested relationship in two verified layouts."""
    positions = {placement.item: placement for placement in plan.placements}

    def centre(item_id: str) -> tuple[float, float]:
        p = positions[item_id]
        width, depth = footprint(*sizes[item_id], p.rotation)
        return p.x_cm + width / 2, p.y_cm + depth / 2

    position = positions[preference.item]
    cx, cy = centre(preference.item)
    if preference.type == "against_wall":
        width, depth = footprint(*sizes[preference.item], position.rotation)
        return min(
            max(0, min(a.x_cm, b.x_cm) - position.x_cm - width, position.x_cm - max(a.x_cm, b.x_cm))
            + max(
                0, min(a.y_cm, b.y_cm) - position.y_cm - depth, position.y_cm - max(a.y_cm, b.y_cm)
            )
            for a, b in room.walls()
        )

    target = preference.target
    if target in positions:
        tx, ty = centre(target)
    elif opening := next((opening for opening in room.openings if opening.id == target), None):
        a, b = room.walls()[opening.wall]
        dx, dy = b.x_cm - a.x_cm, b.y_cm - a.y_cm
        fraction = (opening.offset_cm + opening.width_cm / 2) / hypot(dx, dy)
        tx, ty = a.x_cm + fraction * dx, a.y_cm + fraction * dy
    else:
        obstacle = next(obstacle for obstacle in room.obstacles if obstacle.id == target)
        tx, ty = obstacle.x_cm + obstacle.w_cm / 2, obstacle.y_cm + obstacle.d_cm / 2
    dx, dy = tx - cx, ty - cy
    distance = abs(dx) + abs(dy)
    if preference.type == "near":
        return distance
    if preference.type == "far_from":
        return -distance
    outside_cone = {
        0: abs(dx) - dy,
        90: abs(dy) + dx,
        180: abs(dx) + dy,
        270: abs(dy) - dx,
    }
    return max(0, outside_cone[position.rotation])


def review_verified_layout(
    client: TextGenerator,
    room: Room,
    room_summary: dict[str, object],
    user_wish: str,
    catalogue: CatalogueFile,
    plan: Plan,
    report: CheckReport,
    context: VerificationContext,
    limits: SolveLimits,
    *,
    deadline: float | None = None,
) -> ReviewedLayout:
    # This optional reviewer only compares its original four relationships.
    # Keep main's newer preferences intact rather than guessing a different score.
    supported = {"against_wall", "near", "far_from", "facing"}
    if any(p.type not in supported or p.wall_side is not None for p in plan.preferences):
        return ReviewedLayout(plan, report)
    products = {product.id: product for product in catalogue.products}
    owned = {item.id: item for item in room.owned_items}
    furniture: list[dict[str, object]] = []
    sizes: dict[str, tuple[int, int]] = {}
    movable_ids: set[str] = set()
    for item in plan.items:
        if isinstance(item, CatalogueItem):
            product = products[item.product_id]
            facts, label, mode = item.snapshot, product.title, "fixed" if item.pinned else "movable"
        else:
            facts = owned[item.owned_item_id]
            label, mode = facts.label, facts.mode
        if mode != "fixed":
            movable_ids.add(item.id)
        sizes[item.id] = (facts.w_cm, facts.d_cm)
        furniture.append(
            {
                "id": item.id,
                "label": label,
                "mode": mode,
                "w_cm": facts.w_cm,
                "d_cm": facts.d_cm,
                "height_cm": facts.height_cm,
            }
        )
    layout = {
        "room": room_summary,
        "furniture": furniture,
        "placements": [placement.model_dump(mode="json") for placement in plan.placements],
        "preferences": [preference.model_dump(mode="json") for preference in plan.preferences],
    }
    try:
        review, generation = review_layout(client, layout, user_wish, deadline=deadline)
    except LLMOutputError as exc:
        logger.info("layout_review state=invalid_or_late_reply")
        return ReviewedLayout(plan, report, generation=exc.result)
    except (
        LLMConfigError,
        LLMDeadlineError,
        LLMRequestError,
        LLMSpendLimitError,
        LLMUnavailableError,
    ) as exc:
        logger.info("layout_review state=unavailable error=%s", type(exc).__name__)
        return ReviewedLayout(plan, report, failed_requests=getattr(exc, "requests_sent", 0))

    fallback = ReviewedLayout(plan, report, generation=generation)
    if review.preference is None:
        logger.info("layout_review state=kept")
        return ReviewedLayout(plan, report, review.rationale, generation)

    preference = Preference.model_validate(review.preference.model_dump() | {"weight": 3})
    if preference.type not in supported or preference.wall_side is not None:
        return fallback
    targets = sizes.keys() | {feature.id for feature in [*room.openings, *room.obstacles]}
    if (
        preference.item not in movable_ids
        or preference.item == preference.target
        or (preference.target is not None and preference.target not in targets)
    ):
        return fallback
    if _preference_cost(preference, plan, room, sizes) == 0 and preference.type in {
        "against_wall",
        "facing",
    }:
        return fallback  # The proposed relation is already satisfied.

    def key(p: Preference) -> tuple[str, str, str | None]:
        return p.item, p.type, p.target

    preferences = list(plan.preferences)
    for index, existing in enumerate(preferences):
        if key(existing) == key(preference):
            if existing.weight > preference.weight:
                preference = existing
            preferences[index] = preference
            break
    else:
        preferences.append(preference)
    proposed = plan.model_copy(update={"preferences": preferences})
    if deadline is not None:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return fallback
        limits = limits.model_copy(update={"time_limit_s": remaining})

    revised = solve_layout(
        room,
        proposed,
        context,
        limits,
        previous_placements=plan.placements,
        product_categories={product.id: product.category for product in catalogue.products},
    )
    if (
        revised.status != "verified"
        or revised.plan is None
        or revised.report is None
        or not revised.report.passed
        or not report_is_current(revised.report, room, revised.plan, context)
        or _preference_cost(preference, revised.plan, room, sizes)
        >= _preference_cost(preference, plan, room, sizes)
        or any(
            _preference_cost(p, revised.plan, room, sizes) > _preference_cost(p, plan, room, sizes)
            for p in plan.preferences
            if p.weight >= 4
        )
    ):
        logger.info("layout_review state=original_retained")
        return fallback
    logger.info("layout_review state=verified_revision")
    return ReviewedLayout(revised.plan, revised.report, review.rationale, generation)
