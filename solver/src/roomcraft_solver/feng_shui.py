"""Code-only spatial bedroom assessment, independent of hard fit acceptance."""

from __future__ import annotations

from roomcraft_schema import (
    CatalogueItem,
    CheckReport,
    DoorOpening,
    FengShuiBed,
    FengShuiFacts,
    FengShuiReport,
    FengShuiRoomConfig,
    FengShuiRoomReport,
    FengShuiRuleResult,
    Plan,
    Room,
    VerificationContext,
    WindowOpening,
)
from roomcraft_schema.feng_shui import FengShuiObjectiveMode

from .checker import report_is_current

HEADBOARD_GAP_CM = 5
# Application policy, not universal traditional measurements or weights.
OBJECTIVE_SCALE = 200
RULE_WEIGHTS = {
    "solid_headboard_support": 3,
    "avoid_headboard_window": 2,
    "avoid_foot_door_alignment": 1,
}
SOURCE_IDS = ["cho-bed-position-2021", "roomcraft-spatial-bedroom-v1"]
LOCAL_SIDE = {"front": 0, "left": 90, "back": 180, "right": 270}


def target_issue(
    bed: FengShuiBed, room: Room, plan: Plan, context: VerificationContext
) -> str | None:
    """Validate explicit semantics and source identity; never infer furniture function."""
    if any(a.x_cm != b.x_cm and a.y_cm != b.y_cm for a, b in room.walls()):
        return "This spatial advisory currently supports horizontal and vertical walls only."
    item = next((item for item in plan.items if item.id == bed.item_id), None)
    if item is None:
        return "Target item is absent from the final selection."
    if not bed.semantics_confirmed or bed.headboard_side is None:
        return "Bed role and local headboard side have not both been confirmed."
    if isinstance(item, CatalogueItem):
        if bed.product_id != item.product_id:
            return "Selected product differs from the confirmed bed identity."
        if bed.catalogue_snapshot != context.catalogue_snapshot:
            return "Catalogue snapshot differs from the confirmed bed semantics."
    else:
        if bed.owned_item_id != item.owned_item_id:
            return "Owned item differs from the confirmed bed identity."
        if bed.room_revision != room.revision:
            return "Room revision differs from the confirmed owned-bed semantics."
    return None


def _wall_geometry(
    room: Room, index: int, box: tuple[int, int, int, int]
) -> tuple[int, int, int, int, int]:
    """Outward direction, edge-to-wall gap, projected interval, wall length."""
    a, b = room.outline[index], room.outline[(index + 1) % len(room.outline)]
    x0, y0, x1, y1 = box
    if b.x_cm > a.x_cm:
        return 180, y0 - a.y_cm, x0 - a.x_cm, x1 - a.x_cm, b.x_cm - a.x_cm
    if b.y_cm > a.y_cm:
        return 270, a.x_cm - x1, y0 - a.y_cm, y1 - a.y_cm, b.y_cm - a.y_cm
    if b.x_cm < a.x_cm:
        return 0, a.y_cm - y1, a.x_cm - x1, a.x_cm - x0, a.x_cm - b.x_cm
    return 90, x0 - a.x_cm, a.y_cm - y1, a.y_cm - y0, a.y_cm - b.y_cm


