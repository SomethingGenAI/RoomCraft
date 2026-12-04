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
   * Inward doors block a wall-aligned width x width square inside the room; outward doors block nothing.
   */
  swing: "inward" | "outward";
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
}
