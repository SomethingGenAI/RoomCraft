"""CP-SAT geometry and preferences, independent of checker predicates."""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from itertools import combinations
from math import isqrt

from ortools.sat.python import cp_model

from roomcraft_schema import (
    CatalogueItem,
    DoorOpening,
    ItemPlacement,
    Plan,
    Point,
    Preference,
    Room,
    VerificationContext,
    WallAnchoring,
)

from .feng_shui import HEADBOARD_GAP_CM, LOCAL_SIDE, OBJECTIVE_SCALE, RULE_WEIGHTS, target_issue
from .feng_shui_room_geometry import side_gap
from .placement_polygon import PolygonPlacement, convex_corners

Expr = cp_model.LinearExpr | int
Box = tuple[Expr, Expr, Expr, Expr]

# Provisional seated-use preference from spatial-room-v2, never an access clearance.
DESK_CHAIR_MAX_GAP_CM = 80
# Local use preferences only. Neither implies an accessible route.
CHAIR_PULLBACK_CM = 35
STORAGE_FRONT_CM = 45
# Provisional design preference for adjacent furniture, separate from hard clearances.
NEAR_MIN_GAP_CM = 10
NEAR_MAX_GAP_CM = 30
SIDE_ACCESSORIES = {"floor_lamp", "side_table"}
SIDE_ANCHORS = {"sofa", "armchair", "bed", "desk"}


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
        product_categories: Mapping[str, str | None] | None = None,
        owned_categories: Mapping[str, str] | None = None,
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
                variables.occupied = self._anchor(room, variables, data.wall_anchoring)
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
        products, owned = product_categories or {}, owned_categories or {}
        roles = {
            i.id: products.get(i.product_id)
            if isinstance(i, CatalogueItem)
            else owned.get(i.owned_item_id)
            for i in plan.items
        }
        preferences = self._preferences(room, plan, context, roles)
        # Break ties on new, rectangular layouts only. Do not trade a requested
        # wall, an existing pose or an explicit spatial rule for a style default.
        if (
            (product_categories or owned_categories)
            and not previous_placements
            and not context.policy.require_walkway
            and context.feng_shui is None
            and self.polygon is None
            and len(walls) == 4
        ):
            defaults = self._room_defaults(room, plan, context, roles)
            if defaults:
                preferences = preferences * (sum(limit for _, limit in defaults) + 1) + sum(
                    cost for cost, _ in defaults
                )
                self.has_soft_preferences = True
                self.score_first_grid_candidate = True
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

        Score the first grid candidate for furniture pairs and corners. A further
        rejection can trigger one scored attempt with an entrance aisle.
        Edits with advisory poses keep their preference/movement objective throughout.
        Original pins/fixed owned items keep their exact positions.
        """
        trial = self.model.clone()
        if not self.has_movement_preference and not self.score_first_grid_candidate:
            trial.clear_objective()
        for key, variables in self.items.items():
            if key not in fixed_item_ids:
                for variable in (variables.x, variables.y):
                    cloned = trial.get_int_var_from_proto_index(variable.index)
                    trial.add_modulo_equality(0, cloned, grid_cm)
        return trial

    def entrance_aisle_trial(
        self, grid: cp_model.CpModel, room: Room, context: VerificationContext
    ) -> cp_model.CpModel:
        """Try keeping furniture off the entrance wall. Only the checker proves access."""
        door = next(o for o in room.openings if o.id == context.entrance_id)
        a, b = room.walls()[door.wall]
        if a.x_cm != b.x_cm and a.y_cm != b.y_cm:
            return grid  # No axis-aligned strip along a diagonal entrance.
        length = abs(b.x_cm - a.x_cm) + abs(b.y_cm - a.y_cm)
        aisle = _strip(room, door.wall, 0, length, context.policy.walkway_width_cm)
        trial = grid.clone()
        for item in self.items.values():
            self._separate(item.occupied, aisle, model=trial)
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
    ) -> Box:
        """Choose an ordinary solid wall section; reserve the side-to-wall envelope."""
        envelope = tuple(
            self.model.new_int_var(0, bound, self._name("anchor_edge"))
            for bound in (self.width, self.depth, self.width, self.depth)
        )
        x0, y0, x1, y1 = item.box
        local = {"front": 0, "left": 90, "back": 180, "right": 270}[requirement.side]
        choices = []
        for wall, (a, b) in enumerate(room.walls()):
            if a.x_cm != b.x_cm and a.y_cm != b.y_cm:
                continue
            length = abs(b.x_cm - a.x_cm) + abs(b.y_cm - a.y_cm)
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
                lo >= 0,
                hi <= length,
            ):
                self.model.add(condition).only_enforce_if(active)
            for variable, value in zip(envelope, edges, strict=True):
                self.model.add(variable == value).only_enforce_if(active)
            # Sill height/outward swing do not make an opening a mounting surface.
            for opening in room.openings:
                if opening.wall != wall:
                    continue
                before = self.model.new_bool_var(self._name("anchor_opening"))
                self.model.add(hi <= opening.offset_cm).only_enforce_if([active, before])
                self.model.add(lo >= opening.offset_cm + opening.width_cm).only_enforce_if(
                    [active, before.Not()]
                )
        self.model.add_exactly_one(choices)
        return envelope

    def _separate(self, a: Box, b: Box, *, model: cp_model.CpModel | None = None) -> None:
        if model is None:
            model = self.model
        choices = [model.new_bool_var(self._name("apart")) for _ in range(4)]
        for choice, comparison in zip(
            choices, (a[2] <= b[0], b[2] <= a[0], a[3] <= b[1], b[3] <= a[1]), strict=True
        ):
            model.add(comparison).only_enforce_if(choice)
        model.add_bool_or(choices)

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

    @staticmethod
    def _workstation(
        plan: Plan, context: VerificationContext, roles: Mapping[str, str | None]
    ) -> tuple[str, str] | None:
        """Pair only one unambiguous chair and desk with known front access."""
        chairs = [key for key, category in roles.items() if category == "chair"]
        desks = [key for key, category in roles.items() if category == "desk"]
        if len(chairs) != 1 or len(desks) != 1:
            return None
        chair, desk = chairs[0], desks[0]
        if any(context.access_sides[i] != ["front"] for i in (chair, desk)):
            return None
        for p in plan.preferences:
            if p.type == "far_from" and {p.item, p.target} == {chair, desk}:
                return None
            if p.item == chair and p.type == "facing" and p.target != desk:
                return None
        return chair, desk

    def _room_defaults(
        self,
        room: Room,
        plan: Plan,
        context: VerificationContext,
        roles: Mapping[str, str | None],
    ) -> list[tuple[Expr, int]]:
        """Bounded tie breakers. A local standing spot never certifies a route."""
        pair = self._workstation(plan, context, roles)
        costs: list[tuple[Expr, int]] = []
        beds = [key for key, role in roles.items() if role == "bed"]
        sofas = [key for key, role in roles.items() if role == "sofa"]
        tables = [key for key, role in roles.items() if role == "coffee_table"]
        if len(sofas) == len(tables) == 1:
            costs.append((self._coffee_table_cost(tables[0], sofas[0]), 1))
        if len(beds) == 1 and not any(role in {"sofa", "armchair"} for role in roles.values()):
            for key, role in roles.items():
                if role in SIDE_ACCESSORIES:
                    costs.append((self._bedside_cost(key, beds[0]), 1))
        if pair:
            costs.append((self._use_space_cost(pair[0], room, CHAIR_PULLBACK_CM, behind=True), 1))
        if pair and not any(
            p.type in {"near", "facing"} and {p.item, p.target} == set(pair)
            for p in plan.preferences
        ):
            chair, desk = pair
            bound = 4 * (self.width + self.depth)
            costs.append(
                (
                    self._workstation_penalty(
                        self.items[chair], self.items[desk], bound, 5, compact=True
                    ),
                    3 * bound + 10,
                )
            )
        for key, role in roles.items():
            if role not in {
                "bed",
                "shelf",
                "wardrobe",
                "cabinet",
                "desk",
                "chest_of_drawers",
                "sofa",
                "armchair",
            }:
                continue
            item = self.items[key]
            x, y, right, bottom = item.box
            # A bed touching only at the foot used to tie with a headboard at the wall.
            raised = self.model.new_bool_var(self._name("away_from_wall"))
            for angle, gap in (
                (0, y),
                (90, self.width - right),
                (180, self.depth - bottom),
                (270, x),
            ):
                self.model.add(gap == 0).only_enforce_if(
                    [self._truth(item.rotation == angle), raised.Not()]
                )
            # Do not float the bed into the middle to gain space behind a chair.
            weight = 3 if role in {"bed", "sofa"} else 1
            costs.append((weight * raised, weight))
            if role == "desk" and pair:
                continue  # The chair belongs at the working side.
            # A bed can be used from either side. For storage, prefer each
            # requested side. No forced gap along the entire length of a wall.
            sides = context.access_sides[key]
            if role == "bed":
                costs.append((self._standing_cost(key, ["left", "right"], room, context), 1))
            else:
                for side in sides:
                    costs.append((self._standing_cost(key, [side], room, context), 1))
                # One free standing spot can still leave half the doors blocked
                # by a bed. Prefer space across the front when the room allows it.
                if role in {"wardrobe", "cabinet", "chest_of_drawers"} and "front" in sides:
                    costs.append((self._use_space_cost(key, room, STORAGE_FRONT_CM), 1))
        # One point of furniture usability beats the entire entrance preference.
        # The door swing itself remains a separate hard constraint.
        door = next((o for o in room.openings if o.id == context.entrance_id), None)
        if isinstance(door, DoorOpening):
            scale = len(self.items) + 1
            costs = [(scale * cost, scale * bound) for cost, bound in costs]
            costs.extend(self._entrance_costs(room, door, context.policy.walkway_width_cm))
        return costs

    def _entrance_costs(self, room: Room, door: DoorOpening, gap: int) -> list[tuple[Expr, int]]:
        """Prefer fewer pieces crowding the doorway or its inward swing square."""
        depth = door.width_cm if door.swing == "inward" else 0
        left, top, right, bottom = _strip(room, door.wall, door.offset_cm, door.width_cm, depth)
        costs: list[tuple[Expr, int]] = []
        for item in self.items.values():
            a, b, c, d = item.occupied
            close = self._all(
                [
                    self._truth(c > left - gap),
                    self._truth(d > top - gap),
                    self._truth(a < right + gap),
                    self._truth(b < bottom + gap),
                ]
            )
            costs.append((close, 1))
        return costs

    def _coffee_table_cost(self, table_id: str, sofa_id: str) -> cp_model.IntVar:
        """A table facing the arm of a sofa is less useful than one in front of the seats."""
        table, sofa = self.items[table_id], self.items[sofa_id]
        skip = self.model.new_bool_var(self._name("table_away_from_seats"))
        for angle in (0, 90, 180, 270):
            active = [self._truth(sofa.rotation == angle), skip.Not()]
            gap = side_gap(table.box, sofa.box, angle)
            self.model.add_linear_constraint(gap, 30, 50).only_enforce_if(active)
            # Centre the table to within 5 cm, using doubled coordinates.
            axis = 0 if angle in (0, 180) else 1
            delta = table.box[axis] + table.box[axis + 2] - sofa.box[axis] - sofa.box[axis + 2]
            self.model.add_linear_constraint(delta, -10, 10).only_enforce_if(active)
        return skip

    def _bedside_cost(self, accessory_id: str, bed_id: str) -> cp_model.IntVar:
        """Prefer a table or reading lamp within reach on either side of one bed."""
        accessory, bed = self.items[accessory_id], self.items[bed_id]
        skip = self.model.new_bool_var(self._name("away_from_head"))
        first = self.model.new_bool_var(self._name("bedside_first"))
        self.model.add(accessory.rotation == bed.rotation).only_enforce_if(skip.Not())
        for angle, edge in ((0, 1), (90, 2), (180, 3), (270, 0)):
            active = [skip.Not(), self._truth(bed.rotation == angle)]
            difference = accessory.box[edge] - bed.box[edge]
            self.model.add_linear_constraint(difference, -20, 20).only_enforce_if(active)
            for turn, side in ((90, first), (270, first.Not())):
                gap = side_gap(accessory.box, bed.box, (angle + turn) % 360)
                self.model.add_linear_constraint(gap, 0, NEAR_MAX_GAP_CM).only_enforce_if(
                    [*active, side]
                )
        return skip

    def _use_space_cost(
        self, key: str, room: Room, gap: int, *, behind: bool = False
    ) -> cp_model.IntVar:
        """Prefer room behind a desk chair or in front of storage. Never block a fit."""
        item = self.items[key]
        x, y, right, bottom = item.box
        # Extend only one edge. The rotation describes where the front faces.
        a = x - gap * self._truth(item.rotation == (270 if behind else 90))
        b = y - gap * self._truth(item.rotation == (0 if behind else 180))
        c = right + gap * self._truth(item.rotation == (90 if behind else 270))
        d = bottom + gap * self._truth(item.rotation == (180 if behind else 0))
        skip = self.model.new_bool_var(self._name("use_space_blocked"))
        for constraint in (a >= 0, b >= 0, c <= self.width, d <= self.depth):
            self.model.add(constraint).only_enforce_if(skip.Not())
        others = [v.occupied for k, v in self.items.items() if k != key]
        others.extend(
            (o.x_cm, o.y_cm, o.x_cm + o.w_cm, o.y_cm + o.d_cm)
            for o in (*room.obstacles, *room.keep_free_zones)
        )
        for left, top, end_x, end_y in others:
            self.model.add_bool_or(
                [
                    skip,
                    self._truth(c <= left),
                    self._truth(d <= top),
                    self._truth(a >= end_x),
                    self._truth(b >= end_y),
                ]
            )
        return skip

    def _standing_cost(
        self, key: str, sides: list[str], room: Room, context: VerificationContext
    ) -> cp_model.IntVar:
        """Prefer space at one usable point, without making tight rooms infeasible."""
        size = context.policy.walkway_width_cm
        x = self.model.new_int_var(0, self.width, self._name("standing_x"))
        y = self.model.new_int_var(0, self.depth, self._name("standing_y"))
        skip = self.model.new_bool_var(self._name("no_standing_spot"))
        self.model.add(x + size <= self.width).only_enforce_if(skip.Not())
        self.model.add(y + size <= self.depth).only_enforce_if(skip.Not())
        others = [v.occupied for k, v in self.items.items() if k != key]
        others.extend((o.x_cm, o.y_cm, o.x_cm + o.w_cm, o.y_cm + o.d_cm) for o in room.obstacles)
        for left, top, right, bottom in others:
            self.model.add_bool_or(
                [
                    skip,
                    self._truth(x + size <= left),
                    self._truth(y + size <= top),
                    self._truth(x >= right),
                    self._truth(y >= bottom),
                ]
            )
        item = self.items[key]
        a, b, c, d = item.box
        choices = [skip]
        for side in sides:
            for angle in context.policy.allowed_rotations:
                active = self.model.new_bool_var(self._name("standing_side"))
                choices.append(active)
                self.model.add(item.rotation == angle).only_enforce_if(active)
                direction = (angle + 90 * ("front", "left", "back", "right").index(side)) % 360
                if direction in (0, 180):
                    self.model.add(y == (d if direction == 0 else b - size)).only_enforce_if(active)
                    along, start, end = x, a, c
                else:
                    self.model.add(x == (a - size if direction == 90 else c)).only_enforce_if(
                        active
                    )
                    along, start, end = y, b, d
                self.model.add(2 * along + size >= 2 * start).only_enforce_if(active)
                self.model.add(2 * along + size <= 2 * end).only_enforce_if(active)
        self.model.add_exactly_one(choices)
        return skip

    def _workstation_penalty(
        self,
        chair: ItemVariables,
        desk: ItemVariables,
        bound: int,
        approach_cm: int,
        *,
        compact: bool = False,
    ) -> Expr:
        """Soft distance to a centred seat facing the desk across the access gap."""
        offset = self.model.new_int_var(0, bound, self._name("seat_offset"))
        distance = self.model.new_int_var(0, bound, self._name("seat_gap"))
        turned = self.model.new_bool_var(self._name("seat_turned"))
        for angle in (0, 90, 180, 270):
            active = self._truth(desk.rotation == angle)
            axis = 0 if angle in (0, 180) else 1
            delta = chair.box[axis] + chair.box[axis + 2] - desk.box[axis] - desk.box[axis + 2]
            gap = side_gap(chair.box, desk.box, angle)
            self.model.add(offset >= delta).only_enforce_if(active)
            self.model.add(offset >= -delta).only_enforce_if(active)
            self.model.add(distance >= approach_cm - gap).only_enforce_if(active)
            self.model.add(
                distance >= gap - (20 if compact else max(approach_cm, DESK_CHAIR_MAX_GAP_CM))
            ).only_enforce_if(active)
            self.model.add(chair.rotation == (angle + 180) % 360).only_enforce_if(
                [active, turned.Not()]
            )
        # One approach width for an incorrect facing. All terms in doubled centimetres.
        return offset + 2 * (distance + approach_cm * turned)

    def _adjacency_penalty(
        self, pref: Preference, roles: Mapping[str, str | None], bound: int
    ) -> Expr:
        """Prefer a small edge gap with the shorter edge fully alongside the longer one."""
        gap_cost = self.model.new_int_var(0, bound + NEAR_MIN_GAP_CM, self._name("near_gap"))
        overhang = self.model.new_int_var(0, bound, self._name("overhang"))
        across_x = self.model.new_bool_var(self._name("near_across_x"))
        before = self.model.new_bool_var(self._name("near_before"))
        first, second = pref.item, pref.target
        assert second is not None
        if pref.requires_item_target:
            # Facing down or left, the seated person's left is +x or +y.
            # Select the scoring direction only. Any geometry can still pay the penalty.
            right_side = int(pref.type == "beside_right")
            self.model.add_allowed_assignments(
                [self.items[second].rotation, across_x, before],
                [
                    (0, 1, right_side),
                    (90, 0, right_side),
                    (180, 1, 1 - right_side),
                    (270, 0, 1 - right_side),
                ],
            )
        else:
            for accessory, anchor in ((first, second), (second, first)):
                if roles.get(accessory) in SIDE_ACCESSORIES and roles.get(anchor) in SIDE_ANCHORS:
                    self.model.add_allowed_assignments(
                        [self.items[anchor].rotation, across_x],
                        [(0, 1), (90, 0), (180, 1), (270, 0)],
                    )
        a, b = self.items[first].box, self.items[second].box
        inside = self.model.new_bool_var(self._name("near_inside"))
        for axis, active in enumerate((across_x, across_x.Not())):
            # Either order along the gap axis. Either edge can be shorter on the other axis.
            for left, right, order in ((a, b, before), (b, a, before.Not())):
                gap = right[axis] - left[axis + 2]
                self.model.add(gap_cost >= NEAR_MIN_GAP_CM - gap).only_enforce_if([active, order])
                self.model.add(gap_cost >= gap - NEAR_MAX_GAP_CM).only_enforce_if([active, order])
            for inner, outer, fit in ((a, b, inside), (b, a, inside.Not())):
                self.model.add(overhang >= outer[axis] - inner[axis]).only_enforce_if(
                    [active.Not(), fit]
                )
                self.model.add(overhang >= inner[axis + 2] - outer[axis + 2]).only_enforce_if(
                    [active.Not(), fit]
                )
        return 2 * (gap_cost + overhang)

    @staticmethod
    def _walls(room: Room, side: str | None) -> list[tuple[Point, Point]]:
        """Use the outermost segments, independent of outline winding or start vertex."""
        if side is None:
            return room.walls()

        def coordinate(p: Point) -> int:
            return p.x_cm if side in ("left", "right") else p.y_cm

        extreme = min if side in ("left", "top") else max
        edge = extreme(map(coordinate, room.outline))
        walls = [(a, b) for a, b in room.walls() if coordinate(a) == coordinate(b) == edge]
        # A sloping boundary can have just a vertex at the requested extreme.
        return walls or [(p, p) for p in room.outline if coordinate(p) == edge]

    def _long_side_penalty(self, room: Room, box: Box, bound: int, side: str | None) -> Expr:
        """Distance to a parallel wall, including any overhang beyond its ends."""
        spans = (box[2] - box[0], box[3] - box[1])
        costs = []
        for a, b in self._walls(room, side):
            if a == b:
                return self._wall_penalty(room, box, bound, corner=False, side=side)
            if a.x_cm != b.x_cm and a.y_cm != b.y_cm:
                continue  # Axis-aligned furniture cannot sit flush along a diagonal.
            axis = 0 if a.y_cm == b.y_cm else 1
            start, end = sorted((a.x_cm, b.x_cm) if axis == 0 else (a.y_cm, b.y_cm))
            wall = a.y_cm if axis == 0 else a.x_cm
            gap = self._max([0, wall - box[3 - axis], box[1 - axis] - wall], bound)
            overhang = self._max([0, start - box[axis], box[axis + 2] - end], bound)
            short = self._truth(spans[axis] < spans[1 - axis])
            costs.append(2 * (gap + overhang) + bound * short)
        if not costs:
            return 0
        result = self.model.new_int_var(0, bound, self._name("long_side"))
        self.model.add_min_equality(result, [bound, *costs])
        return result

    def _wall_penalty(
        self, room: Room, box: Box, bound: int, *, corner: bool, side: str | None
    ) -> Expr:
        # A convex corner is a zero-length wall segment.
        segments = [(p, p) for p in convex_corners(room)] if corner else self._walls(room, side)
        x, y, right, bottom = box
        distances = []
        for a, b in segments:
            xgap = self._max([0, min(a.x_cm, b.x_cm) - right, x - max(a.x_cm, b.x_cm)], bound)
            ygap = self._max([0, min(a.y_cm, b.y_cm) - bottom, y - max(a.y_cm, b.y_cm)], bound)
            distances.append(2 * (xgap + ygap))
        penalty = self.model.new_int_var(0, bound, self._name("wall"))
        self.model.add_min_equality(penalty, distances)
        return penalty

    def _target_centres(self, room: Room) -> dict[str, tuple[Expr, Expr]]:
        """Item and feature centres in doubled centimetres, including half-centimetres."""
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
        return targets

    def _point_penalty(
        self, pref: Preference, target: tuple[Expr, Expr], room: Room, bound: int, approach_cm: int
    ) -> Expr:
        item = self.items[pref.item]
        x, y, right, bottom = item.box
        dx, dy = target[0] - (x + right), target[1] - (y + bottom)
        ax, ay = self._abs(dx, bound), self._abs(dy, bound)
        if pref.type == "near":
            return ax + ay
        if pref.type == "far_from":
            return bound - ax - ay
        if pref.type == "side_light":
            window = next(o for o in room.openings if o.id == pref.target)
            a, b = room.walls()[window.wall]
            # Facing along the window wall puts the light to one side.
            horizontal = abs(b.x_cm - a.x_cm) >= abs(b.y_cm - a.y_cm)
            turned = self.model.new_bool_var(self._name("front_or_back_light"))
            self.model.add_allowed_assignments(
                [item.rotation, turned],
                [(angle, int((angle % 180 == 90) != horizontal)) for angle in (0, 90, 180, 270)],
            )
            return ax + ay + 2 * approach_cm * turned

        assert pref.type == "facing"
        # Zero inside the forward 90-degree cone.
        penalty = self.model.new_int_var(0, bound, self._name("facing"))
        for angle, expression in ((0, ax - dy), (90, ay + dx), (180, ax + dy), (270, ay - dx)):
            active = self._truth(item.rotation == angle)
            value = self._max([0, expression], bound)
            self.model.add(penalty == value).only_enforce_if(active)
        return penalty

    def _preferences(
        self,
        room: Room,
        plan: Plan,
        context: VerificationContext,
        roles: Mapping[str, str | None],
    ) -> Expr:
        # All penalties use twice-centimetres, including centre-to-centre distances.
        bound = 4 * (self.width + self.depth)
        targets = self._target_centres(room)
        approach_cm = context.policy.walkway_width_cm
        pair = self._workstation(plan, context, roles) if context.feng_shui is None else None
        self.score_first_grid_candidate = False
        pair_weight = 0
        penalties = []
        for pref in plan.preferences:
            if pair and (
                (pref.type == "near" and {pref.item, pref.target} == set(pair))
                or (pref.type == "facing" and (pref.item, pref.target) == pair)
            ):
                # Score the relationship once. Centre proximity alone rewards sideways chairs.
                pair_weight = max(pair_weight, pref.weight)
                continue
            item = self.items[pref.item]
            if pref.requires_item_target or (
                pref.type == "near" and pref.target in self.items and context.feng_shui is None
            ):
                penalty = self._adjacency_penalty(pref, roles, bound)
                self.score_first_grid_candidate = True
            elif pref.type == "long_side_against_wall":
                penalty = self._long_side_penalty(room, item.box, bound, pref.wall_side)
                self.score_first_grid_candidate = True
            elif pref.type in ("against_wall", "in_corner"):
                corner = pref.type == "in_corner"
                penalty = self._wall_penalty(
                    room, item.box, bound, corner=corner, side=pref.wall_side
                )
                self.score_first_grid_candidate |= corner or pref.wall_side is not None
            else:
                assert pref.target is not None
                penalty = self._point_penalty(pref, targets[pref.target], room, bound, approach_cm)
                self.score_first_grid_candidate |= pref.type == "side_light"
            penalties.append(pref.weight * penalty)
        if pair and pair_weight:
            self.score_first_grid_candidate = True
            chair, desk = pair
            cost = self._workstation_penalty(
                self.items[chair],
                self.items[desk],
                bound,
                approach_cm if context.policy.require_walkway else 5,
                compact=not context.policy.require_walkway,
            )
            penalties.append(pair_weight * cost)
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
