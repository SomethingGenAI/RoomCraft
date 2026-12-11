"""CP-SAT geometry and preferences, independent of checker predicates."""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass
from itertools import combinations
from math import isqrt

from ortools.sat.python import cp_model

from roomcraft_schema import (
    CatalogueItem,
    DoorOpening,
    ItemPlacement,
    Plan,
    Room,
    VerificationContext,
    WallAnchoring,
    WallAnchorPermission,
)

from .feng_shui import HEADBOARD_GAP_CM, LOCAL_SIDE, OBJECTIVE_SCALE, RULE_WEIGHTS, target_issue
from .placement_polygon import PolygonPlacement

Expr = cp_model.LinearExpr | int
Box = tuple[Expr, Expr, Expr, Expr]


@dataclass
class ItemVariables:
    x: cp_model.IntVar
    y: cp_model.IntVar
    rotation: cp_model.IntVar
    box: Box
    clearances: list[Box]
    standing_clearances: list[Box]
    occupied: Box


class PlacementModel:
    """One finite integer placement model; the driver adds walkway cuts."""

    def __init__(
        self,
        room: Room,
        plan: Plan,
        context: VerificationContext,
        *,
        previous_placements: Sequence[ItemPlacement] = (),
    ) -> None:
        self.model = cp_model.CpModel()
        self.items: dict[str, ItemVariables] = {}
        self.width = max(p.x_cm for p in room.outline)
        self.depth = max(p.y_cm for p in room.outline)
        self._serial = 0
        self.polygon = (
            PolygonPlacement(self.model, room)
            if any(a.x_cm != b.x_cm and a.y_cm != b.y_cm for a, b in room.walls())
            else None
        )
        outside = [] if self.polygon is not None else _outside_cells(room)
        obstacles = []
        for obstacle in room.obstacles:
            margin = context.policy.radiator_clearance_cm if obstacle.kind == "radiator" else 0
            obstacles.append(
                (
                    obstacle.x_cm - margin,
                    obstacle.y_cm - margin,
                    obstacle.x_cm + obstacle.w_cm + margin,
                    obstacle.y_cm + obstacle.d_cm + margin,
                )
            )
        walls = room.walls()
        diagonal_walls = {
            i for i, (a, b) in enumerate(walls) if a.x_cm != b.x_cm and a.y_cm != b.y_cm
        }
        door_strips = {
            door.id: _door_swing_strips(door, door.wall in diagonal_walls)
            for door in room.openings
            if isinstance(door, DoorOpening) and door.swing == "inward"
        }
        fixed = {p.item: p for p in context.pinned_placements}
        owned = {o.id: o for o in room.owned_items}
        for item in plan.items:
            data = (
                context.products[item.product_id]
                if isinstance(item, CatalogueItem)
                else owned[item.owned_item_id]
            )
            if not isinstance(item, CatalogueItem) and data.mode == "fixed":
                fixed[item.id] = data.placement
            variables = self._item(
                item.id,
                data.w_cm,
                data.d_cm,
                (
                    data.front_clearance_cm,
                    data.left_clearance_cm,
                    data.back_clearance_cm,
                    data.right_clearance_cm,
                ),
                context.policy.allowed_rotations,
                context.access_sides[item.id],
            )
            self.items[item.id] = variables
            height = data.height_cm
            if data.wall_anchoring is not None:
                permissions = [
                    p
                    for p in room.wall_anchor_permissions
                    if (
                        p.product_id == item.product_id
                        if isinstance(item, CatalogueItem)
                        else p.owned_item_id == item.owned_item_id
                    )
                ]
                variables.occupied = self._anchor(room, variables, data.wall_anchoring, permissions)
                if data.wall_anchoring.clearance_above_cm is not None:
                    height += data.wall_anchoring.clearance_above_cm
            self._contain(variables.occupied, outside)
            for clearance in variables.clearances:
                self._contain(clearance, outside)
                if data.wall_anchoring is not None:
                    self._separate(clearance, variables.occupied)
                for obstacle in obstacles:
                    self._separate(clearance, obstacle)
            for obstacle in obstacles:
                self._separate(variables.occupied, obstacle)
            for zone in room.keep_free_zones:
                self._separate(
                    variables.occupied,
                    (zone.x_cm, zone.y_cm, zone.x_cm + zone.w_cm, zone.y_cm + zone.d_cm),
                )
            for opening in room.openings:
                if isinstance(opening, DoorOpening):
                    strips = door_strips.get(opening.id, ())
                elif data.height_cm > opening.sill_height_cm:
                    strips = (
                        (opening.offset_cm, opening.width_cm, context.policy.window_clearance_cm),
                    )
                else:
                    continue
                for offset, width, depth in strips:
                    if opening.wall in diagonal_walls:
                        assert self.polygon is not None
                        for envelope in [variables.occupied, *variables.clearances]:
                            self.polygon.exclude_opening(
                                envelope, opening.wall, offset, width, depth
                            )
                    else:
                        opening_box = _strip(room, opening.wall, offset, width, depth)
                        self._separate(variables.occupied, opening_box)
                        for clearance in variables.clearances:
                            self._separate(clearance, opening_box)
            if height > room.ceiling_height_cm:
                self.model.add_bool_or([])
            roof_envelopes = [(variables.occupied, height)]
            for clearance in variables.clearances:
                # Every side reserves the full assembled height; installed headroom
                # still belongs only to the body/anchoring envelope.
                roof_envelopes.append((clearance, data.height_cm))
            for envelope, required_height in roof_envelopes:
                self._roof_clearance(room, envelope, required_height)
            if context.policy.standing_headroom_cm is not None:
                for envelope in variables.standing_clearances:
                    self._roof_clearance(room, envelope, context.policy.standing_headroom_cm)
            if item.id in fixed:
                pin = fixed[item.id]
                self.model.add(variables.x == pin.x_cm)
                self.model.add(variables.y == pin.y_cm)
                self.model.add(variables.rotation == pin.rotation)
        for a, b in combinations(self.items.values(), 2):
            self._separate(a.occupied, b.occupied)
            for clearance in a.clearances:
                self._separate(clearance, b.occupied)
            for clearance in b.clearances:
                self._separate(clearance, a.occupied)
        if context.policy.require_walkway:
            self._access_approaches(room, context, outside)
        preferences = self._preferences(room, plan, context)
        movement, movement_bound = self._movement(
            previous_placements, fixed.keys(), context.policy.grid_cm
        )
        self.has_movement_preference = movement_bound > 0
        if self.has_soft_preferences or self.has_movement_preference:
            # Integer preference scores: one unit beats the complete possible movement
            # cost, irrespective of room size or retained-item count.
            self.model.minimize(preferences * (movement_bound + 1) + movement)

    def assignment_variables(self) -> list[cp_model.IntVar]:
        return [v for item in self.items.values() for v in (item.x, item.y, item.rotation)]

    def grid_trial(self, fixed_item_ids: set[str], grid_cm: int) -> cp_model.CpModel:
        """Try grid-aligned movable poses for feasibility; never replace the unrestricted model.

        Without advisory poses this retains the existing feasibility-only fallback. With
        them, preserve the full preference/movement objective so the fallback can still
        prefer a stable layout, with explicit preferences first. The driver's same time
        and candidate limits apply. A failed stricter trial cannot prove unrestricted
        infeasibility. Original pins/fixed owned items keep their exact positions.
        """
        trial = self.model.clone()
        if not self.has_movement_preference:
            trial.clear_objective()
        for key, variables in self.items.items():
            if key not in fixed_item_ids:
                for variable in (variables.x, variables.y):
                    cloned = trial.get_int_var_from_proto_index(variable.index)
                    trial.add_modulo_equality(0, cloned, grid_cm)
        return trial

    def _name(self, prefix: str) -> str:
        self._serial += 1
        return f"{prefix}_{self._serial}"

    def _item(
        self,
        name: str,
        width: int,
        depth: int,
        clearances: tuple[int, int, int, int],
        rotations: list[int],
        access_sides: list[str],
    ) -> ItemVariables:
        m = self.model
        x, y = m.new_int_var(0, self.width, f"{name}_x"), m.new_int_var(0, self.depth, f"{name}_y")
        rotation = m.new_int_var_from_domain(
            cp_model.Domain.from_values(rotations), f"{name}_rotation"
        )
        w = m.new_int_var(min(width, depth), max(width, depth), f"{name}_w")
        d = m.new_int_var(min(width, depth), max(width, depth), f"{name}_d")
        reserved = {}
        for local, clearance in enumerate(clearances):
            if clearance:
                limit = max(self.width, self.depth, width, depth) + clearance
                reserved[local] = tuple(
                    m.new_int_var(-limit, 2 * limit, f"{name}_clear_{local}_{i}") for i in range(4)
                )
        choices = []
        for angle in rotations:
            active = m.new_bool_var(f"{name}_faces_{angle}")
            choices.append(active)
            m.add(rotation == angle).only_enforce_if(active)
            rw, rd = (depth, width) if angle in (90, 270) else (width, depth)
            m.add(w == rw).only_enforce_if(active)
            m.add(d == rd).only_enforce_if(active)
            for local, rectangle in reserved.items():
                clearance = clearances[local]
                offsets = {
                    0: (0, rd, rw, rd + clearance),
                    90: (-clearance, 0, 0, rd),
                    180: (0, -clearance, rw, 0),
                    270: (rw, 0, rw + clearance, rd),
                }[(angle + local * 90) % 360]
                for v, origin, delta in zip(rectangle, (x, y, x, y), offsets, strict=True):
                    m.add(v == origin + delta).only_enforce_if(active)
        m.add_exactly_one(choices)
        box = (x, y, x + w, y + d)
        standing = [
            rectangle
            for local, rectangle in reserved.items()
            if ("front", "left", "back", "right")[local] in access_sides
        ]
        return ItemVariables(x, y, rotation, box, list(reserved.values()), standing, box)

    def _roof_clearance(self, room: Room, envelope: Box, height: int, scale: int = 1) -> None:
        """Exclude low roof bands; scale=2 preserves half-cm access-square positions."""
        if height > room.ceiling_height_cm:
            self.model.add_bool_or([])
        for slope in room.sloped_zones:
            if height <= slope.low_height_cm:
                continue
            rise = room.ceiling_height_cm - slope.low_height_cm
            required = scale * (height - slope.low_height_cm) * slope.full_height_at_cm
            depth = min(
                scale * slope.full_height_at_cm,
                (required + rise - 1) // rise,
                scale * max(self.width, self.depth),
            )
            a = room.outline[slope.wall]
            b = room.outline[(slope.wall + 1) % len(room.outline)]
            ex = (b.x_cm > a.x_cm) - (b.x_cm < a.x_cm)
            ey = (b.y_cm > a.y_cm) - (b.y_cm < a.y_cm)
            ax, ay = scale * a.x_cm, scale * a.y_cm
            bx, by = scale * b.x_cm - depth * ey, scale * b.y_cm + depth * ex
            self._separate(envelope, (min(ax, bx), min(ay, by), max(ax, bx), max(ay, by)))

    def _anchor(
        self,
        room: Room,
        item: ItemVariables,
        requirement: WallAnchoring,
        permissions: list[WallAnchorPermission],
    ) -> Box:
        """Choose one confirmed wall span; reserve the full side-to-wall envelope."""
        envelope = tuple(
            self.model.new_int_var(0, bound, self._name("anchor_edge"))
            for bound in (self.width, self.depth, self.width, self.depth)
        )
        x0, y0, x1, y1 = item.box
        local = {"front": 0, "left": 90, "back": 180, "right": 270}[requirement.side]
        choices = []
        for permission in permissions:
            a = room.outline[permission.wall]
            b = room.outline[(permission.wall + 1) % len(room.outline)]
            if b.x_cm > a.x_cm:
                direction, gap = 180, y0 - a.y_cm
                lo, hi = x0 - a.x_cm, x1 - a.x_cm
                edges = (x0, a.y_cm, x1, y1)
            elif b.y_cm > a.y_cm:
                direction, gap = 270, a.x_cm - x1
                lo, hi = y0 - a.y_cm, y1 - a.y_cm
                edges = (x0, y0, a.x_cm, y1)
            elif b.x_cm < a.x_cm:
                direction, gap = 0, a.y_cm - y1
                lo, hi = a.x_cm - x1, a.x_cm - x0
                edges = (x0, y0, x1, a.y_cm)
            else:
                direction, gap = 90, x0 - a.x_cm
                lo, hi = a.y_cm - y1, a.y_cm - y0
                edges = (a.x_cm, y0, x1, y1)
            active = self.model.new_bool_var(self._name("anchor_wall"))
            choices.append(active)
            for condition in (
                item.rotation == (direction - local) % 360,
                gap >= requirement.min_gap_cm,
                gap <= requirement.max_gap_cm,
                lo >= permission.offset_cm,
                hi <= permission.offset_cm + permission.width_cm,
            ):
                self.model.add(condition).only_enforce_if(active)
            for variable, value in zip(envelope, edges, strict=True):
                self.model.add(variable == value).only_enforce_if(active)
            # Sill height/outward swing do not make an opening a mounting surface.
            for opening in room.openings:
                if opening.wall != permission.wall:
                    continue
                before = self.model.new_bool_var(self._name("anchor_opening"))
                self.model.add(hi <= opening.offset_cm).only_enforce_if([active, before])
                self.model.add(lo >= opening.offset_cm + opening.width_cm).only_enforce_if(
                    [active, before.Not()]
                )
        self.model.add_exactly_one(choices)
        return envelope

    def _separate(self, a: Box, b: Box) -> None:
        choices = [self.model.new_bool_var(self._name("apart")) for _ in range(4)]
        for choice, comparison in zip(
            choices, (a[2] <= b[0], b[2] <= a[0], a[3] <= b[1], b[3] <= a[1]), strict=True
        ):
            self.model.add(comparison).only_enforce_if(choice)
        self.model.add_bool_or(choices)

    def _contain(self, box: Box, outside: list[Box]) -> None:
        for constraint in (box[0] >= 0, box[1] >= 0, box[2] <= self.width, box[3] <= self.depth):
            self.model.add(constraint)
        for cell in outside:
            self._separate(box, cell)
        if self.polygon is not None:
            self.polygon.contain(box)

    def _abs(self, value: Expr, bound: int) -> cp_model.IntVar:
        result = self.model.new_int_var(0, bound, self._name("abs"))
        self.model.add_abs_equality(result, value)
        return result

    def _max(self, values: list[Expr], bound: int) -> cp_model.IntVar:
        result = self.model.new_int_var(0, bound, self._name("max"))
        self.model.add_max_equality(result, values)
        return result

    def _movement(
        self,
        previous: Sequence[ItemPlacement],
        fixed_ids: Collection[str],
        rotation_penalty_cm: int,
    ) -> tuple[Expr, int]:
        """Bounded advisory movement cost; stale/removed/out-of-bounds poses add no term.

        A facing change costs one access-grid step, alongside Manhattan centimetres.
        The caller matches exact retained product identities; this code only uses poses.
        Duplicate poses are ignored rather than letting their multiplicity bias weights.
        """
        poses = {}
        duplicate_ids = set()
        for pose in previous:
            if pose.item in poses:
                duplicate_ids.add(pose.item)
            poses[pose.item] = pose
        penalties = []
        for key, pose in poses.items():
            if (
                key not in self.items
                or key in fixed_ids
                or key in duplicate_ids
                or pose.x_cm > self.width
                or pose.y_cm > self.depth
            ):
                continue
            item = self.items[key]
            dx = self._abs(item.x - pose.x_cm, self.width)
            dy = self._abs(item.y - pose.y_cm, self.depth)
            rotated = self.model.new_bool_var(self._name("rotated"))
            self.model.add(item.rotation != pose.rotation).only_enforce_if(rotated)
            self.model.add(item.rotation == pose.rotation).only_enforce_if(rotated.Not())
            penalties.append(dx + dy + rotation_penalty_cm * rotated)
        bound = len(penalties) * (self.width + self.depth + rotation_penalty_cm)
        return sum(penalties), bound

    def _preferences(self, room: Room, plan: Plan, context: VerificationContext) -> Expr:
        # All penalties use twice-centimetres, including centre-to-centre distances.
        bound = 4 * (self.width + self.depth)
        targets: dict[str, tuple[Expr, Expr]] = {
            key: (v.box[0] + v.box[2], v.box[1] + v.box[3]) for key, v in self.items.items()
        }
        for opening in room.openings:
            if self.polygon is not None:
                targets[opening.id] = self.polygon.opening_target(
                    opening.wall, opening.offset_cm, opening.width_cm
                )
            else:
                box = _strip(room, opening.wall, opening.offset_cm, opening.width_cm, 0)
                targets[opening.id] = (box[0] + box[2], box[1] + box[3])
        for obstacle in room.obstacles:
            targets[obstacle.id] = (
                2 * obstacle.x_cm + obstacle.w_cm,
                2 * obstacle.y_cm + obstacle.d_cm,
            )
        penalties = []
        for pref in plan.preferences:
            item = self.items[pref.item]
            cx, cy = item.box[0] + item.box[2], item.box[1] + item.box[3]
            if pref.type == "against_wall":
                distances = []
                for a, b in zip(room.outline, room.outline[1:] + room.outline[:1], strict=True):
                    xgap = self._max(
                        [0, min(a.x_cm, b.x_cm) - item.box[2], item.box[0] - max(a.x_cm, b.x_cm)],
                        bound,
                    )
                    ygap = self._max(
                        [0, min(a.y_cm, b.y_cm) - item.box[3], item.box[1] - max(a.y_cm, b.y_cm)],
                        bound,
                    )
                    distances.append(2 * (xgap + ygap))
                penalty = self.model.new_int_var(0, bound, self._name("wall"))
                self.model.add_min_equality(penalty, distances)
            else:
                tx, ty = targets[pref.target]
                dx, dy = tx - cx, ty - cy
                ax, ay = self._abs(dx, bound), self._abs(dy, bound)
                if pref.type == "near":
                    penalty = ax + ay
                elif pref.type == "far_from":
                    penalty = bound - ax - ay
                else:
                    # Zero inside the forward 90-degree cone; soft penalty outside it.
                    penalty = self.model.new_int_var(0, bound, self._name("facing"))
                    for angle, expression in (
                        (0, ax - dy),
                        (90, ay + dx),
                        (180, ax + dy),
                        (270, ay - dx),
                    ):
                        active = self.model.new_bool_var(self._name("direction"))
                        self.model.add(item.rotation == angle).only_enforce_if(active)
                        self.model.add(item.rotation != angle).only_enforce_if(active.Not())
                        value = self._max([0, expression], bound)
                        self.model.add(penalty == value).only_enforce_if(active)
            penalties.append(pref.weight * penalty)
        # #22 Feng Shui costs join explicit preferences, above advisory movement.
        feng_shui = self._feng_shui_penalties(room, plan, context)
        self.has_soft_preferences = bool(plan.preferences or feng_shui)
        return sum(penalties) + sum(feng_shui)

    def _truth(self, comparison: cp_model.BoundedLinearExpression) -> cp_model.IntVar:
        result = self.model.new_bool_var(self._name("spatial_test"))
        self.model.add(comparison).only_enforce_if(result)
        expression = cp_model.LinearExpr.weighted_sum(comparison.vars, comparison.coeffs)
        self.model.add_linear_expression_in_domain(
            expression + comparison.offset, comparison.bounds.complement()
        ).only_enforce_if(result.Not())
        return result

    def _all(self, terms: list[cp_model.IntVar]) -> cp_model.IntVar:
        result = self.model.new_bool_var(self._name("spatial_all"))
        self.model.add_bool_and(terms).only_enforce_if(result)
        self.model.add_bool_or([t.Not() for t in terms]).only_enforce_if(result.Not())
        return result

    def _any(self, terms: list[cp_model.IntVar]) -> cp_model.IntVar:
        result = self.model.new_bool_var(self._name("spatial_any"))
        self.model.add_bool_or(terms).only_enforce_if(result)
        self.model.add_bool_and([t.Not() for t in terms]).only_enforce_if(result.Not())
        return result

    def _feng_shui_penalties(
        self, room: Room, plan: Plan, context: VerificationContext
    ) -> list[Expr]:
        """Reified spatial rules: only objective costs, never required satisfaction."""
        if context.feng_shui is None:
            return []
        if context.feng_shui.profile == "spatial-room-v2":
            from .feng_shui_room import room_soft_penalties

            return room_soft_penalties(self, room, plan, context)
        penalties = []
        for bed in context.feng_shui.beds:
            if target_issue(bed, room, plan, context) is not None:
                continue
            item = self.items[bed.item_id]
            local = LOCAL_SIDE[bed.headboard_side]
            x0, y0, x1, y1 = item.box
            supported, window_conflicts, door_conflicts = [], [], []
            for wall, a in enumerate(room.outline):
                b = room.outline[(wall + 1) % len(room.outline)]
                if b.x_cm > a.x_cm:
                    direction, gap = 180, y0 - a.y_cm
                    lo, hi, length = x0 - a.x_cm, x1 - a.x_cm, b.x_cm - a.x_cm
                elif b.y_cm > a.y_cm:
                    direction, gap = 270, a.x_cm - x1
                    lo, hi, length = y0 - a.y_cm, y1 - a.y_cm, b.y_cm - a.y_cm
                elif b.x_cm < a.x_cm:
                    direction, gap = 0, a.y_cm - y1
                    lo, hi, length = a.x_cm - x1, a.x_cm - x0, a.x_cm - b.x_cm
                else:
                    direction, gap = 90, x0 - a.x_cm
                    lo, hi, length = a.y_cm - y1, a.y_cm - y0, a.y_cm - b.y_cm
                head_near = self._all(
                    [
                        self._truth(item.rotation == (direction - local) % 360),
                        self._truth(gap >= 0),
                        self._truth(gap <= HEADBOARD_GAP_CM),
                    ]
                )
                foot_forward = self._all(
                    [
                        self._truth(item.rotation == (direction - local + 180) % 360),
                        self._truth(gap >= 0),
                    ]
                )
                wall_support = [head_near, self._truth(lo >= 0), self._truth(hi <= length)]
                for opening in room.openings:
                    if opening.wall != wall:
                        continue
                    overlap = self._all(
                        [
                            self._truth(lo < opening.offset_cm + opening.width_cm),
                            self._truth(hi > opening.offset_cm),
                        ]
                    )
                    wall_support.append(overlap.Not())
                    if isinstance(opening, DoorOpening):
                        door_conflicts.append(self._all([foot_forward, overlap]))
                    else:
                        window_conflicts.append(self._all([head_near, overlap]))
                supported.append(self._all(wall_support))
            failures = {
                "solid_headboard_support": 1 - self._any(supported),
                "avoid_headboard_window": self._any(window_conflicts),
                "avoid_foot_door_alignment": self._any(door_conflicts),
            }
            penalties.extend(
                OBJECTIVE_SCALE * RULE_WEIGHTS[rule] * failure for rule, failure in failures.items()
            )
        return penalties

    def _access_approaches(
        self, room: Room, context: VerificationContext, outside: list[Box]
    ) -> None:
        """Necessary local access squares; global connectivity remains independently checked.

        Work in doubled centimetres so odd walkway widths retain exact half-cm centres.
        These squares may overlap one another, operational clearance and keep-free zones.
        """
        width = context.policy.walkway_width_cm
        physical = [(o.x_cm, o.y_cm, o.x_cm + o.w_cm, o.y_cm + o.d_cm) for o in room.obstacles]
        blockers = [v.occupied for v in self.items.values()] + physical + outside
        for key, item in self.items.items():
            for side in context.access_sides[key]:
                cx = self.model.new_int_var(0, 2 * self.width, self._name("access_x"))
                cy = self.model.new_int_var(0, 2 * self.depth, self._name("access_y"))
                square = (cx - width, cy - width, cx + width, cy + width)
                for constraint in (
                    square[0] >= 0,
                    square[1] >= 0,
                    square[2] <= 2 * self.width,
                    square[3] <= 2 * self.depth,
                ):
                    self.model.add(constraint)
                for blocker in blockers:
                    self._separate(square, tuple(2 * edge for edge in blocker))
                if self.polygon is not None:
                    self.polygon.contain(square, scale=2)
                if context.policy.standing_headroom_cm is not None:
                    self._roof_clearance(room, square, context.policy.standing_headroom_cm, scale=2)
                for angle in context.policy.allowed_rotations:
                    active = self.model.new_bool_var(self._name("access_direction"))
                    self.model.add(item.rotation == angle).only_enforce_if(active)
                    self.model.add(item.rotation != angle).only_enforce_if(active.Not())
                    direction = (
                        angle + {"front": 0, "left": 90, "back": 180, "right": 270}[side]
                    ) % 360
                    if direction in (0, 180):
                        normal = (
                            2 * item.box[3] + width if direction == 0 else 2 * item.box[1] - width
                        )
                        conditions = (cy == normal, cx >= 2 * item.box[0], cx <= 2 * item.box[2])
                    else:
                        normal = (
                            2 * item.box[0] - width if direction == 90 else 2 * item.box[2] + width
                        )
                        conditions = (cx == normal, cy >= 2 * item.box[1], cy <= 2 * item.box[3])
                    for condition in conditions:
                        self.model.add(condition).only_enforce_if(active)


