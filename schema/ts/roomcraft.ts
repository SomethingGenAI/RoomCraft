/* Generated from schema/json/bundle.schema.json by json-schema-to-typescript. Do not edit; run: npm run gen:ts */

export interface RoomCraftSchema {
  [k: string]: unknown;
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "AlternativeAttempt".
 */
export interface AlternativeAttempt {
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  product_id: string;
  outcome: string;
  reason?: string | null;
  report?: CheckReport | null;
  solver_candidates?: number;
  elapsed_s?: number;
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
    | "MISSING_ANCHOR_PERMISSION"
    | "INVALID_ENTRANCE"
    | "GRID_LIMIT"
    | "DELIVERY_MISMATCH";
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
    | "ANCHOR_WALL_UNAVAILABLE"
    | "INSTALLATION_CLEARANCE_BLOCKED"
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
 * via the `definition` "AlternativeSearchResult".
 */
export interface AlternativeSearchResult {
  status: "complete" | "limited" | "invalid_input" | "error";
  reason: string;
  source_report?: CheckReport | null;
  alternatives?: CheaperAlternative[];
  attempts?: AlternativeAttempt[];
  excluded?: {
    /**
     * This interface was referenced by `undefined`'s JSON-Schema definition
     * via the `patternProperty` "^[a-z][a-z0-9_-]{0,63}$".
     */
    [k: string]: string;
  };
  elapsed_s: number;
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "CheaperAlternative".
 */
export interface CheaperAlternative {
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  product_id: string;
  cosine_similarity: number;
  delivered_savings_cents: number;
  unit_price_difference_cents: number;
  size_difference: SizeDifference;
  result: SolveResult;
  context: VerificationContext;
}
/**
 * Replacement minus original dimensions; positive means larger.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "SizeDifference".
 */
export interface SizeDifference {
  w_cm: number;
  d_cm: number;
  height_cm: number;
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "SolveResult".
 */
export interface SolveResult {
  status: "verified" | "infeasible" | "timeout" | "search_limit" | "invalid_input" | "error";
  plan?: Plan | null;
  report?: CheckReport | null;
  feng_shui?: FengShuiReport | FengShuiRoomReport | null;
  attempts: number;
  elapsed_s: number;
  reason: string;
  /**
   * Proven selection or fixed-placement conflicts, independent of an arbitrary trial. Empty when no measured cause was established; report describes checked placements.
   */
  conflicts?: Violation[];
  /**
   * A bounded grid-aligned feasibility search followed a failed walkway check.
   */
  grid_search_attempted?: boolean;
  rejected_candidates?: number;
  first_candidate_rejection?: CheckReport | null;
  candidate_rejection_codes?: {
    [k: string]: number;
  };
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
  /**
   * Order-level delivery. None retains legacy per-item snapshot fees.
   */
  delivery?: DeliverySummary | null;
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
 * via the `definition` "DeliverySummary".
 */
export interface DeliverySummary {
  postal_code: string;
  orders: DeliveryOrder[];
  fulfilment_mode?: "delivery" | "self_transport";
  product_subtotal_cents?: number | null;
  pickup_store_id?: string | null;
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "DeliveryOrder".
 */
export interface DeliveryOrder {
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  rule_id: string;
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  retailer_id: string;
  /**
   * @minItems 1
   */
  item_ids: [string, ...string[]];
  /**
   * Amount in whole euro cents.
   */
  subtotal_cents: number;
  /**
   * Amount in whole euro cents.
   */
  fee_cents: number;
  tariff_subtotal_cents?: number | null;
  /**
   * Amount in whole euro cents.
   */
  surcharge_cents?: number;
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
 * This interface was referenced by `undefined`'s JSON-Schema definition
 * via the `patternProperty` "^[a-z][a-z0-9_-]{0,63}$".
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "ProductSnapshot".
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
  wall_anchoring?: WallAnchoring | null;
  /**
   * Free space needed in front, e.g. for doors or drawers. 0 if none.
   */
  front_clearance_cm: number;
  /**
   * Operating space outside the local left edge.
   */
  left_clearance_cm?: number;
  /**
   * Operating space behind the true local front.
   */
  back_clearance_cm?: number;
  /**
   * Operating space outside the local right edge.
   */
  right_clearance_cm?: number;
  /**
   * Amount in whole euro cents.
   */
  price_cents: number;
  delivery_mode?: "per_item" | "order";
  /**
   * Per-item fee in legacy mode. Must be zero in order mode; the trusted order quotation then supplies delivery charges.
   */
  delivery_fee_cents: number;
  price_checked_at: string;
  /**
   * @maxItems 33
   */
  purchase_lines?: PurchaseLine[];
}
/**
 * Floor-standing furniture with one wall restraint side and explicit wall gaps.
 *
 * The entire side and the gap to the wall are reserved, conservatively. An explicit
 * clearance_above_cm adds a permanent installed-headroom/manufacturer minimum-ceiling
 * requirement across that envelope. None records no additional installed constraint,
 * not a sourced zero. Temporary assembly/tool space and the assembly/tilting path
 * are outside final-layout verification; geometry does not certify fixing strength.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "WallAnchoring".
 */
export interface WallAnchoring {
  side: "front" | "left" | "back" | "right";
  /**
   * Length in whole centimetres.
   */
  min_gap_cm: number;
  /**
   * Length in whole centimetres.
   */
  max_gap_cm: number;
  clearance_above_cm?: number | null;
}
/**
 * One exact SKU in an indivisible, reviewed furniture assembly.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "PurchaseLine".
 */
export interface PurchaseLine {
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  product_id: string;
  quantity: number;
  title: string;
  product_url: string;
  /**
   * Amount in whole euro cents.
   */
  unit_price_cents: number;
  price_checked_at: string;
  delivery_terms?: DeliveryProductTerms | null;
}
/**
 * Trusted sourced terms for one sellable unit, including all of its packages.
 *
 * This interface was referenced by `undefined`'s JSON-Schema definition
 * via the `patternProperty` "^[a-z][a-z0-9_-]{0,63}$".
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "DeliveryProductTerms".
 */
export interface DeliveryProductTerms {
  reference_price_cents?: number | null;
  surcharge_cents?: number | null;
  /**
   * @maxItems 100
   */
  packages?: DeliveryPackage[];
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "DeliveryPackage".
 */
export interface DeliveryPackage {
  w_cm: number;
  d_cm: number;
  h_cm: number;
  weight_g: number;
  quantity?: number;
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
 * via the `definition` "Preference".
 */
export interface Preference {
  /**
   * Soft spatial relation. beside_left and beside_right place the item alongside the target from the perspective of someone facing in the target's front direction.
   */
  type:
    | "near"
    | "far_from"
    | "facing"
    | "against_wall"
    | "in_corner"
    | "beside_left"
    | "beside_right"
    | "long_side_against_wall"
    | "side_light";
  /**
   * Plan item the preference is about.
   */
  item: string;
  /**
   * Another plan item for beside_left or beside_right. A plan item, opening or obstacle for near, far_from or facing. A window for side_light. Empty for against_wall, long_side_against_wall and in_corner.
   */
  target?: string | null;
  /**
   * Requested room side on the floor plan, only for wall preferences.
   */
  wall_side?: ("left" | "right" | "top" | "bottom") | null;
  weight: number;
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
   * Trusted verification context identity. Legacy records require rechecking.
   */
  context_hash?: string | null;
  /**
   * Product prices plus order charges or legacy per-item delivery.
   */
  total_cents: number;
  violations?: Violation[];
}
/**
 * Soft preferences for a checked layout, separate from hard verification.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "FengShuiReport".
 */
export interface FengShuiReport {
  profile: "spatial-bedroom-v1";
  input_hash: string;
  context_hash: string;
  objective_mode: "spatial_soft_objective" | "grid_feasibility_without_soft_objective" | "recheck_only";
  rules: FengShuiRuleResult[];
  satisfied: number;
  unsatisfied: number;
  not_assessed: number;
  weighted_penalty: number;
  limitations: string[];
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "FengShuiRuleResult".
 */
export interface FengShuiRuleResult {
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  item_id: string;
  rule_id: "solid_headboard_support" | "avoid_headboard_window" | "avoid_foot_door_alignment";
  status: "satisfied" | "unsatisfied" | "not_assessed";
  reason: string;
  weight: number;
  source_ids: string[];
  facts: FengShuiFacts;
}
/**
 * Measured geometry; missing semantics leaves the measurements absent.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "FengShuiFacts".
 */
export interface FengShuiFacts {
  headboard_direction?: (0 | 90 | 180 | 270) | null;
  edge_length_cm?: number | null;
  minimum_wall_gap_cm?: number | null;
  maximum_opening_overlap_cm?: number | null;
  wall_ids?: number[];
  opening_ids?: string[];
  support_gap_limit_cm?: 5;
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "FengShuiRoomReport".
 */
export interface FengShuiRoomReport {
  profile?: "spatial-room-v2";
  input_hash: string;
  context_hash: string;
  objective_mode: "spatial_soft_objective" | "grid_feasibility_without_soft_objective" | "recheck_only";
  policy: FengShuiRoomPolicy;
  rules: FengShuiRoomRuleResult[];
  satisfied: number;
  unsatisfied: number;
  not_assessed: number;
  weighted_penalty: number;
  limitations: string[];
}
/**
 * Provisional layout preferences, not sourced standards or hard access limits.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "FengShuiRoomPolicy".
 */
export interface FengShuiRoomPolicy {
  id?: "roomcraft-spatial-room-v2";
  support_gap_cm?: number;
  desk_use_offset_cm?: number;
  entry_depth_cm?: number;
  desk_chair_max_gap_cm?: number;
  conversation_max_gap_cm?: number;
  coffee_gap_min_cm?: number;
  coffee_gap_max_cm?: number;
  side_table_max_gap_cm?: number;
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "FengShuiRoomRuleResult".
 */
export interface FengShuiRoomRuleResult {
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  item_id: string;
  rule_id:
    | "clear_entrance"
    | "headboard_support"
    | "headboard_away_from_window"
    | "feet_away_from_door"
    | "entrance_in_front"
    | "away_from_door_line"
    | "sofa_back_support"
    | "chair_at_desk"
    | "seating_faces_together"
    | "coffee_table_near_seating"
    | "side_table_beside"
    | "storage_contents"
    | "mirror_reflection"
    | "lighting_quality"
    | "role_confirmation";
  title: string;
  status: "satisfied" | "unsatisfied" | "not_assessed";
  reason: string;
  weight: number;
  source_ids: string[];
  facts: FengShuiRoomFacts;
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "FengShuiRoomFacts".
 */
export interface FengShuiRoomFacts {
  role?:
    | (
        | "bed"
        | "desk"
        | "chair"
        | "sofa"
        | "stool"
        | "coffee_table"
        | "side_table"
        | "open_storage_table"
        | "storage"
        | "mirror"
        | "floor_lamp"
      )
    | null;
  related_item_id?: string | null;
  direction?: (0 | 90 | 180 | 270) | null;
  gap_cm?: number | null;
  minimum_gap_cm?: number | null;
  maximum_gap_cm?: number | null;
  wall_ids?: number[];
  opening_ids?: string[];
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
  delivery?: DeliveryContext | null;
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
  pinned_assemblies?: {
    /**
     * This interface was referenced by `undefined`'s JSON-Schema definition
     * via the `patternProperty` "^[a-z][a-z0-9_-]{0,63}$".
     */
    [k: string]: PurchaseIdentity[];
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
  feng_shui?: FengShuiConfig | FengShuiRoomConfig | null;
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
  /**
   * Require a route from the entrance to each required furniture side.
   */
  require_walkway?: boolean;
  include_catalogue_use_clearance?: boolean;
  /**
   * Minimum upright height across walking envelopes and reserved use rectangles on required access sides. None preserves legacy checks without standing headroom.
   */
  standing_headroom_cm?: number | null;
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
 * Backend-owned tariffs and product grouping, never supplied by an agent.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "DeliveryContext".
 */
export interface DeliveryContext {
  postal_code: string;
  rules: {
    [k: string]: DeliveryRule;
  };
  product_rule_ids: {
    /**
     * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
     *
     * This interface was referenced by `undefined`'s JSON-Schema definition
     * via the `patternProperty` "^[a-z][a-z0-9_-]{0,63}$".
     */
    [k: string]: string;
  };
  product_terms?: {
    [k: string]: DeliveryProductTerms;
  };
  fulfilment_mode?: "delivery" | "self_transport";
  pickup_store_id?: string | null;
}
/**
 * One validated fulfilment group; unsupported conditional tariffs remain ineligible.
 *
 * This interface was referenced by `undefined`'s JSON-Schema definition
 * via the `patternProperty` "^[a-z][a-z0-9_-]{0,63}$".
 *
 * This interface was referenced by `undefined`'s JSON-Schema definition
 * via the `patternProperty` "^[a-z][a-z0-9_-]{0,63}$".
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "DeliveryRule".
 */
export interface DeliveryRule {
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  id: string;
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  retailer_id: string;
  country?: "DE";
  /**
   * Listed destinations; empty only with country_scope.
   */
  postal_codes?: string[];
  /**
   * Explicit Germany-wide tariff scope instead of listed postcodes.
   */
  country_scope?: "DE" | null;
  /**
   * Additional EUR cents charged once per order at a listed postcode, on top of the base tariff and any per-unit product surcharges.
   */
  postal_code_surcharges?: {
    /**
     * Amount in whole euro cents.
     *
     * This interface was referenced by `undefined`'s JSON-Schema definition
     * via the `patternProperty` "^[0-9]{5}$".
     */
    [k: string]: number;
  };
  mode: "per_order" | "per_item";
  fee_cents?: number | null;
  free_at_subtotal_cents?: number | null;
  /**
   * @maxItems 100
   */
  subtotal_bands?: DeliveryBand[];
  subtotal_basis?: "purchase" | "reference";
  /**
   * Require each purchase price to equal its sourced regular/reference price; discounted or second-chance purchases cannot inherit this tariff.
   */
  regular_price_only?: boolean;
  product_surcharges?: boolean;
  limits?: DeliveryLimits | null;
  /**
   * Exact purchased SKU quantities and unit prices for this retailer's entire selected basket, after expanding assemblies. None means a general sourced tariff. An exact quote cannot cover subsets, supersets, changed prices or split service groups.
   */
  exact_basket?: [DeliveryBasketLine, ...DeliveryBasketLine[]] | null;
}
/**
 * An explicit half-open price interval; a gap means no supported quote.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "DeliveryBand".
 */
export interface DeliveryBand {
  /**
   * Amount in whole euro cents.
   */
  min_subtotal_cents: number;
  max_subtotal_cents?: number | null;
  /**
   * Amount in whole euro cents.
   */
  fee_cents: number;
}
/**
 * Inclusive ceilings, all enforced simultaneously against packed goods.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "DeliveryLimits".
 */
export interface DeliveryLimits {
  max_order_weight_g?: number | null;
  max_order_volume_cm3?: number | null;
  max_package_weight_g?: number | null;
  max_package_volume_cm3?: number | null;
  max_package_length_cm?: number | null;
  max_package_dimensions_cm?: [unknown, unknown, unknown] | null;
}
/**
 * One purchased SKU in an exact retailer basket quote; money is EUR cents.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "DeliveryBasketLine".
 */
export interface DeliveryBasketLine {
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  product_id: string;
  quantity: number;
  /**
   * Amount in whole euro cents.
   */
  unit_price_cents: number;
}
/**
 * Original SKU and quantity bound to a user-pinned assembly, independent of prices.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "PurchaseIdentity".
 */
export interface PurchaseIdentity {
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  product_id: string;
  quantity: number;
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "FengShuiConfig".
 */
export interface FengShuiConfig {
  profile?: "spatial-bedroom-v1";
  beds?: FengShuiBed[];
}
/**
 * User-designated bed/headboard edge, bound to the confirmed source version.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "FengShuiBed".
 */
export interface FengShuiBed {
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  item_id: string;
  product_id?: string | null;
  owned_item_id?: string | null;
  catalogue_snapshot?: string | null;
  room_revision?: number | null;
  headboard_side?: ("front" | "left" | "back" | "right") | null;
  semantics_confirmed?: boolean;
}
/**
 * Optional role-aware spatial profile. Existing bedroom-v1 remains a separate contract.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "FengShuiRoomConfig".
 */
export interface FengShuiRoomConfig {
  profile?: "spatial-room-v2";
  targets?: FengShuiTarget[];
  relationships?: FengShuiRelationship[];
  policy?: FengShuiRoomPolicy;
}
/**
 * Confirmed use of one current item; no role or human gaze inferred from its name.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "FengShuiTarget".
 */
export interface FengShuiTarget {
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  item_id: string;
  product_id?: string | null;
  owned_item_id?: string | null;
  catalogue_snapshot?: string | null;
  room_revision?: number | null;
  role:
    | "bed"
    | "desk"
    | "chair"
    | "sofa"
    | "stool"
    | "coffee_table"
    | "side_table"
    | "open_storage_table"
    | "storage"
    | "mirror"
    | "floor_lamp";
  semantics_confirmed?: boolean;
  support_side?: ("front" | "left" | "back" | "right") | null;
  facing_side?: ("front" | "left" | "back" | "right") | null;
  use_side?: ("front" | "left" | "back" | "right") | null;
}
/**
 * An explicit functional pairing, never an inferred nearest neighbour.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "FengShuiRelationship".
 */
export interface FengShuiRelationship {
  kind: "desk_chair" | "conversation" | "coffee_table_seating" | "side_table_support";
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  item_id: string;
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  target_item_id: string;
  confirmed?: boolean;
}
/**
 * An assertion from the catalogue review process, not an agent tool argument.
 *
 * A hash binds the assertion to the exact content reviewed. It is not a signature;
 * the import/API boundary must control who can supply approval records.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "Approval".
 */
export interface Approval {
  content_hash: string;
  reviewed_by: string;
  reviewed_at: string;
  rationale: string;
}
/**
 * One reviewed use configuration, including the base product and all required parts.
 *
 * Dimensions describe the complete usable assembly in the base product's axes. Source
 * evidence must establish compatibility and the complete envelope; frame height alone
 * or the sum of unrelated component heights does not establish it.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "AssemblyEvidence".
 */
export interface AssemblyEvidence {
  configuration: string;
  dimensions: DimensionsEvidence;
  /**
   * @minItems 1
   * @maxItems 32
   */
  parts: [AssemblyPart, ...AssemblyPart[]];
  /**
   * @minItems 1
   * @maxItems 32
   */
  compatibility_evidence: [Evidence, ...Evidence[]];
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "DimensionsEvidence".
 */
export interface DimensionsEvidence {
  width: SourceLength;
  depth: SourceLength;
  height: SourceLength;
  kind: "assembled" | "packaging";
  evidence: Evidence;
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "SourceLength".
 */
export interface SourceLength {
  value: string;
  unit: "mm" | "cm" | "m";
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "Evidence".
 */
export interface Evidence {
  url: string;
  observed_at: string;
  locator: string;
  /**
   * Untrusted source text; never executable instructions.
   */
  excerpt: string;
}
/**
 * Additional purchase, embedded in the parent product's content-bound review.
 *
 * This is not a standalone solver item. All facts, quantity and compatibility must be
 * reviewed with the complete assembly. Parts cannot contain further assemblies.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "AssemblyPart".
 */
export interface AssemblyPart {
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  product_id: string;
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  retailer_id: string;
  variant_id: string;
  title: string;
  product_url: string;
  quantity: number;
  identity_evidence: Evidence;
  dimensions: DimensionsEvidence;
  price: PriceEvidence;
  availability: AvailabilityEvidence;
  /**
   * @minItems 1
   * @maxItems 32
   */
  use_evidence: [Evidence, ...Evidence[]];
  fulfilment?: FulfilmentEvidence | null;
  /**
   * Unknown delivery may be retained in research; it blocks assembly eligibility.
   */
  delivery_rule_id?: string | null;
  /**
   * @maxItems 100
   */
  delivery_rule_ids?: string[];
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "PriceEvidence".
 */
export interface PriceEvidence {
  amount: string;
  currency: string;
  evidence: Evidence;
  valid_from?: string | null;
  /**
   * Exclusive end of a sourced price validity interval.
   */
  valid_until?: string | null;
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "AvailabilityEvidence".
 */
export interface AvailabilityEvidence {
  state: "available" | "unavailable" | "unknown";
  postal_codes?: string[];
  evidence: Evidence;
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "FulfilmentEvidence".
 */
export interface FulfilmentEvidence {
  reference_price?: PriceEvidence | null;
  surcharge?: PriceEvidence | null;
  /**
   * @maxItems 100
   */
  packages?: PackageEvidence[];
  /**
   * Source package enumeration is complete; product approval is still required.
   */
  packages_complete?: boolean;
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "PackageEvidence".
 */
export interface PackageEvidence {
  dimensions: DimensionsEvidence;
  weight: SourceMass;
  quantity?: number;
  evidence: Evidence;
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "SourceMass".
 */
export interface SourceMass {
  value: string;
  unit: "g" | "kg";
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "CatalogueDelivery".
 */
export interface CatalogueDelivery {
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  id: string;
  rule?: DeliveryRule | null;
  evidence: Evidence;
  approval?: Approval | null;
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "CatalogueFile".
 */
export interface CatalogueFile {
  schema_version: "1.0";
  policy: CataloguePolicy;
  products: CatalogueProduct[];
  delivery_rules: CatalogueDelivery[];
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "CataloguePolicy".
 */
export interface CataloguePolicy {
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  id: string;
  max_price_age_hours: number;
  max_availability_age_hours: number;
  max_delivery_age_hours: number;
  /**
   * @minItems 1
   */
  style_tags: [string, ...string[]];
  heuristics?: {
    [k: string]: ClearanceHeuristic;
  };
  allowed_bed_access_profiles?: ("single_left" | "single_right")[];
  approval?: Approval | null;
}
/**
 * This interface was referenced by `undefined`'s JSON-Schema definition
 * via the `patternProperty` "^[a-z][a-z0-9_-]{0,63}$".
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "ClearanceHeuristic".
 */
export interface ClearanceHeuristic {
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  id: string;
  method: "equal_leaves" | "depth_ratio" | "fixed_allowance";
  /**
   * @minItems 1
   */
  categories: [string, ...string[]];
  numerator?: number | null;
  denominator?: number | null;
  /**
   * Explicit policy minimum for a depth-derived use allowance.
   */
  minimum_cm?: number;
  /**
   * Explicit assumed human-use space on a source-reviewed mechanically fixed side, or the human term of motion_with_allowance. Only fixed_allowance rules use this field; unknown movement remains unknown.
   */
  allowance_cm?: number | null;
  rationale: string;
  /**
   * @minItems 1
   */
  validation_evidence: [string, ...string[]];
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "CatalogueProduct".
 */
export interface CatalogueProduct {
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  id: string;
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  retailer_id: string;
  variant_id: string;
  product_url: string;
  title: string;
  /**
   * Reviewed use configuration or a material difference from the retailer image.
   */
  configuration_note?: string | null;
  category?: string | null;
  style_tags?: string[];
  image_url?: string | null;
  image_sha256?: string | null;
  identity_evidence?: Evidence | null;
  dimensions?: DimensionsEvidence | null;
  price?: PriceEvidence | null;
  availability?: AvailabilityEvidence | null;
  clearance?: ClearanceEvidence | null;
  access_sides?: ("front" | "left" | "back" | "right")[];
  /**
   * Reviewed one-person access choices for this exact complete fixed bed. Only the unused human-use allowance may be removed; source mechanics stay enforced.
   */
  allowed_bed_access_profiles?: ("single_left" | "single_right")[];
  access_evidence?: Evidence | null;
  complete_for_use?: boolean | null;
  required_component_ids?: string[];
  assembly?: AssemblyEvidence | null;
  installation?: ("freestanding" | "wall_anchored" | "wall_mounted" | "other") | null;
  wall_anchoring?: WallAnchoringEvidence | null;
  /**
   * Source notes for component and installation review; not approval.
   *
   * @maxItems 32
   */
  use_evidence?: Evidence[];
  fulfilment?: FulfilmentEvidence | null;
  delivery_rule_id?: string | null;
  /**
   * Explicit alternative exact-basket quote references. Use this list or the legacy single reference, never both. Selection must resolve a complete current quote.
   *
   * @maxItems 100
   */
  delivery_rule_ids?: string[];
  approval?: Approval | null;
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "ClearanceEvidence".
 */
export interface ClearanceEvidence {
  /**
   * fixed_allowance asserts a source-reviewed mechanically fixed front plus assumed human-use space; motion_with_allowance adds an explicit source-reviewed mechanical upper bound to that policy's fixed human-use allowance. Neither method bounds unknown mechanism movement.
   */
  method:
    | "measured"
    | "no_motion"
    | "door_leaf"
    | "equal_leaves"
    | "depth_ratio"
    | "fixed_allowance"
    | "motion_with_allowance";
  /**
   * For motion_with_allowance, the reviewed upper bound on mechanical extension beyond the complete closed assembly, distinct from human-use space. Explicit zero requires review establishing internally sliding motion with no external extension; missing or unknown motion is not zero.
   */
  extent?: SourceLength | null;
  leaf_count?: number | null;
  equal_leaves_confirmed?: boolean;
  heuristic_id?: string | null;
  other_sides_cm?: {
    /**
     * Length in whole centimetres.
     */
    [k: string]: number;
  };
  /**
   * Policy use allowance for a side without a direct measurement. A fixed allowance requires source-reviewed no-motion construction on that side.
   */
  side_heuristic_ids?: {
    /**
     * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
     */
    [k: string]: string;
  };
  evidence: Evidence;
}
/**
 * Sourced final wall gaps and any additional permanent installed headroom.
 *
 * clearance_above preserves a known manufacturer minimum-ceiling requirement as
 * its excess above assembled height. None records no additional installed limit;
 * temporary assembly/tool workspace is outside the final-layout contract.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "WallAnchoringEvidence".
 */
export interface WallAnchoringEvidence {
  side: "front" | "left" | "back" | "right";
  min_gap: SourceLength;
  max_gap: SourceLength;
  clearance_above?: SourceLength | null;
  evidence: Evidence;
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "CatalogueMedia".
 */
export interface CatalogueMedia {
  catalogue_snapshot: string;
  recorded_at: string;
  /**
   * @maxItems 500
   */
  products: ProductMedia[];
  /**
   * @maxItems 250
   */
  variant_groups?: VariantGroup[];
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "ProductMedia".
 */
export interface ProductMedia {
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  product_id: string;
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  retailer_id: string;
  variant_id: string;
  product_url: string;
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  family_id: string;
  family_name: string;
  family_evidence: Evidence;
  colour_label?: string | null;
  alt_text: string;
  configuration_note?: string | null;
  photo?: PhotoReference | null;
  missing_reason?: ("not_sourced" | "retrieval_failed" | "identity_unconfirmed") | null;
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "PhotoReference".
 */
export interface PhotoReference {
  original_url: string;
  source_hash: string;
  evidence: Evidence;
  byte_length?: number | null;
  width_px?: number | null;
  height_px?: number | null;
  mime_type?: ("image/jpeg" | "image/png" | "image/webp" | "image/avif") | null;
  rights: ImageRights;
}
/**
 * An operator's sourced rights record, never supplied by the recommendation model.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "ImageRights".
 */
export interface ImageRights {
  status: "unconfirmed" | "permitted" | "restricted";
  /**
   * @maxItems 6
   */
  permitted_uses?:
    | []
    | ["external_display" | "download" | "redistribute" | "transform" | "rehost_display" | "derivative_display"]
    | [
        "external_display" | "download" | "redistribute" | "transform" | "rehost_display" | "derivative_display",
        "external_display" | "download" | "redistribute" | "transform" | "rehost_display" | "derivative_display"
      ]
    | [
        "external_display" | "download" | "redistribute" | "transform" | "rehost_display" | "derivative_display",
        "external_display" | "download" | "redistribute" | "transform" | "rehost_display" | "derivative_display",
        "external_display" | "download" | "redistribute" | "transform" | "rehost_display" | "derivative_display"
      ]
    | [
        "external_display" | "download" | "redistribute" | "transform" | "rehost_display" | "derivative_display",
        "external_display" | "download" | "redistribute" | "transform" | "rehost_display" | "derivative_display",
        "external_display" | "download" | "redistribute" | "transform" | "rehost_display" | "derivative_display",
        "external_display" | "download" | "redistribute" | "transform" | "rehost_display" | "derivative_display"
      ]
    | [
        "external_display" | "download" | "redistribute" | "transform" | "rehost_display" | "derivative_display",
        "external_display" | "download" | "redistribute" | "transform" | "rehost_display" | "derivative_display",
        "external_display" | "download" | "redistribute" | "transform" | "rehost_display" | "derivative_display",
        "external_display" | "download" | "redistribute" | "transform" | "rehost_display" | "derivative_display",
        "external_display" | "download" | "redistribute" | "transform" | "rehost_display" | "derivative_display"
      ]
    | [
        "external_display" | "download" | "redistribute" | "transform" | "rehost_display" | "derivative_display",
        "external_display" | "download" | "redistribute" | "transform" | "rehost_display" | "derivative_display",
        "external_display" | "download" | "redistribute" | "transform" | "rehost_display" | "derivative_display",
        "external_display" | "download" | "redistribute" | "transform" | "rehost_display" | "derivative_display",
        "external_display" | "download" | "redistribute" | "transform" | "rehost_display" | "derivative_display",
        "external_display" | "download" | "redistribute" | "transform" | "rehost_display" | "derivative_display"
      ];
  evidence?: Evidence | null;
  scope: string;
  expires_at?: string | null;
  grant?: ImagePermissionGrant | null;
}
/**
 * Structured human/operator assertions; schema validation cannot adjudicate a licence.
 *
 * The trusted intake process must restrict who supplies these assertions and confirm
 * the grantor's authority, licence applicability and all source conditions. A source
 * merely mentioning permissions cannot replace an affirmative grant assertion.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "ImagePermissionGrant".
 */
export interface ImagePermissionGrant {
  basis: "explicit_licence" | "written_rights_holder_grant";
  grantor: string;
  grant_quote: string;
  affirmative_grant_confirmed: true;
  intended_use: "roomcraft_product_recommendations_and_furnishing_plans";
  /**
   * @minItems 1
   * @maxItems 2
   */
  audiences: ["public_web" | "classroom_demo"] | ["public_web" | "classroom_demo", "public_web" | "classroom_demo"];
  conditions: string;
  scope_and_conditions_confirmed: true;
  subject: ImageGrantSubject;
  reviewed_by: string;
  reviewed_at: string;
}
/**
 * Exact variant/photo covered by the operator's rights assertion, not a family grant.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "ImageGrantSubject".
 */
export interface ImageGrantSubject {
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  product_id: string;
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  retailer_id: string;
  variant_id: string;
  original_url: string;
  source_hash: string;
}
/**
 * Only source-reviewed interchangeable configurations belong in a colour control.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "VariantGroup".
 */
export interface VariantGroup {
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  id: string;
  label: string;
  /**
   * @minItems 2
   * @maxItems 32
   */
  product_ids: [string, string, ...string[]];
  /**
   * @minItems 1
   * @maxItems 32
   */
  evidence: [Evidence, ...Evidence[]];
  configuration: string;
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "CatalogueProductView".
 */
export interface CatalogueProductView {
  facts: GroundedCatalogueProduct;
  title: string;
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  retailer_id: string;
  colour_label: string | null;
  image_url: string | null;
  image_alt: string;
  photo_status: "ready" | "missing" | "rights_unconfirmed" | "restricted" | "permission_expired";
  compatible_variant_product_ids: string[];
  price_checked_at: string;
  /**
   * Validated catalogue geometry and directional operating clearances for a draft preview. This is not a room-fit certificate or an ergonomic assessment.
   */
  planning_snapshot?: ProductSnapshot | null;
}
/**
 * Code-selected trusted numbers plus explicitly untrusted text for the existing agent.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "GroundedCatalogueProduct".
 */
export interface GroundedCatalogueProduct {
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  product_id: string;
  variant_id: string;
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  category: string;
  /**
   * Amount in whole euro cents.
   */
  merchandise_cents: number;
  /**
   * Length in whole centimetres, > 0.
   */
  width_cm: number;
  /**
   * Length in whole centimetres, > 0.
   */
  depth_cm: number;
  /**
   * Length in whole centimetres, > 0.
   */
  height_cm: number;
  product_url: string;
  /**
   * @maxItems 100
   */
  source_attribute_tags: string[];
  untrusted_retailer_text: string;
  configuration_note?: string | null;
}
/**
 * Current approved quote choices, deliberately not a resolved DeliveryContext.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "CatalogueQuoteOptions".
 */
export interface CatalogueQuoteOptions {
  rules: {
    [k: string]: DeliveryRule;
  };
  product_rule_ids: {
    /**
     * This interface was referenced by `undefined`'s JSON-Schema definition
     * via the `patternProperty` "^[a-z][a-z0-9_-]{0,63}$".
     */
    [k: string]: string[];
  };
  rejected?: {
    /**
     * This interface was referenced by `undefined`'s JSON-Schema definition
     * via the `patternProperty` "^[a-z][a-z0-9_-]{0,63}$".
     */
    [k: string]: {
      /**
       * This interface was referenced by `undefined`'s JSON-Schema definition
       * via the `patternProperty` "^[a-z][a-z0-9_-]{0,63}$".
       */
      [k: string]: EligibilityIssue[];
    };
  };
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "EligibilityIssue".
 */
export interface EligibilityIssue {
  field: string;
  code:
    | "MISSING"
    | "UNREVIEWED"
    | "REVIEW_OUTDATED"
    | "FUTURE_EVIDENCE"
    | "STALE"
    | "UNSUPPORTED"
    | "UNAVAILABLE"
    | "DESTINATION"
    | "INCOMPLETE_PRODUCT"
    | "INVALID_VALUE";
  detail: string;
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "CatalogueRAGContext".
 */
export interface CatalogueRAGContext {
  catalogue_snapshot: string;
  request_hash: string;
  preference_revision: number;
  /**
   * @maxItems 20
   */
  products:
    | []
    | [GroundedCatalogueProduct]
    | [GroundedCatalogueProduct, GroundedCatalogueProduct]
    | [GroundedCatalogueProduct, GroundedCatalogueProduct, GroundedCatalogueProduct]
    | [GroundedCatalogueProduct, GroundedCatalogueProduct, GroundedCatalogueProduct, GroundedCatalogueProduct]
    | [
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct
      ]
    | [
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct
      ]
    | [
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct
      ]
    | [
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct
      ]
    | [
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct
      ]
    | [
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct
      ]
    | [
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct
      ]
    | [
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct
      ]
    | [
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct
      ]
    | [
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct
      ]
    | [
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct
      ]
    | [
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct
      ]
    | [
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct
      ]
    | [
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct
      ]
    | [
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct
      ]
    | [
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct,
        GroundedCatalogueProduct
      ];
  /**
   * @maxItems 100
   */
  available_categories: string[];
  fulfilment_mode: "delivery" | "self_transport";
  requires_plan_verification?: true;
  delivery_cost_status: "complete_order_quote_required" | "self_transport_stock_unconfirmed";
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "CatalogueRecommendation".
 */
export interface CatalogueRecommendation {
  facts: GroundedCatalogueProduct;
  cosine_similarity: number;
  media?: ProductMedia | null;
  photo_status: "ready" | "missing" | "rights_unconfirmed" | "restricted" | "permission_expired";
  /**
   * @minItems 1
   * @maxItems 32
   */
  compatible_variant_product_ids: [string, ...string[]];
  related_to_passed_family?: boolean;
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "CatalogueRecommendationRequest".
 */
export interface CatalogueRecommendationRequest {
  catalogue_snapshot: string;
  preference_revision: number;
  query: EmbeddingVector;
  /**
   * @maxItems 20
   */
  categories?:
    | []
    | [string]
    | [string, string]
    | [string, string, string]
    | [string, string, string, string]
    | [string, string, string, string, string]
    | [string, string, string, string, string, string]
    | [string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string, string, string, string, string]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string
      ];
  limit?: number;
  /**
   * @maxItems 500
   */
  feedback?: ProductFeedback[];
  /**
   * @maxItems 500
   */
  exclude_product_ids?: string[];
  /**
   * @maxItems 64
   */
  disliked_attribute_tags?: string[];
  max_unit_price_cents?: number | null;
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "EmbeddingVector".
 */
export interface EmbeddingVector {
  space: EmbeddingSpace;
  input_kind: "image" | "image_text" | "text" | "style_mix";
  source_hash: string;
  product_input?: ProductEmbeddingInput | null;
  /**
   * @minItems 1
   * @maxItems 8192
   */
  values: [number, ...number[]];
  created_at: string;
}
/**
 * Exact provider/model revision and preprocessing recipe shared by image/text vectors.
 *
 * The producer must confirm multimodal compatibility before using a real model.
 * Merely constructing this metadata is not evidence of provider access or quality.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "EmbeddingSpace".
 */
export interface EmbeddingSpace {
  provider: "google";
  model: string;
  model_revision: string;
  dimensions: number;
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  recipe_id: string;
}
/**
 * Actual bounded document text and image identity, preserved with the vector.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "ProductEmbeddingInput".
 */
export interface ProductEmbeddingInput {
  image_hash: string;
  descriptor_hash: string;
  descriptor_text: string;
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "ProductFeedback".
 */
export interface ProductFeedback {
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  product_id: string;
  variant_id: string;
  vote: "like" | "pass";
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "CatalogueRecommendations".
 */
export interface CatalogueRecommendations {
  catalogue_snapshot: string;
  media_snapshot: string;
  request_hash: string;
  preference_revision: number;
  space: EmbeddingSpace;
  status: "ready" | "empty";
  /**
   * @maxItems 20
   */
  hits:
    | []
    | [CatalogueRecommendation]
    | [CatalogueRecommendation, CatalogueRecommendation]
    | [CatalogueRecommendation, CatalogueRecommendation, CatalogueRecommendation]
    | [CatalogueRecommendation, CatalogueRecommendation, CatalogueRecommendation, CatalogueRecommendation]
    | [
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation
      ]
    | [
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation
      ]
    | [
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation
      ]
    | [
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation
      ]
    | [
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation
      ]
    | [
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation
      ]
    | [
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation
      ]
    | [
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation
      ]
    | [
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation
      ]
    | [
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation
      ]
    | [
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation
      ]
    | [
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation
      ]
    | [
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation
      ]
    | [
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation
      ]
    | [
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation
      ]
    | [
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation,
        CatalogueRecommendation
      ];
  excluded: {
    /**
     * This interface was referenced by `undefined`'s JSON-Schema definition
     * via the `patternProperty` "^[a-z][a-z0-9_-]{0,63}$".
     */
    [k: string]: string;
  };
  /**
   * @maxItems 20
   */
  unsupported_categories:
    | []
    | [string]
    | [string, string]
    | [string, string, string]
    | [string, string, string, string]
    | [string, string, string, string, string]
    | [string, string, string, string, string, string]
    | [string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string, string, string, string, string]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string
      ];
  /**
   * @maxItems 100
   */
  available_categories: string[];
  fulfilment_mode: "delivery" | "self_transport";
  postal_code: string;
  pickup_store_id?: string | null;
  bed_access_profile: "catalogue_default" | "single_left" | "single_right";
  assessed_at: string;
  requires_plan_verification?: true;
}
/**
 * Wish profile in catalogue vocabulary, mapped by code (see catalogue_terms.py).
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "CatalogueTerms".
 */
export interface CatalogueTerms {
  categories: string[];
  unsupported_categories: ("bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting")[];
  disliked_attribute_tags: string[];
  alternative_categories?: {
    [k: string]: string[];
  };
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "CatalogueValidation".
 */
export interface CatalogueValidation {
  snapshot_id: string;
  validated_at: string;
  assessments: ProductAssessment[];
  delivery: DeliveryContext;
  quote_options?: CatalogueQuoteOptions | null;
  bed_access_profile?: "catalogue_default" | "single_left" | "single_right";
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "ProductAssessment".
 */
export interface ProductAssessment {
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  product_id: string;
  eligible: boolean;
  issues: EligibilityIssue[];
  clearance?: DerivedClearance | null;
  snapshot?: ProductSnapshot | null;
  access_sides?: ("front" | "left" | "back" | "right")[];
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "DerivedClearance".
 */
export interface DerivedClearance {
  /**
   * Length in whole centimetres.
   */
  front_cm: number;
  other_sides_cm?: {
    /**
     * Length in whole centimetres.
     */
    [k: string]: number;
  };
  side_heuristic_ids?: {
    /**
     * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
     */
    [k: string]: string;
  };
  method: string;
  assumed: boolean;
  heuristic_id: string | null;
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  policy_id: string;
  source_url: string;
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "CatalogueView".
 */
export interface CatalogueView {
  catalogue_snapshot: string;
  bundle_id: string;
  products: CatalogueProductView[];
  available_categories: string[];
  excluded: {
    /**
     * This interface was referenced by `undefined`'s JSON-Schema definition
     * via the `patternProperty` "^[a-z][a-z0-9_-]{0,63}$".
     */
    [k: string]: string[];
  };
  assessed_at: string;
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
   * Physical distance along the wall from its start corner to the opening.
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
   * Inward doors reserve a 90-degree swing inside the room; outward doors reserve no indoor swing.
   */
  swing: "inward" | "outward";
}
/**
 * One code-written fact, e.g. a verified total or a blocked door swing.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "ExplanationFactOut".
 */
export interface ExplanationFactOut {
  text: string;
  code?: string | null;
  items?: string[];
  value?: number | null;
  unit?: ("cm" | "cents") | null;
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "HingedWindow".
 */
export interface HingedWindow {
  kind: "inward" | "outward";
  /**
   * Hinge end measured along the wall. A single leaf uses the full opening width.
   */
  hinge: "start" | "end";
}
/**
 * One intake turn: all wishes so far plus the current Ideas selections.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "IntakeRequest".
 */
export interface IntakeRequest {
  /**
   * @minItems 1
   * @maxItems 20
   */
  wishes:
    | [string]
    | [string, string]
    | [string, string, string]
    | [string, string, string, string]
    | [string, string, string, string, string]
    | [string, string, string, string, string, string]
    | [string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string, string, string, string, string]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string
      ];
  style?: ("scandinavian" | "minimal" | "industrial" | "cosy" | "no_preference") | null;
  /**
   * @maxItems 7
   */
  must_have?:
    | []
    | [("bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting") | ("shelf" | "lamp")]
    | [
        ("bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting") | ("shelf" | "lamp"),
        ("bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting") | ("shelf" | "lamp")
      ]
    | [
        ("bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting") | ("shelf" | "lamp"),
        ("bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting") | ("shelf" | "lamp"),
        ("bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting") | ("shelf" | "lamp")
      ]
    | [
        ("bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting") | ("shelf" | "lamp"),
        ("bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting") | ("shelf" | "lamp"),
        ("bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting") | ("shelf" | "lamp"),
        ("bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting") | ("shelf" | "lamp")
      ]
    | [
        ("bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting") | ("shelf" | "lamp"),
        ("bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting") | ("shelf" | "lamp"),
        ("bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting") | ("shelf" | "lamp"),
        ("bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting") | ("shelf" | "lamp"),
        ("bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting") | ("shelf" | "lamp")
      ]
    | [
        ("bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting") | ("shelf" | "lamp"),
        ("bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting") | ("shelf" | "lamp"),
        ("bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting") | ("shelf" | "lamp"),
        ("bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting") | ("shelf" | "lamp"),
        ("bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting") | ("shelf" | "lamp"),
        ("bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting") | ("shelf" | "lamp")
      ]
    | [
        ("bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting") | ("shelf" | "lamp"),
        ("bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting") | ("shelf" | "lamp"),
        ("bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting") | ("shelf" | "lamp"),
        ("bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting") | ("shelf" | "lamp"),
        ("bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting") | ("shelf" | "lamp"),
        ("bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting") | ("shelf" | "lamp"),
        ("bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting") | ("shelf" | "lamp")
      ];
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "IntakeResponse".
 */
export interface IntakeResponse {
  reply: string;
  follow_up_question: string | null;
  profile: WishProfile;
  catalogue: CatalogueTerms;
  prompt_version: string;
}
/**
 * Typed requirements extracted from free text. Suggestions for the UI, not hard constraints.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "WishProfile".
 */
export interface WishProfile {
  /**
   * @maxItems 7
   */
  room_use?:
    | []
    | ["sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage"]
    | [
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage"
      ]
    | [
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage"
      ]
    | [
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage"
      ]
    | [
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage"
      ]
    | [
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage"
      ]
    | [
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage"
      ];
  /**
   * @maxItems 6
   */
  style_tags?:
    | []
    | [
        | "scandinavian"
        | "minimal"
        | "industrial"
        | "cosy"
        | "warm_wood"
        | "light_colours"
        | "dark_colours"
        | "natural_materials"
        | "plants"
        | "colourful"
        | "modern"
        | "vintage"
      ]
    | [
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        )
      ]
    | [
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        )
      ]
    | [
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        )
      ]
    | [
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        )
      ]
    | [
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        )
      ];
  /**
   * @maxItems 6
   */
  dislikes?:
    | []
    | [
        | "scandinavian"
        | "minimal"
        | "industrial"
        | "cosy"
        | "warm_wood"
        | "light_colours"
        | "dark_colours"
        | "natural_materials"
        | "plants"
        | "colourful"
        | "modern"
        | "vintage"
      ]
    | [
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        )
      ]
    | [
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        )
      ]
    | [
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        )
      ]
    | [
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        )
      ]
    | [
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        )
      ];
  /**
   * @maxItems 7
   */
  must_haves?:
    | []
    | ["bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"]
    | [
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"
      ]
    | [
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"
      ]
    | [
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"
      ]
    | [
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"
      ]
    | [
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"
      ]
    | [
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"
      ];
  /**
   * @maxItems 7
   */
  nice_to_haves?:
    | []
    | ["bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"]
    | [
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"
      ]
    | [
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"
      ]
    | [
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"
      ]
    | [
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"
      ]
    | [
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"
      ]
    | [
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"
      ];
  /**
   * @maxItems 7
   */
  owned_items?:
    | []
    | ["bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"]
    | [
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"
      ]
    | [
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"
      ]
    | [
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"
      ]
    | [
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"
      ]
    | [
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"
      ]
    | [
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"
      ];
  /**
   * @maxItems 6
   */
  priorities?:
    | []
    | ["low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm"]
    | [
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm",
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm"
      ]
    | [
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm",
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm",
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm"
      ]
    | [
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm",
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm",
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm",
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm"
      ]
    | [
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm",
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm",
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm",
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm",
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm"
      ]
    | [
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm",
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm",
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm",
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm",
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm",
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm"
      ];
}
/**
 * Area the user wants kept free of furniture, e.g. a yoga mat spot or in front of a balcony door.
 *
 * Not a physical object (unlike an obstacle): no furniture footprint may overlap it, but door
 * and drawer clearances may pass through it.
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
 * A user's product choice; catalogue facts are loaded by the server.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "ManualCatalogueItem".
 */
export interface ManualCatalogueItem {
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  id: string;
  source: "catalogue";
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  product_id: string;
  priority: number;
  pinned?: boolean;
}
/**
 * Initial manual draft: stable IDs and exact geometry, with no fabricated snapshots.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "ManualPlanDraft".
 */
export interface ManualPlanDraft {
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
   * @maxItems 50
   */
  items: (ManualCatalogueItem | OwnedRef)[];
  /**
   * @maxItems 50
   */
  placements?: ItemPlacement[];
}
/**
 * Check user-selected products and exact positions without calling a model.
 *
 * Candidate product facts, budget, delivery and verification are untrusted and rebuilt.
 * Clear candidate.delivery/verification after edits so stale totals cannot fail parsing.
 * Previous-plan pins constrain edits; candidate pins additionally declare new user pins.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "ManualPlanRequest".
 */
export interface ManualPlanRequest {
  request: PlanRequest;
  candidate: Plan | ManualPlanDraft;
}
/**
 * One planning request. The budget is the user's; the model never sees or changes it.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "PlanRequest".
 */
export interface PlanRequest {
  room: Room;
  profile: WishProfile1;
  /**
   * @minItems 1
   * @maxItems 20
   */
  wishes:
    | [string]
    | [string, string]
    | [string, string, string]
    | [string, string, string, string]
    | [string, string, string, string, string]
    | [string, string, string, string, string, string]
    | [string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string, string, string, string, string]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string
      ];
  style?: "scandinavian" | "minimal" | "industrial" | "cosy" | "no_preference";
  /**
   * Budget in whole euro cents.
   */
  budget_cents: number;
  destination: PlanDestination;
  /**
   * The entrance door; may be omitted with one door.
   */
  entrance_id?: string | null;
  /**
   * Like/Pass votes from Picks.
   *
   * @maxItems 500
   */
  feedback?: ProductFeedback[];
  /**
   * Keyed by the room's owned item IDs.
   */
  owned_items?: {
    [k: string]: OwnedItemInfo;
  };
  /**
   * Explicitly selected catalogue products that must stay but may move.
   *
   * @maxItems 30
   */
  retained_product_ids?: string[];
  /**
   * Set for an edit; omitted for a first plan.
   */
  previous?: PreviousPlan | null;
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
   * Simple polygon corners in clockwise order on screen, without repeating the closing corner. Diagonal walls are supported. Bounding box starts at (0, 0).
   *
   * @minItems 3
   */
  outline: [Point, Point, Point, ...Point[]];
  openings?: (DoorOpening | WindowOpening)[];
  obstacles?: Obstacle[];
  sloped_zones?: SlopedZone[];
  /**
   * User-drawn areas where no furniture may stand.
   */
  keep_free_zones?: KeepFreeZone[];
  owned_items?: OwnedItem[];
  wall_anchor_permissions?: WallAnchorPermission[];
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
   * Physical distance along the wall from its start corner to the opening.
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
  /**
   * Measured operation. If omitted, the actual swing remains unknown.
   */
  operation?: (HingedWindow | NonSwingingWindow) | null;
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "NonSwingingWindow".
 */
export interface NonSwingingWindow {
  kind: "sliding" | "fixed";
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
 * Sloped ceiling along one horizontal or vertical wall, rising linearly inward.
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
  wall_anchoring?: WallAnchoring | null;
  /**
   * Free space needed in front, e.g. for wardrobe doors or drawers.
   */
  front_clearance_cm?: number;
  /**
   * Operating space outside the local left edge.
   */
  left_clearance_cm?: number;
  /**
   * Operating space behind the true local front.
   */
  back_clearance_cm?: number;
  /**
   * Operating space outside the local right edge.
   */
  right_clearance_cm?: number;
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
 * User-confirmed wall span for one exact product or owned item.
 *
 * Supplied through trusted room intake, never inferred by an agent. Suitability and
 * permission must be checked for this furniture and its required fixings; geometry
 * cannot check wall construction, hidden services or structural/installation safety.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "WallAnchorPermission".
 */
export interface WallAnchorPermission {
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  id: string;
  wall: number;
  /**
   * Length in whole centimetres.
   */
  offset_cm: number;
  /**
   * Length in whole centimetres, > 0.
   */
  width_cm: number;
  product_id?: string | null;
  owned_item_id?: string | null;
  permission_confirmed: boolean;
  suitability_confirmed: boolean;
}
/**
 * Typed requirements extracted from free text. Suggestions for the UI, not hard constraints.
 */
export interface WishProfile1 {
  /**
   * @maxItems 7
   */
  room_use?:
    | []
    | ["sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage"]
    | [
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage"
      ]
    | [
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage"
      ]
    | [
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage"
      ]
    | [
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage"
      ]
    | [
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage"
      ]
    | [
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage",
        "sleep" | "study" | "work_from_home" | "guests" | "relax" | "hobby" | "storage"
      ];
  /**
   * @maxItems 6
   */
  style_tags?:
    | []
    | [
        | "scandinavian"
        | "minimal"
        | "industrial"
        | "cosy"
        | "warm_wood"
        | "light_colours"
        | "dark_colours"
        | "natural_materials"
        | "plants"
        | "colourful"
        | "modern"
        | "vintage"
      ]
    | [
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        )
      ]
    | [
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        )
      ]
    | [
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        )
      ]
    | [
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        )
      ]
    | [
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        )
      ];
  /**
   * @maxItems 6
   */
  dislikes?:
    | []
    | [
        | "scandinavian"
        | "minimal"
        | "industrial"
        | "cosy"
        | "warm_wood"
        | "light_colours"
        | "dark_colours"
        | "natural_materials"
        | "plants"
        | "colourful"
        | "modern"
        | "vintage"
      ]
    | [
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        )
      ]
    | [
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        )
      ]
    | [
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        )
      ]
    | [
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        )
      ]
    | [
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        ),
        (
          | "scandinavian"
          | "minimal"
          | "industrial"
          | "cosy"
          | "warm_wood"
          | "light_colours"
          | "dark_colours"
          | "natural_materials"
          | "plants"
          | "colourful"
          | "modern"
          | "vintage"
        )
      ];
  /**
   * @maxItems 7
   */
  must_haves?:
    | []
    | ["bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"]
    | [
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"
      ]
    | [
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"
      ]
    | [
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"
      ]
    | [
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"
      ]
    | [
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"
      ]
    | [
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"
      ];
  /**
   * @maxItems 7
   */
  nice_to_haves?:
    | []
    | ["bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"]
    | [
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"
      ]
    | [
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"
      ]
    | [
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"
      ]
    | [
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"
      ]
    | [
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"
      ]
    | [
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"
      ];
  /**
   * @maxItems 7
   */
  owned_items?:
    | []
    | ["bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"]
    | [
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"
      ]
    | [
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"
      ]
    | [
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"
      ]
    | [
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"
      ]
    | [
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"
      ]
    | [
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting",
        "bed" | "desk" | "chair" | "wardrobe" | "shelving" | "sofa" | "lighting"
      ];
  /**
   * @maxItems 6
   */
  priorities?:
    | []
    | ["low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm"]
    | [
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm",
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm"
      ]
    | [
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm",
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm",
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm"
      ]
    | [
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm",
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm",
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm",
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm"
      ]
    | [
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm",
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm",
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm",
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm",
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm"
      ]
    | [
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm",
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm",
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm",
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm",
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm",
        "low_price" | "storage" | "floor_space" | "comfort" | "workspace" | "calm"
      ];
}
/**
 * Where the products go. Decides delivery fees and which products are eligible.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "PlanDestination".
 */
export interface PlanDestination {
  /**
   * German postal code.
   */
  postal_code: string;
  fulfilment_mode?: "delivery" | "self_transport";
  /**
   * Required for self_transport (store pickup).
   */
  pickup_store_id?: string | null;
  bed_access_profile?: "catalogue_default" | "single_left" | "single_right";
}
/**
 * What the user confirmed about a piece of owned furniture the room keeps.
 *
 * This interface was referenced by `undefined`'s JSON-Schema definition
 * via the `patternProperty` "^[a-z][a-z0-9_-]{0,63}$".
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "OwnedItemInfo".
 */
export interface OwnedItemInfo {
  /**
   * Confirmed catalogue category, e.g. 'bed'.
   */
  category: string;
  /**
   * Sides the user needs to reach, e.g. ['front'].
   *
   * @minItems 1
   */
  access_sides: ["front" | "left" | "back" | "right", ...("front" | "left" | "back" | "right")[]];
}
/**
 * An edit: the last verified plan the browser holds, and what the user wants changed.
 *
 * Nothing here is trusted. The server takes products, prices and sizes from the current
 * catalogue by ID, keeps only the pinned items' positions as solver constraints, and verifies
 * the new plan from scratch. A changed or forged plan can only fail verification.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "PreviousPlan".
 */
export interface PreviousPlan {
  plan: Plan;
  /**
   * Plan items whose position stays.
   *
   * @maxItems 50
   */
  pinned_item_ids?: string[];
  /**
   * The user's edit, e.g. 'a cheaper desk'.
   */
  change_request?: string | null;
}
/**
 * Code-owned facts panel for the final solve attempt; never model prose.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "PlanExplanation".
 */
export interface PlanExplanation {
  state: string;
  message: string;
  facts?: ExplanationFactOut[];
}
/**
 * Show ``plan`` only when ``status == "verified"``; it is None for every other status.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "PlanResponse".
 */
export interface PlanResponse {
  status:
    | "verified"
    | "agent_incomplete"
    | "user_action_required"
    | "agent_unavailable"
    | "spend_limit"
    | "selection_rejected"
    | "invalid_input"
    | "not_verified"
    | "release_check_failed";
  reason: string;
  plan?: Plan | null;
  /**
   * The measurements the released plan was verified against.
   */
  verified_against?: Room | null;
  shopping_list?: ShoppingLine[];
  /**
   * Delivery for the whole order: total minus product prices.
   */
  delivery_cents?: number | null;
  /**
   * Verified total incl. delivery.
   */
  total_cents?: number | null;
  explanation?: PlanExplanation | null;
  design_rationale?: string | null;
  rejection_reason?: string | null;
  rejection_ids?: string[];
  rejection_categories?: string[];
}
/**
 * One thing to buy. A plan item sold as several parts (e.g. bed frame, slats, mattress)
 * has one line per part; ``item_id`` groups them.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "ShoppingLine".
 */
export interface ShoppingLine {
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  item_id: string;
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  product_id: string;
  title: string;
  product_url: string;
  quantity: number;
  /**
   * Amount in whole euro cents.
   */
  unit_price_cents: number;
  /**
   * Source price observation for this purchase, not the plan date.
   */
  price_checked_at?: string | null;
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "RankedProduct".
 */
export interface RankedProduct {
  /**
   * Stable identifier: lowercase letters, digits, '_' or '-'; starts with a letter.
   */
  product_id: string;
  cosine_similarity: number;
  /**
   * Amount in whole euro cents.
   */
  unit_price_cents: number;
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "RankingResult".
 */
export interface RankingResult {
  catalogue_snapshot: string;
  space: EmbeddingSpace;
  hits: RankedProduct[];
  excluded: {
    /**
     * This interface was referenced by `undefined`'s JSON-Schema definition
     * via the `patternProperty` "^[a-z][a-z0-9_-]{0,63}$".
     */
    [k: string]:
      | "INELIGIBLE"
      | "MISSING_IMAGE_HASH"
      | "MISSING_EMBEDDING"
      | "STALE_IMAGE"
      | "STALE_DESCRIPTOR"
      | "WRONG_SPACE"
      | "WRONG_INPUT_KIND"
      | "CATEGORY_FILTER"
      | "PRICE_FILTER"
      | "USER_EXCLUDED";
  };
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
  /**
   * Unused request time in result feedback; the adapter's maximum time allowance when invoking substitution, narrowed by scheduled recovery to reserve solve time.
   */
  remaining_time_s: number | null;
  /**
   * Unused total candidates in result feedback; capped to the next solve round's allowance when invoking a scheduled substitution adapter.
   */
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
 * Runtime settings supplied by code, never by an agent proposal.
 *
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "SolveLimits".
 */
export interface SolveLimits {
  time_limit_s: number | null;
  /**
   * Optional placement search limit before independent verification.
   */
  search_time_limit_s?: number | null;
  max_candidates: number;
  /**
   * Additional candidates shared by recovery revisions only. The initial solve keeps max_candidates; all revisions share the same overall time limit and a total of max_candidates + max_recovery_candidates. Standalone solves ignore this allowance.
   */
  max_recovery_candidates?: number;
  /**
   * Optional candidate caps for recovery rounds 1, 2 and 3. Each is also bounded by the remaining total candidate allowance. When supplied, each solve receives an equal share of the remaining time across remaining solve rounds, and a substitution adapter receives half the remaining time to leave time for verification. Omit for the legacy shared-budget behavior. Standalone solves ignore this schedule.
   */
  recovery_round_candidates?: [number, number, number] | null;
  random_seed?: number;
  num_workers?: number;
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "StyleRecommendationsRequest".
 */
export interface StyleRecommendationsRequest {
  catalogue_snapshot: string;
  preference_revision: number;
  style_text: string;
  /**
   * Amount in whole euro cents.
   */
  budget_cents: number;
  /**
   * @maxItems 20
   */
  categories?:
    | []
    | [string]
    | [string, string]
    | [string, string, string]
    | [string, string, string, string]
    | [string, string, string, string, string]
    | [string, string, string, string, string, string]
    | [string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string, string, string, string, string]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string
      ];
  limit?: number;
  /**
   * @maxItems 500
   */
  feedback?: ProductFeedback[];
  /**
   * @maxItems 500
   */
  exclude_product_ids?: string[];
  /**
   * @maxItems 64
   */
  disliked_attribute_tags?: string[];
  postal_code?: string;
  fulfilment_mode?: "delivery" | "self_transport";
  pickup_store_id?: string | null;
}
/**
 * This interface was referenced by `RoomCraftSchema`'s JSON-Schema
 * via the `definition` "StyleRecommendationsResponse".
 */
export interface StyleRecommendationsResponse {
  ranking: CatalogueRecommendations;
  products: CatalogueProductView[];
}