def score_feng_shui(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    report: CheckReport,
    *,
    objective_mode: FengShuiObjectiveMode = "recheck_only",
) -> FengShuiReport | FengShuiRoomReport | None:
    """Assess a current backend-verified layout (also after accepted drag rechecks).

    Raises for a failed/stale hard report; callers must not reuse an old soft
    report after edits. An absent configuration returns None. Report hashes identify
    inputs, not authenticity: callers must use a backend-created CheckReport.
    """
    if context.feng_shui is None:
        return None
    if (
        not report.complete
        or not report.passed
        or not report_is_current(report, room, plan, context)
    ):
        raise ValueError("spatial scoring requires current successful independent verification")
    if isinstance(context.feng_shui, FengShuiRoomConfig):
        from .feng_shui_room import score_room_feng_shui

        return score_room_feng_shui(room, plan, context, report, objective_mode=objective_mode)
    results = []
    positions = {p.item: p for p in plan.placements}
    items = {i.id: i for i in plan.items}
    owned = {o.id: o for o in room.owned_items}
    for bed in context.feng_shui.beds:
        issue = target_issue(bed, room, plan, context)
        if issue is not None:
            results.extend(
                FengShuiRuleResult(
                    item_id=bed.item_id,
                    rule_id=rule,
                    status="not_assessed",
                    reason=issue,
                    weight=weight,
                    source_ids=SOURCE_IDS,
                    facts=FengShuiFacts(),
                )
                for rule, weight in RULE_WEIGHTS.items()
            )
            continue
        item, pose = items[bed.item_id], positions[bed.item_id]
        data = (
            context.products[item.product_id]
            if isinstance(item, CatalogueItem)
            else owned[item.owned_item_id]
        )
        w, d = (data.d_cm, data.w_cm) if pose.rotation in (90, 270) else (data.w_cm, data.d_cm)
        box = (pose.x_cm, pose.y_cm, pose.x_cm + w, pose.y_cm + d)
        direction = (pose.rotation + LOCAL_SIDE[bed.headboard_side]) % 360
        facts = dict(
            headboard_direction=direction, edge_length_cm=w if direction in (0, 180) else d
        )
        near, supported, wall_gaps = [], [], []
        head_openings, windows, doors = [], [], []
        for wall in range(len(room.outline)):
            normal, gap, lo, hi, length = _wall_geometry(room, wall, box)
            overlaps = [
                (o, min(hi, o.offset_cm + o.width_cm) - max(lo, o.offset_cm))
                for o in room.openings
                if o.wall == wall and lo < o.offset_cm + o.width_cm and o.offset_cm < hi
            ]
            if normal == direction and gap >= 0 and lo < length and hi > 0:
                wall_gaps.append(gap)
                if gap <= HEADBOARD_GAP_CM:
                    near.append(wall)
                    head_openings.extend(overlaps)
                    windows.extend((o, n) for o, n in overlaps if isinstance(o, WindowOpening))
                    if lo >= 0 and hi <= length and not overlaps:
                        supported.append(wall)
            if normal == (direction + 180) % 360 and gap >= 0:
                doors.extend((o, n) for o, n in overlaps if isinstance(o, DoorOpening))
        outcomes = [
            (
                "solid_headboard_support",
                bool(supported),
                "The complete headboard edge has nearby solid wall support."
                if supported
                else "No nearby solid wall span covers the complete headboard edge.",
                FengShuiFacts(
                    **facts,
                    wall_ids=supported or near,
                    minimum_wall_gap_cm=min(wall_gaps, default=None),
                    opening_ids=[o.id for o, _ in head_openings],
                    maximum_opening_overlap_cm=max((n for _, n in head_openings), default=0),
                ),
            ),
            (
                "avoid_headboard_window",
                not windows,
                "No nearby window overlaps the headboard projection."
                if not windows
                else "A nearby window overlaps the headboard; this rule ignores sill height.",
                FengShuiFacts(
                    **facts,
                    wall_ids=sorted({o.wall for o, _ in windows}),
                    opening_ids=[o.id for o, _ in windows],
                    maximum_opening_overlap_cm=max((n for _, n in windows), default=0),
                ),
            ),
            (
                "avoid_foot_door_alignment",
                not doors,
                "No door intersects the forward foot-width strip."
                if not doors
                else "A door intersects the forward foot-width strip; visibility is not assessed.",
                FengShuiFacts(
                    **facts,
                    wall_ids=sorted({o.wall for o, _ in doors}),
                    opening_ids=[o.id for o, _ in doors],
                    maximum_opening_overlap_cm=max((n for _, n in doors), default=0),
                ),
            ),
        ]
        results.extend(
            FengShuiRuleResult(
                item_id=bed.item_id,
                rule_id=rule,
                status="satisfied" if satisfied else "unsatisfied",
                reason=reason,
                weight=RULE_WEIGHTS[rule],
                source_ids=SOURCE_IDS,
                facts=measurement,
            )
            for rule, satisfied, reason, measurement in outcomes
        )
    limitations = [
        "Spatial bedroom profile only; compass, luck and health outcomes are not assessed.",
        "Occupant visibility, desk use points, mirrors, beams and balance are not assessed.",
        "Door alignment uses a 2D foot-width strip for every door; occlusion is not assessed.",
        "The 5 cm support gap and 3/2/1 weights are application policy, not universal rules.",
        "Soft preferences cannot guarantee improvement or override fit, access, pins or budget.",
    ]
    if objective_mode == "grid_feasibility_without_soft_objective":
        limitations.append("The accepted grid feasibility search cleared every soft objective.")
    if not context.feng_shui.beds:
        limitations.append("No explicit bed targets were supplied; no rules were assessed.")
    return FengShuiReport(
        profile=context.feng_shui.profile,
        input_hash=report.input_hash,
        context_hash=report.context_hash,
        objective_mode=objective_mode,
        rules=results,
        satisfied=sum(r.status == "satisfied" for r in results),
        unsatisfied=sum(r.status == "unsatisfied" for r in results),
        not_assessed=sum(r.status == "not_assessed" for r in results),
        weighted_penalty=sum(r.weight for r in results if r.status == "unsatisfied"),
        limitations=limitations,
    )
