/* Generated from schema/json/bundle.schema.json by json-schema-to-typescript. Do not edit; run: npm run gen:ts */

export interface RoomCraftSchema {
  [k: string]: unknown;
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "CatalogueItem".
 */
export interface CatalogueItem {
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  id: string;
  source: "catalogue";
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  product_id: string;
  snapshot: ProductSnapshot;
  role: "must_have" | "optional";
  /**
   * 1 = most important. Unique within a plan. The revision rule drops the optional item with the highest number first.
   */
  priority: number;
  pinned?: boolean;
}
/**
 * Product data as it was when the plan was made. Prices change; plans stay reproducible.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "ProductSnapshot".
 *
 * This interface was referenced by `undefined`'s JSON-Schema definition
 * via the `patternProperty` "^[a-z][a-z0-9_-]{0,63}$".
 */
export interface ProductSnapshot {
  /**
   * Length in whole centimetres, > 0.
   */
  w_cm: number;
  /**
   * Length in whole centimetres, > 0.
   */
  d_cm: number;
  /**
   * Length in whole centimetres, > 0.
   */
  height_cm: number;
  /**
   * Free space needed in front, e.g. for doors or drawers. 0 if none.
   */
  front_clearance_cm: number;
  /**
   * Amount in whole euro cents.
   */
  price_cents: number;
  /**
   * Delivery fee for this item; counted in the plan total and the budget check.
   */
  delivery_fee_cents: number;
  price_checked_at: string;
}
/**
 * Explicit, versioned domain choices; no implicit production defaults.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "CheckPolicy".
 */
export interface CheckPolicy {
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  id: string;
  /**
   * Length in whole centimetres, > 0.
   */
  walkway_width_cm: number;
  grid_cm?: 5;
  /**
   * Length in whole centimetres, > 0.
   */
  window_clearance_cm: number;
  /**
   * Length in whole centimetres.
   */
  radiator_clearance_cm: number;
  /**
   * @minItems 1
   */
  allowed_rotations: [0 | 90 | 180 | 270, ...(0 | 90 | 180 | 270)[]];
  max_grid_nodes?: number;
}
/**
 * An incomplete check or input mismatch never passes.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "CheckReport".
 */
export interface CheckReport {
  checker_version: string;
  checked_at: string;
  input_hash: string;
  context_hash: string;
  complete: boolean;
  passed: boolean;
  total_cents: number | null;
  input_issues?: InputIssue[];
  violations?: Violation[];
}
/**
 * A mismatch with trusted state, distinct from a measured geometric violation.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "InputIssue".
 */
export interface InputIssue {
  code:
    | "ROOM_MISMATCH"
    | "BUDGET_CHANGED"
    | "CATALOGUE_MISMATCH"
    | "UNKNOWN_PRODUCT"
    | "PRODUCT_CHANGED"
    | "MISSING_REQUIRED_ITEM"
    | "OWNED_ITEM_CHANGED"
    | "PIN_CHANGED"
    | "ROTATION_NOT_ALLOWED"
    | "MISSING_ACCESS_SIDE"
    | "INVALID_ENTRANCE"
    | "GRID_LIMIT";
  item?: string | null;
  detail: string;
}
/**
 * Structured finding. User-facing text is written from these numbers, never generated.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "Violation".
 */
export interface Violation {
  code:
    | "OUT_OF_ROOM"
    | "ITEM_OVERLAP"
    | "OBSTACLE_OVERLAP"
    | "KEEP_FREE_BLOCKED"
    | "DOOR_SWING_BLOCKED"
    | "CLEARANCE_BLOCKED"
    | "WINDOW_BLOCKED"
    | "CEILING_TOO_LOW"
    | "NO_WALKWAY"
    | "OVER_BUDGET"
    | "MISSING_MUST_HAVE"
    | "UNPLACED_ITEM";
  items?: string[];
  /**
   * Opening, obstacle or item the violation is against.
   */
  target?: string | null;
  /**
   * E.g. how far a wardrobe reaches into a door swing.
   */
  amount_cm?: number | null;
  /**
   * E.g. how far the plan is over budget.
   */
  amount_cents?: number | null;
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "DoorOpening".
 */
export interface DoorOpening {
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  id: string;
  /**
   * Index of the wall: wall i runs from outline[i] to outline[i+1].
   */
  wall: number;
  /**
   * Distance from the wall's start corner to the near edge of the opening.
   */
  offset_cm: number;
  /**
   * Length in whole centimetres, > 0.
   */
  width_cm: number;
  kind: "door";
  /**
   * Which end of the opening the hinge is on, seen along the wall's direction.
   */
  hinge: "start" | "end";
  /**
   * Inward doors block a width x width square inside the room; outward doors block nothing.
   */
  swing: "inward" | "outward";
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "ItemPlacement".
 */
export interface ItemPlacement {
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  item: string;
  /**
   * Left edge of the footprint after rotation.
   */
  x_cm: number;
  /**
   * Top edge of the footprint after rotation.
   */
  y_cm: number;
  /**
   * Direction the item's front faces, degrees clockwise on screen. 0 = front faces +y (down), 90 = -x (left), 180 = -y (up), 270 = +x (right). v1 is axis-aligned only.
   */
  rotation: 0 | 90 | 180 | 270;
}
/**
 * Area the user wants kept free of furniture, e.g. a yoga mat spot or in front of a balcony door.
 *
 * Not a physical object (unlike an obstacle): no furniture footprint may overlap it, but door
 * and drawer clearances and the walkway may pass through it.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "KeepFreeZone".
 */
export interface KeepFreeZone {
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  id: string;
  label?: string | null;
  /**
   * Length in whole centimetres.
   */
  x_cm: number;
  /**
   * Length in whole centimetres.
   */
  y_cm: number;
  /**
   * Extent along x.
   */
  w_cm: number;
  /**
   * Extent along y.
   */
  d_cm: number;
}
/**
 * Axis-aligned fixed obstacle, e.g. a radiator or a pillar.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "Obstacle".
 */
export interface Obstacle {
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  id: string;
  kind: "radiator" | "pillar" | "built_in" | "other";
  label?: string | null;
  /**
   * Length in whole centimetres.
   */
  x_cm: number;
  /**
   * Length in whole centimetres.
   */
  y_cm: number;
  /**
   * Extent along x.
   */
  w_cm: number;
  /**
   * Extent along y.
   */
  d_cm: number;
  /**
   * Length in whole centimetres, > 0.
   */
  height_cm: number;
}
/**
 * Furniture the user already owns. The editor is the source of truth for its size and position.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "OwnedItem".
 */
export interface OwnedItem {
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  id: string;
  label: string;
  /**
   * Width in the item's own frame (along its front).
   */
  w_cm: number;
  /**
   * Depth in the item's own frame (front to back).
   */
  d_cm: number;
  /**
   * Length in whole centimetres, > 0.
   */
  height_cm: number;
  /**
   * Free space needed in front, e.g. for wardrobe doors or drawers.
   */
  front_clearance_cm?: number;
  /**
   * fixed: stays where it is; place_anywhere: solver places it; replace: not in the plan.
   */
  mode: "fixed" | "place_anywhere" | "replace";
  /**
   * Required when mode is 'fixed'.
   */
  placement?: Placement | null;
}
/**
 * Top-left corner of the item's footprint *after* rotation, plus rotation.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "Placement".
 */
export interface Placement {
  /**
   * Length in whole centimetres.
   */
  x_cm: number;
  /**
   * Length in whole centimetres.
   */
  y_cm: number;
  /**
   * Direction the item's front faces, degrees clockwise on screen. 0 = front faces +y (down), 90 = -x (left), 180 = -y (up), 270 = +x (right). v1 is axis-aligned only.
   */
  rotation: 0 | 90 | 180 | 270;
}
/**
 * Reference to an owned item in the room. Its size and position come from the room.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "OwnedRef".
 */
export interface OwnedRef {
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  id: string;
  source: "owned";
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  owned_item_id: string;
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "Plan".
 */
export interface Plan {
  schema_version: "1.0";
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  id: string;
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  room_id: string;
  room_revision: number;
  /**
   * Identifies the catalogue version used (format: see docs/decisions.md).
   */
  catalogue_snapshot: string;
  /**
   * Amount in whole euro cents.
   */
  budget_cents: number;
  items: (CatalogueItem | OwnedRef)[];
  preferences?: Preference[];
  placements?: ItemPlacement[];
  /**
   * Empty until the plan has been checked.
   */
  verification?: Verification | null;
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "Preference".
 */
export interface Preference {
  type: "near" | "far_from" | "facing" | "against_wall";
  /**
   * Plan item the preference is about.
   */
  item: string;
  /**
   * Plan item, opening or obstacle id. Required for near/far_from/facing; empty for against_wall.
   */
  target?: string | null;
  weight: number;
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "Verification".
 */
export interface Verification {
  passed: boolean;
  checker_version: string;
  checked_at: string;
  /**
   * compute_input_hash() of the room and plan inputs this result was made for.
   */
  input_hash: string;
  /**
   * Sum of price and delivery fee of all catalogue items.
   */
  total_cents: number;
  violations?: Violation[];
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "Point".
 */
export interface Point {
  /**
   * Length in whole centimetres.
   */
  x_cm: number;
  /**
   * Length in whole centimetres.
   */
  y_cm: number;
}
/**
 * Facts for a backend substitution adapter, not permission to relax constraints.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "RecoveryFeedback".
 */
export interface RecoveryFeedback {
  revision_round: number;
  reason: string;
  violations: Violation[];
  input_issues: InputIssue[];
  protected_item_ids: string[];
  removable_item_ids: string[];
  remaining_time_s: number;
  remaining_candidates: number;
}
/**
 * Ordered K2 evidence; no result claims that a model was called when none was.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "RecoveryResult".
 */
export interface RecoveryResult {
  status: "verified" | "needs_substitution" | "revision_limit" | "stopped";
  /**
   * @minItems 1
   * @maxItems 4
   */
  attempts:
    | [RevisionAttempt]
    | [RevisionAttempt, RevisionAttempt]
    | [RevisionAttempt, RevisionAttempt, RevisionAttempt]
    | [RevisionAttempt, RevisionAttempt, RevisionAttempt, RevisionAttempt];
  feedback: RecoveryFeedback;
  elapsed_s: number;
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "RevisionAttempt".
 */
export interface RevisionAttempt {
  revision_round: number;
  resolved_by: "initial" | "rule" | "agent";
  removed_item_id?: string | null;
  result: SolveResult;
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "SolveResult".
 */
export interface SolveResult {
  status: "verified" | "infeasible" | "timeout" | "search_limit" | "invalid_input" | "error";
  plan?: Plan | null;
  report?: CheckReport | null;
  attempts: number;
  elapsed_s: number;
  reason: string;
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "Room".
 */
export interface Room {
  schema_version: "1.0";
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  id: string;
  /**
   * Incremented on every edit; plans store the revision they were made for.
   */
  revision: number;
  name?: string | null;
  /**
   * Length in whole centimetres, > 0.
   */
  ceiling_height_cm: number;
  /**
   * Corners in clockwise order on screen. Every wall is horizontal or vertical. Bounding box starts at (0, 0).
   *
   * @minItems 4
   */
  outline: [Point, Point, Point, Point, ...Point[]];
  openings?: (DoorOpening | WindowOpening)[];
  obstacles?: Obstacle[];
  sloped_zones?: SlopedZone[];
  /**
   * User-drawn areas where no furniture may stand.
   */
  keep_free_zones?: KeepFreeZone[];
  owned_items?: OwnedItem[];
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "WindowOpening".
 */
export interface WindowOpening {
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  id: string;
  /**
   * Index of the wall: wall i runs from outline[i] to outline[i+1].
   */
  wall: number;
  /**
   * Distance from the wall's start corner to the near edge of the opening.
   */
  offset_cm: number;
  /**
   * Length in whole centimetres, > 0.
   */
  width_cm: number;
  kind: "window";
  /**
   * Length in whole centimetres.
   */
  sill_height_cm: number;
}
/**
 * Sloped ceiling along one whole wall, rising linearly into the room.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "SlopedZone".
 */
export interface SlopedZone {
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  id: string;
  wall: number;
  /**
   * Ceiling height directly at the wall (knee wall).
   */
  low_height_cm: number;
  /**
   * Distance from the wall at which the ceiling reaches ceiling_height_cm.
   */
  full_height_at_cm: number;
}
/**
 * Runtime settings supplied by code, never by an agent proposal.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "SolveLimits".
 */
export interface SolveLimits {
  time_limit_s: number;
  max_candidates: number;
  random_seed?: number;
  num_workers?: number;
}
/**
 * Authoritative constraints, independent of what a candidate plan claims.
 *
 * Only eligible, already validated catalogue entries belong in products. This is a
 * checker input, not a catalogue importer or a shortcut around catalogue eligibility.
 * Access sides are in each item's local frame and rotate with the furniture.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "VerificationContext".
 */
export interface VerificationContext {
  policy: CheckPolicy;
  /**
   * Amount in whole euro cents.
   */
  budget_cents: number;
  catalogue_snapshot: string;
  products: {
    [k: string]: ProductSnapshot;
  };
  required_item_ids?: string[];
  pinned_placements?: ItemPlacement[];
  pinned_product_ids?: {
    /**
     * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
     *
     * This interface was referenced by `undefined`'s JSON-Schema definition
     * via the `patternProperty` "^[a-z][a-z0-9_-]{0,63}$".
     */
    [k: string]: string;
  };
  access_sides: {
    /**
     * This interface was referenced by `undefined`'s JSON-Schema definition
     * via the `patternProperty` "^[a-z][a-z0-9_-]{0,63}$".
     */
    [k: string]: ("front" | "left" | "back" | "right")[];
  };
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  entrance_id: string;
}
