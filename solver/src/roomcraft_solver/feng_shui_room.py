"""Versioned role-aware spatial preferences, never hard verification predicates.

This soft rule definition is interpreted for CP-SAT or a concrete verified layout.
The independent K1 checker does not import it. Distances are doubled integer cm;
static irrational wall/opening thresholds use exact integer square roots.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from roomcraft_schema import (
    CatalogueItem,
    CheckReport,
    DoorOpening,
    FengShuiRoomConfig,
    FengShuiRoomFacts,
    FengShuiRoomReport,
    FengShuiRoomRuleResult,
    FengShuiTarget,
    Plan,
    Room,
    VerificationContext,
)
from roomcraft_schema.feng_shui import FengShuiObjectiveMode, FengShuiRelationship

from .feng_shui_room_geometry import (
    SIDE,
    VECTOR,
    Expr,
    Truth,
    _door_line,
    _entrance_in_front,
    _Logic,
    _opening_hit,
    _Pose,
    _reference,
    _side_gap,
    _support,
)

if TYPE_CHECKING:
    from .placement_model import PlacementModel

OBJECTIVE_SCALE = 200
SEATS = {"chair", "sofa", "stool"}
# Versioned application weights, not a traditional or scientifically validated scale.
SPECS = {
    "clear_entrance": ("Clear entrance", 1, "gh-living-room-2025"),
    "headboard_support": ("Headboard support", 3, "cho-bed-position-2021"),
    "headboard_away_from_window": ("Headboard away from windows", 2, "cho-bed-position-2021"),
    "feet_away_from_door": ("Feet away from the door line", 2, "cho-bed-position-2021"),
    "entrance_in_front": ("Entrance in front or beside you", 2, "ifsg-office-command-2025"),
    "away_from_door_line": ("Desk away from the door line", 2, "ifsg-office-command-2025"),
    "sofa_back_support": ("Sofa back support", 1, "gh-living-room-2025"),
    "chair_at_desk": ("Chair at its desk", 2, "ifsg-office-command-2025"),
    "seating_faces_together": ("Seating faces together", 1, "cho-living-room-2019"),
    "coffee_table_near_seating": ("Coffee table near seating", 1, "cho-living-room-2019"),
    "side_table_beside": ("Side table beside its furniture", 1, "cho-living-room-2019"),
    "storage_contents": ("Storage contents", 1, "gh-living-room-2025"),
    "mirror_reflection": ("Mirror reflection", 1, "cho-misconceptions-2021"),
    "lighting_quality": ("Lighting quality", 1, "gh-living-room-2025"),
    "role_confirmation": ("Furniture use confirmation", 1, "roomcraft-spatial-room-v2"),
}


@dataclass
class _Rule:
    item_id: str
    rule_id: str
    truth: Truth | None
    good: str
    bad: str
    facts: FengShuiRoomFacts
    issue: str | None = None


def _target_issue(
    target: FengShuiTarget, plan: Plan, context: VerificationContext, room: Room
) -> str | None:
    item = next((i for i in plan.items if i.id == target.item_id), None)
    if item is None:
        return "This confirmed item is absent from the final selection."
    if not target.semantics_confirmed:
        return "Confirm how this furniture is used before applying role-specific preferences."
    if isinstance(item, CatalogueItem):
        if (
            target.product_id != item.product_id
            or target.catalogue_snapshot != context.catalogue_snapshot
        ):
            return "The product or catalogue snapshot differs from the confirmed furniture."
    elif target.owned_item_id != item.owned_item_id or target.room_revision != room.revision:
        return "The owned item or room revision differs from the confirmed furniture."
    return None


def _local_facing(target: FengShuiTarget) -> int | None:
    if target.role == "bed":
        return None if target.support_side is None else (SIDE[target.support_side] + 180) % 360
    if target.role == "desk":
        return None if target.use_side is None else (SIDE[target.use_side] + 180) % 360
    return None if target.facing_side is None else SIDE[target.facing_side]


def _poses(
    room: Room, plan: Plan, context: VerificationContext, model: PlacementModel | None
) -> dict[str, _Pose]:
    if model is not None:
        return {
            key: _Pose(
                tuple(2 * x for x in item.box),
                (item.box[0] + item.box[2], item.box[1] + item.box[3]),
                item.rotation,
            )
            for key, item in model.items.items()
        }
    positions = {p.item: p for p in plan.placements}
    owned = {o.id: o for o in room.owned_items}
    result = {}
    for item in plan.items:
        p = positions[item.id]
        data = (
            context.products[item.product_id]
            if isinstance(item, CatalogueItem)
            else owned[item.owned_item_id]
        )
        w, d = (data.d_cm, data.w_cm) if p.rotation in (90, 270) else (data.w_cm, data.d_cm)
        result[item.id] = _Pose(
            (2 * p.x_cm, 2 * p.y_cm, 2 * (p.x_cm + w), 2 * (p.y_cm + d)),
            (2 * p.x_cm + w, 2 * p.y_cm + d),
            p.rotation,
        )
    return result


def _room_rules(
    room: Room, plan: Plan, context: VerificationContext, model: PlacementModel | None = None
) -> list[_Rule]:
    config = context.feng_shui
    assert isinstance(config, FengShuiRoomConfig)
    policy = config.policy
    logic = _Logic(model, 4 * (sum(room.bounding_box()) + 1000))
    poses = _poses(room, plan, context, model)
    targets = {target.item_id: target for target in config.targets}
    entrance = next(o for o in room.openings if o.id == context.entrance_id)
    assert isinstance(entrance, DoorOpening)
    result: list[_Rule] = []

    def add(
        item_id: str,
        rule_id: str,
        truth: Truth | None,
        good: str,
        bad: str,
        facts: FengShuiRoomFacts,
        issue: str | None = None,
    ) -> None:
        result.append(_Rule(item_id, rule_id, None if issue else truth, good, bad, facts, issue))

    entry_depth = max(policy.entry_depth_cm, context.policy.walkway_width_cm)
    for item in plan.items:
        role = targets[item.id].role if item.id in targets else None
        add(
            item.id,
            "clear_entrance",
            logic.negate(_opening_hit(logic, room, poses[item.id].box, entrance, entry_depth)),
            f"The footprint leaves the entrance's {entry_depth} cm preferred inward buffer clear.",
            f"Move this item outside the entrance's {entry_depth} cm preferred inward buffer; "
            f"the configured fit checks still passed.",
            FengShuiRoomFacts(role=role, opening_ids=[entrance.id], maximum_gap_cm=entry_depth),
        )
        if item.id not in targets:
            add(
                item.id,
                "role_confirmation",
                None,
                "",
                "",
                FengShuiRoomFacts(),
                "No confirmed furniture role was supplied; only the geometry-only entrance "
                "rule was assessed.",
            )

    for target in config.targets:
        item_id, role = target.item_id, target.role
        issue = _target_issue(target, plan, context, room)
        pose = poses.get(item_id)
        base = dict(role=role)
        if role in ("bed", "sofa"):
            support_issue = issue or (
                "Confirm the headboard/back side of this item."
                if target.support_side is None
                else None
            )
            support_terms, window_terms, walls, windows = [], [], [], []
            if support_issue is None:
                for angle in (0, 90, 180, 270):
                    direction = (angle + SIDE[target.support_side]) % 360
                    supported, clear_window, wall_ids, opening_ids = _support(
                        logic, room, pose, direction, policy.support_gap_cm
                    )
                    active = logic.truth(pose.rotation == angle)
                    support_terms.append(logic.all([active, supported]))
                    window_terms.append(logic.all([active, clear_window]))
                    if isinstance(pose.rotation, int) and pose.rotation == angle:
                        walls, windows = wall_ids, opening_ids
            add(
                item_id,
                "headboard_support" if role == "bed" else "sofa_back_support",
                logic.any(support_terms),
                f"A solid finite wall supports the full confirmed edge within "
                f"{policy.support_gap_cm} cm.",
                f"Try a solid wall within {policy.support_gap_cm} cm across the full confirmed "
                f"edge; this grants no anchoring permission.",
                FengShuiRoomFacts(**base, wall_ids=walls, maximum_gap_cm=policy.support_gap_cm),
                support_issue,
            )
            if role == "bed":
                add(
                    item_id,
                    "headboard_away_from_window",
                    logic.any(window_terms),
                    "No nearby window overlaps the confirmed headboard projection.",
                    "Move the confirmed headboard away from the nearby window projection; sill "
                    "height does not change this preference.",
                    FengShuiRoomFacts(
                        **base, opening_ids=windows, maximum_gap_cm=policy.support_gap_cm
                    ),
                    support_issue,
                )
        if role in ("bed", "desk", "sofa", "chair", "stool"):
            local = _local_facing(target)
            facing_issue = issue or (
                "Confirm the headboard, desk use side or seating facing direction."
                if local is None
                else None
            )
            front_terms, line_terms = [], []
            actual_direction = None
            if facing_issue is None:
                for angle in (0, 90, 180, 270):
                    direction = (angle + local) % 360
                    reference = _reference(pose, role, direction, policy.desk_use_offset_cm)
                    active = logic.truth(pose.rotation == angle)
                    front_terms.append(
                        logic.all(
                            [
                                active,
                                _entrance_in_front(logic, room, entrance, reference, direction),
                            ]
                        )
                    )
                    if role in ("bed", "desk"):
                        line_terms.append(
                            logic.all(
                                [
                                    active,
                                    _door_line(
                                        logic,
                                        room,
                                        pose,
                                        direction,
                                        reference if role == "desk" else None,
                                    ),
                                ]
                            )
                        )
                    if isinstance(pose.rotation, int) and pose.rotation == angle:
                        actual_direction = direction
            facts = FengShuiRoomFacts(**base, direction=actual_direction, opening_ids=[entrance.id])
            add(
                item_id,
                "entrance_in_front",
                logic.any(front_terms),
                "The entrance centre is in front or beside the declared reference point; this "
                "2D direction proxy does not establish visibility.",
                "Turn or move this furniture so the entrance is in front or beside its "
                "declared reference point; visibility is not assessed.",
                facts,
                facing_issue,
            )
            if role in ("bed", "desk"):
                add(
                    item_id,
                    "feet_away_from_door" if role == "bed" else "away_from_door_line",
                    logic.any(line_terms),
                    "No doorway intersects the forward furniture-width strip; occlusion is not "
                    "assessed.",
                    "Shift the furniture sideways out of the direct doorway strip; occlusion "
                    "is not assessed.",
                    FengShuiRoomFacts(
                        **base,
                        direction=actual_direction,
                        opening_ids=[o.id for o in room.openings if isinstance(o, DoorOpening)],
                    ),
                    facing_issue,
                )
        informational = {
            "storage": (
                "storage_contents",
                "The floor plan cannot establish clutter or shelf contents. Keep storage "
                "usable; its hard access was checked.",
            ),
            "open_storage_table": (
                "storage_contents",
                "The floor plan cannot establish clutter or shelf contents. Explicit "
                "side-table pairing can assess placement.",
            ),
            "mirror": (
                "mirror_reflection",
                "Reflective surface, eye position and 3D occlusion are unknown. This profile "
                "imposes no universal bedroom-mirror ban.",
            ),
            "floor_lamp": (
                "lighting_quality",
                "Illuminance, lamp direction, sockets and cords are unknown. The floor plan "
                "cannot certify task lighting or electrical suitability.",
            ),
        }
        if role in informational:
            rule_id, explanation = informational[role]
            add(item_id, rule_id, None, "", "", FengShuiRoomFacts(**base), issue or explanation)
        elif issue and role in ("coffee_table", "side_table"):
            add(item_id, "role_confirmation", None, "", "", FengShuiRoomFacts(**base), issue)

    for relation in config.relationships:
        result.append(_relationship_rule(logic, relation, targets, poses, room, plan, context))
    return result


def _relationship_rule(
    logic: _Logic,
    relation: FengShuiRelationship,
    targets: dict[str, FengShuiTarget],
    poses: dict[str, _Pose],
    room: Room,
    plan: Plan,
    context: VerificationContext,
) -> _Rule:
    policy = context.feng_shui.policy
    source, target = targets.get(relation.item_id), targets.get(relation.target_item_id)
    rule_id = {
        "desk_chair": "chair_at_desk",
        "conversation": "seating_faces_together",
        "coffee_table_seating": "coffee_table_near_seating",
        "side_table_support": "side_table_beside",
    }[relation.kind]
    facts = FengShuiRoomFacts(
        role=source.role if source else None, related_item_id=relation.target_item_id
    )
    issue = None
    if not relation.confirmed:
        issue = "Confirm this furniture pairing; nearest neighbours are never paired automatically."
    elif source is None or target is None:
        issue = (
            "Both sides of this relationship need explicit furniture roles and source identities."
        )
    else:
        issue = _target_issue(source, plan, context, room) or _target_issue(
            target, plan, context, room
        )
    if issue:
        return _Rule(relation.item_id, rule_id, None, "", "", facts, issue)
    valid_roles = {
        "desk_chair": source.role in ("chair", "stool") and target.role == "desk",
        "conversation": source.role in SEATS and target.role in SEATS,
        "coffee_table_seating": source.role == "coffee_table" and target.role in SEATS,
        "side_table_support": source.role in ("side_table", "open_storage_table")
        and target.role in SEATS | {"bed"},
    }
    if not valid_roles[relation.kind]:
        return _Rule(
            relation.item_id,
            rule_id,
            None,
            "",
            "",
            facts,
            "The confirmed roles do not match this relationship's intended furniture uses.",
        )
    a, b = poses[source.item_id], poses[target.item_id]
    source_facing, target_facing = _local_facing(source), _local_facing(target)
    local = (
        (SIDE[target.use_side] if target.use_side is not None else None)
        if relation.kind == "desk_chair"
        else target_facing
    )
    if local is None or (relation.kind in ("desk_chair", "conversation") and source_facing is None):
        return _Rule(
            relation.item_id,
            rule_id,
            None,
            "",
            "",
            facts,
            "Confirm the facing/use side needed by this relationship.",
        )
    terms, gap = [], None
    for angle in (0, 90, 180, 270):
        direction = (angle + local) % 360
        active = logic.truth(b.rotation == angle)
        if relation.kind == "desk_chair":
            positioned, value = _side_gap(logic, a, b, direction, 0, policy.desk_chair_max_gap_cm)
            facing = logic.truth(a.rotation == (direction + 180 - source_facing) % 360)
            terms.append(logic.all([active, positioned, facing]))
            if isinstance(b.rotation, int) and b.rotation == angle and value >= 0:
                gap = value // 2
        elif relation.kind == "coffee_table_seating":
            positioned, value = _side_gap(
                logic, a, b, direction, policy.coffee_gap_min_cm, policy.coffee_gap_max_cm
            )
            terms.append(logic.all([active, positioned]))
            if isinstance(b.rotation, int) and b.rotation == angle and value >= 0:
                gap = value // 2
        elif relation.kind == "side_table_support":
            options = [
                _side_gap(logic, a, b, (direction + turn) % 360, 0, policy.side_table_max_gap_cm)
                for turn in (90, 270)
            ]
            terms.append(logic.all([active, logic.any([hit for hit, _ in options])]))
            if isinstance(b.rotation, int) and b.rotation == angle:
                gap = min((value // 2 for _, value in options if value >= 0), default=None)
        else:
            dx, dy = a.center[0] - b.center[0], a.center[1] - b.center[1]
            vx, vy = VECTOR[direction]
            target_faces = logic.truth(vx * dx + vy * dy > 0)
            source_faces = []
            for source_angle in (0, 90, 180, 270):
                sx, sy = VECTOR[(source_angle + source_facing) % 360]
                source_faces.append(
                    logic.all(
                        [
                            logic.truth(a.rotation == source_angle),
                            logic.truth(sx * dx + sy * dy < 0),
                        ]
                    )
                )
            distance = logic.maximum([0, a.box[0] - b.box[2], b.box[0] - a.box[2]]) + logic.maximum(
                [0, a.box[1] - b.box[3], b.box[1] - a.box[3]]
            )
            terms.append(
                logic.all(
                    [
                        active,
                        target_faces,
                        logic.any(source_faces),
                        logic.truth(distance <= 2 * policy.conversation_max_gap_cm),
                    ]
                )
            )
            if isinstance(b.rotation, int) and b.rotation == angle:
                gap = distance // 2
    facts.gap_cm = gap
    if relation.kind == "desk_chair":
        facts.minimum_gap_cm, facts.maximum_gap_cm = 0, policy.desk_chair_max_gap_cm
        good = (
            f"The chair faces its desk from the confirmed use side within "
            f"{policy.desk_chair_max_gap_cm} cm."
        )
        bad = (
            f"Place the chair at the desk's confirmed use side, facing it, within "
            f"{policy.desk_chair_max_gap_cm} cm; hard use/access space still applies."
        )
    elif relation.kind == "coffee_table_seating":
        facts.minimum_gap_cm, facts.maximum_gap_cm = (
            policy.coffee_gap_min_cm,
            policy.coffee_gap_max_cm,
        )
        good = (
            f"The table is in front of its seating with the provisional "
            f"{policy.coffee_gap_min_cm}–{policy.coffee_gap_max_cm} cm gap."
        )
        bad = (
            f"Try the table in front of its seating with a "
            f"{policy.coffee_gap_min_cm}–{policy.coffee_gap_max_cm} cm gap; access may use "
            f"another confirmed side."
        )
    elif relation.kind == "side_table_support":
        facts.minimum_gap_cm, facts.maximum_gap_cm = 0, policy.side_table_max_gap_cm
        good = (
            f"The side table is beside its confirmed furniture within "
            f"{policy.side_table_max_gap_cm} cm."
        )
        bad = (
            f"Try the table to either side of its confirmed furniture within "
            f"{policy.side_table_max_gap_cm} cm, preserving required access."
        )
    else:
        facts.maximum_gap_cm = policy.conversation_max_gap_cm
        good = (
            f"The seats face toward one another within the {policy.conversation_max_gap_cm} cm "
            f"edge-gap policy."
        )
        bad = (
            f"Turn the seats toward one another and keep their edge gap within "
            f"{policy.conversation_max_gap_cm} cm; comfort and visibility are not certified."
        )
    return _Rule(relation.item_id, rule_id, logic.any(terms), good, bad, facts)


def room_soft_penalties(
    model: PlacementModel, room: Room, plan: Plan, context: VerificationContext
) -> list[Expr]:
    """Only objective costs; missing semantics never create a success or hard requirement."""
    return [
        (1 - rule.truth) * SPECS[rule.rule_id][1] * OBJECTIVE_SCALE
        for rule in _room_rules(room, plan, context, model)
        if rule.truth is not None
    ]


def score_room_feng_shui(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    report: CheckReport,
    *,
    objective_mode: FengShuiObjectiveMode,
) -> FengShuiRoomReport:
    """Score the exact independently verified plan with explicit role/source applicability."""
    from .checker import report_is_current

    if (
        not report.complete
        or not report.passed
        or not report_is_current(report, room, plan, context)
    ):
        raise ValueError("spatial scoring requires current successful independent verification")
    config = context.feng_shui
    assert isinstance(config, FengShuiRoomConfig)
    rules = []
    for rule in _room_rules(room, plan, context):
        title, weight, source = SPECS[rule.rule_id]
        if rule.rule_id == "entrance_in_front":
            source = (
                "cho-bed-position-2021"
                if rule.facts.role == "bed"
                else "gh-living-room-2025"
                if rule.facts.role in SEATS
                else source
            )
        rules.append(
            FengShuiRoomRuleResult(
                item_id=rule.item_id,
                rule_id=rule.rule_id,
                title=title,
                status="not_assessed"
                if rule.truth is None
                else "satisfied"
                if rule.truth
                else "unsatisfied",
                reason=rule.issue or (rule.good if rule.truth else rule.bad),
                weight=weight,
                source_ids=list(dict.fromkeys([source, config.policy.id])),
                facts=rule.facts,
            )
        )
    limitations = [
        "Spatial-room-v2 is an optional layout preference profile, not all Feng Shui "
        "traditions or a health/luck claim.",
        "Entrance direction and doorway strips are 2D proxies; eye height, occlusion and "
        "actual visibility are not assessed.",
        "Bed/seat direction uses its footprint centre. Desk direction uses the confirmed "
        "use-edge midpoint plus the configured outward offset.",
        "All policy distances and weights are provisional RoomCraft assumptions, not universal "
        "traditional or ergonomic standards.",
        "Compass/Bagua, beams, mirror reflections, lighting performance, sockets and cords are "
        "not assessed.",
        "Furniture footprints remain disjoint; the desk-chair relation does not model tucking "
        "a chair under a desk.",
        "Soft wall support never establishes structural support or permission to anchor furniture.",
        "Clear entrance is a local footprint buffer, not an additional global walkway-width "
        "guarantee.",
        "Fit, required access sides, roof headroom, pins, owned furniture and budget remain "
        "mandatory independent checks.",
    ]
    if objective_mode == "grid_feasibility_without_soft_objective":
        limitations.append("The accepted grid feasibility search cleared every soft objective.")
    return FengShuiRoomReport(
        input_hash=report.input_hash,
        context_hash=report.context_hash,
        objective_mode=objective_mode,
        policy=config.policy.model_copy(deep=True),
        rules=rules,
        satisfied=sum(r.status == "satisfied" for r in rules),
        unsatisfied=sum(r.status == "unsatisfied" for r in rules),
        not_assessed=sum(r.status == "not_assessed" for r in rules),
        weighted_penalty=sum(r.weight for r in rules if r.status == "unsatisfied"),
        limitations=limitations,
    )
