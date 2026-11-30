// Room contract from ROO-16 fbd6b805; unused declarations and generated comments omitted.
// Shapes unchanged. Lengths use whole centimetres; wall offsets follow the outline clockwise.

export interface Room {
  schema_version: "1.0";
  id: string;
  revision: number;
  name?: string | null;
  ceiling_height_cm: number;
  outline: [Point, Point, Point, Point, ...Point[]];
  openings?: (DoorOpening | WindowOpening)[];
  obstacles?: Obstacle[];
  sloped_zones?: SlopedZone[];
  keep_free_zones?: KeepFreeZone[];
  owned_items?: OwnedItem[];
}

export interface Point {
  x_cm: number;
  y_cm: number;
}

export interface DoorOpening {
  id: string;
  wall: number;
  offset_cm: number;
  width_cm: number;
  kind: "door";
  hinge: "start" | "end";
  swing: "inward" | "outward";
}

export interface WindowOpening {
  id: string;
  wall: number;
  offset_cm: number;
  width_cm: number;
  kind: "window";
  sill_height_cm: number;
}

export interface Obstacle {
  id: string;
  kind: "radiator" | "pillar" | "built_in" | "other";
  label?: string | null;
  x_cm: number;
  y_cm: number;
  w_cm: number;
  d_cm: number;
  height_cm: number;
}

export interface SlopedZone {
  id: string;
  wall: number;
  low_height_cm: number;
  full_height_at_cm: number;
}

export interface KeepFreeZone {
  id: string;
  label?: string | null;
  x_cm: number;
  y_cm: number;
  w_cm: number;
  d_cm: number;
}

export interface OwnedItem {
  id: string;
  label: string;
  w_cm: number;
  d_cm: number;
  height_cm: number;
  front_clearance_cm?: number;
  mode: "fixed" | "place_anywhere" | "replace";
  placement?: Placement | null;
}

export interface Placement {
  x_cm: number;
  y_cm: number;
  rotation: 0 | 90 | 180 | 270;
}