def _door_swing_strips(door: DoorOpening, diagonal: bool) -> list[tuple[int, int, int]]:
    """Express a quarter-circle with the model's existing wall-strip constraints.

    At integer coordinates, 1 cm strips give the exact overlap predicate on axis-aligned walls.
    For diagonal walls, use inscribed strips; the independent checker rejects any remaining
    edge collisions without ruling out a valid pose.
    """
    step = 5 if diagonal else 1
    radius = door.width_cm
    strips = []
    for near in range(0, radius, step):
        far = min(near + step, radius)
        distance = far if diagonal else near
        squared_depth = radius**2 - distance**2
        depth = isqrt(squared_depth)
        if not diagonal and depth * depth < squared_depth:
            depth += 1
        if not depth:
            continue
        if strips and strips[-1][2] == depth:
            strips[-1] = (strips[-1][0], far, depth)
        else:
            strips.append((near, far, depth))
    return [
        (door.offset_cm + (near if door.hinge == "start" else radius - far), far - near, depth)
        for near, far, depth in strips
    ]


def _strip(
    room: Room, wall: int, offset: int, length: int, depth: int
) -> tuple[int, int, int, int]:
    """Construct an inward rectangle by wall direction, without checker helpers."""
    a, b = room.outline[wall], room.outline[(wall + 1) % len(room.outline)]
    if b.x_cm > a.x_cm:
        return a.x_cm + offset, a.y_cm, a.x_cm + offset + length, a.y_cm + depth
    if b.x_cm < a.x_cm:
        return a.x_cm - offset - length, a.y_cm - depth, a.x_cm - offset, a.y_cm
    if b.y_cm > a.y_cm:
        return a.x_cm - depth, a.y_cm + offset, a.x_cm, a.y_cm + offset + length
    return a.x_cm, a.y_cm - offset - length, a.x_cm + depth, a.y_cm - offset


def _outside_cells(room: Room) -> list[Box]:
    """Tile the bounding box; ray parity identifies cells outside an orthogonal outline."""
    xs, ys = sorted({p.x_cm for p in room.outline}), sorted({p.y_cm for p in room.outline})
    edges = list(zip(room.outline, room.outline[1:] + room.outline[:1], strict=True))
    result = []
    for left, right in zip(xs, xs[1:], strict=False):
        for top, bottom in zip(ys, ys[1:], strict=False):
            # Doubled midpoints avoid floating-point boundary decisions.
            mx, my = left + right, top + bottom
            crossings = sum(
                1
                for a, b in edges
                if a.x_cm == b.x_cm
                and 2 * a.x_cm > mx
                and 2 * min(a.y_cm, b.y_cm) < my < 2 * max(a.y_cm, b.y_cm)
            )
            if crossings % 2 == 0:
                result.append((left, top, right, bottom))
    return result
