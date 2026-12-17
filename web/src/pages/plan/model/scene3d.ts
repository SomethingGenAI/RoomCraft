import { modelParts } from './parts'
import type { Colour } from './parts'
import { roomSize, wallRect } from './room'
import { roomIssues } from './validation'
import type { PieceShape, RoomDraft } from './room'

/**
 * The 3D view as plain numbers: every wall piece, door leaf, window pane, radiator and
 * furniture part has axis-aligned bounds in plan cm. Nothing here is a 3D file or a model
 * output; the boxes are computed from the same RoomDraft the 2D plan draws, so both views (and
 * the photo overlay) always show the same objects.
 *
 * Axes follow the plan (docs/decisions.md): origin at the room's top-left inner corner, x right,
 * y down (away from the top wall), z up from the floor. Walls are drawn outside the outline so
 * the inner measurements stay exact.
 */
export type SolidKind = 'floor' | 'wall' | 'door' | 'glass' | 'sill' | 'obstacle' | 'reserved' | 'furniture'
export type Solid = {
  /** The RoomDraft element this box belongs to; several boxes can share an id. */
  id: string
  kind: SolidKind
  x0: number; y0: number; x1: number; y1: number; z0: number; z1: number
  colour: Colour
  opacity?: number
  shape?: PieceShape
  /** For wall pieces: which wall (0 top, 1 right, 2 bottom, 3 left), so the viewer can cut it away. */
  wall?: number
}
/**
 * The floor area an inward door sweeps: a quarter circle around the hinge, from the wall
 * (towards the free edge) to the inward normal. Drawn while a door is shown closed, so it stays
 * visible that this area must remain free.
 */
export type DoorSwing = { id: string; hinge: { x: number; y: number }; along: { x: number; y: number }; inward: { x: number; y: number }; radius_cm: number }
/** A sloped ceiling as a plane from the knee wall up to full height. */
export type Slope = { id: string; wall: number; low_cm: number; full_at_cm: number; ceiling_cm: number }

/** Illustration assumptions: the schema stores no wall thickness, door height or window head. */
export const WALL_CM = 10
export const DOOR_HEIGHT_CM = 205
const WINDOW_HEAD_CM = 220
const LEAF_CM = 4
const FRAME_CM = 6
const HANDLE_HEIGHT_CM = 105
const PANE_CM = 2

const WALL: Colour = [245, 243, 239]
const FLOOR: Colour = [214, 196, 170]
const DOOR: Colour = [229, 222, 211]
const FRAME: Colour = [214, 206, 194]
const HANDLE: Colour = [92, 92, 96]
const GLASS: Colour = [168, 204, 222]
const RADIATOR: Colour = [236, 236, 236]
const RESERVED: Colour = [222, 140, 102]

/** Height of the top of a window; never above the ceiling. */
export function windowHead(room: RoomDraft): number {
  return Math.min(WINDOW_HEAD_CM, room.ceiling_height_cm - 15)
}

/** Box in the wall's thickness for the span [t0, t1] along the wall, measured clockwise. */
function wallBox(room: RoomDraft, wall: number, t0: number, t1: number, inset = 0, thickness = WALL_CM) {
  const [w, d] = roomSize(room)
  const line = wallRect(room, wall, t0, t1 - t0, 0)
  const out = [[0, -1], [1, 0], [0, 1], [-1, 0]][wall]
  // Start at the inner face (plus inset) and grow outwards by the thickness.
  const near = inset, far = inset + thickness
  if (wall % 2 === 0) {
    const y = wall === 0 ? 0 : d
    return { x0: line.x_cm, x1: line.x_cm + line.w_cm, y0: Math.min(y + out[1] * near, y + out[1] * far), y1: Math.max(y + out[1] * near, y + out[1] * far) }
  }
  const x = wall === 1 ? w : 0
  return { y0: line.y_cm, y1: line.y_cm + line.d_cm, x0: Math.min(x + out[0] * near, x + out[0] * far), x1: Math.max(x + out[0] * near, x + out[0] * far) }
}

/** Rect inside the room along a wall: span [t0, t1] along it, depth [s0, s1] from its inner face. */
function band(room: RoomDraft, wall: number, t0: number, t1: number, s0: number, s1: number) {
  const r = wallRect(room, wall, t0, t1 - t0, s1)
  const depth = s1 - s0
  const rect = [
    { x0: r.x_cm, x1: r.x_cm + r.w_cm, y0: r.y_cm + s0, y1: r.y_cm + s0 + depth },
    { x0: r.x_cm, x1: r.x_cm + depth, y0: r.y_cm, y1: r.y_cm + r.d_cm },
    { x0: r.x_cm, x1: r.x_cm + r.w_cm, y0: r.y_cm, y1: r.y_cm + depth },
    { x0: r.x_cm + s0, x1: r.x_cm + s0 + depth, y0: r.y_cm, y1: r.y_cm + r.d_cm },
  ][wall]
  return rect
}

/** Vertical span an opening takes out of its wall. */
function openingSpan(room: RoomDraft, opening: RoomDraft['openings'][number]): [number, number] {
  const top = Math.min(opening.kind === 'door' ? DOOR_HEIGHT_CM : windowHead(room), wallHeight(room, opening.wall))
  return opening.kind === 'door' ? [0, top] : [Math.min(opening.sill_height_cm, top), top]
}

/** Height of a wall: a sloped zone's knee wall is lower than the ceiling. */
export function wallHeight(room: RoomDraft, wall: number): number {
  const slope = room.sloped_zones.find(zone => zone.wall === wall)
  return slope ? Math.min(slope.low_height_cm, room.ceiling_height_cm) : room.ceiling_height_cm
}

function walls(room: RoomDraft): Solid[] {
  const [w, d] = roomSize(room)
  const solids: Solid[] = []
  for (const wall of [0, 1, 2, 3]) {
    const length = wall % 2 === 0 ? w : d
    const height = wallHeight(room, wall)
    const openings = room.openings.filter(opening => opening.wall === wall)
    const cuts = [...new Set([0, length, ...openings.flatMap(o => [o.offset_cm, o.offset_cm + o.width_cm])
      .map(t => Math.max(0, Math.min(length, t)))])].sort((a, b) => a - b)
    // Each slice between opening edges keeps whatever height no opening takes out of it.
    cuts.slice(1).forEach((t1, index) => {
      const t0 = cuts[index]
      if (t1 <= t0) return
      const spans = openings.filter(o => o.offset_cm < t1 && o.offset_cm + o.width_cm > t0).map(o => openingSpan(room, o)).sort((a, b) => a[0] - b[0])
      let z = 0
      for (const [low, high] of [...spans, [height, height] as [number, number]]) {
        if (Math.min(low, height) > z) solids.push({ id: `wall_${wall}`, kind: 'wall', wall, ...wallBox(room, wall, t0, t1), z0: z, z1: Math.min(low, height), colour: WALL })
        z = Math.max(z, high)
      }
    })
  }
  // Corner posts close the gaps where two walls meet outside the outline.
  for (const [x, y, wall] of [[-WALL_CM, -WALL_CM, 0], [w, -WALL_CM, 1], [w, d, 2], [-WALL_CM, d, 3]]) {
    solids.push({ id: `wall_${wall}`, kind: 'wall', wall, x0: x, x1: x + WALL_CM, y0: y, y1: y + WALL_CM, z0: 0, z1: Math.min(wallHeight(room, wall), wallHeight(room, (wall + 3) % 4)), colour: WALL })
  }
  return solids
}

/** Point on a wall's inner face, `t` cm along it (clockwise), in plan cm. */
function wallPoint(room: RoomDraft, wall: number, t: number) {
  const rect = wallRect(room, wall, t, 0, 0)
  return { x: rect.x_cm, y: rect.y_cm }
}

const INWARD = [{ x: 0, y: 1 }, { x: -1, y: 0 }, { x: 0, y: -1 }, { x: 1, y: 0 }]

/**
 * Swing areas of inward doors. Showing a door open or closed is only a picture: these areas stay
 * blocked either way, because the draft check (overlapsBlockedArea) reads the room, not the view.
 */
export function doorSwings(room: RoomDraft): DoorSwing[] {
  return room.openings.flatMap(opening => {
    if (opening.kind !== 'door' || opening.swing !== 'inward') return []
    const start = wallPoint(room, opening.wall, opening.offset_cm)
    const end = wallPoint(room, opening.wall, opening.offset_cm + opening.width_cm)
    const hingeEnd = opening.hinge === 'end'
    const hinge = hingeEnd ? end : start, free = hingeEnd ? start : end
    const along = { x: (free.x - hinge.x) / opening.width_cm, y: (free.y - hinge.y) / opening.width_cm }
    return [{ id: opening.id, hinge, along, inward: INWARD[opening.wall], radius_cm: opening.width_cm }]
  })
}

function openings(room: RoomDraft, closed: ReadonlySet<string>): Solid[] {
  return room.openings.flatMap((opening): Solid[] => {
    const [z0, z1] = openingSpan(room, opening)
    if (opening.kind === 'window') {
      const pane = wallBox(room, opening.wall, opening.offset_cm, opening.offset_cm + opening.width_cm, (WALL_CM - PANE_CM) / 2, PANE_CM)
      const sill = wallBox(room, opening.wall, opening.offset_cm, opening.offset_cm + opening.width_cm, -3, WALL_CM + 3)
      return [
        { id: opening.id, kind: 'glass', wall: opening.wall, ...pane, z0, z1, colour: GLASS, opacity: .35 },
        { id: opening.id, kind: 'sill', wall: opening.wall, ...sill, z0: z0 - 2, z1: z0, colour: WALL },
      ]
    }
    // A frame (two jambs and a head) on the room side makes the doorway readable from any angle.
    const frame: Solid[] = [
      band(room, opening.wall, opening.offset_cm - FRAME_CM, opening.offset_cm, 0, 2),
      band(room, opening.wall, opening.offset_cm + opening.width_cm, opening.offset_cm + opening.width_cm + FRAME_CM, 0, 2),
      band(room, opening.wall, opening.offset_cm - FRAME_CM, opening.offset_cm + opening.width_cm + FRAME_CM, 0, 2),
    ].map((rect, index) => ({ id: opening.id, kind: 'door' as const, ...rect, z0: index === 2 ? z1 : 0, z1: index === 2 ? Math.min(z1 + FRAME_CM, wallHeight(room, opening.wall)) : z1, colour: FRAME }))
    const hingeStart = opening.hinge === 'start'
    const handleZ = Math.min(HANDLE_HEIGHT_CM, z1 - 10)
    if (closed.has(opening.id)) {
      // Closed: the leaf fills the doorway, flush with the room side, handle near the free edge.
      const free = hingeStart ? opening.offset_cm + opening.width_cm : opening.offset_cm
      const [h0, h1] = hingeStart ? [free - 22, free - 10] : [free + 10, free + 22]
      return [
        ...frame,
        { id: opening.id, kind: 'door', ...band(room, opening.wall, opening.offset_cm, opening.offset_cm + opening.width_cm, 0, LEAF_CM), z0, z1, colour: DOOR },
        { id: opening.id, kind: 'door', ...band(room, opening.wall, h0, h1, LEAF_CM, LEAF_CM + 3), z0: handleZ, z1: handleZ + 3, colour: HANDLE },
      ]
    }
    if (opening.swing === 'outward') return frame
    // An open inward door stands at 90°, its leaf on the hinge side of the opening,
    // with a handle on both faces near the free edge.
    const t0 = hingeStart ? opening.offset_cm : opening.offset_cm + opening.width_cm - LEAF_CM
    const leaf = band(room, opening.wall, t0, t0 + LEAF_CM, 0, opening.width_cm)
    const handleAt = opening.width_cm - 10
    const handle = band(room, opening.wall, t0 - 3, t0 + LEAF_CM + 3, handleAt - 12, handleAt)
    return [
      ...frame,
      { id: opening.id, kind: 'door', ...leaf, z0, z1, colour: DOOR },
      { id: opening.id, kind: 'door', ...handle, z0: handleZ, z1: handleZ + 3, colour: HANDLE },
    ]
  })
}

function furniture(room: RoomDraft): Solid[] {
  return room.owned_items.filter(item => item.placement).flatMap(item => {
    const { x_cm, y_cm, rotation } = item.placement!
    const shape = room.piece_shapes?.[item.id]
    return modelParts(shape ? undefined : item.label, x_cm, y_cm, item.w_cm, item.d_cm, item.height_cm, rotation)
      .map(part => ({ id: item.id, kind: 'furniture' as const, ...part, ...(shape ? { shape } : {}) }))
  })
}

/** Fade near walls across an angle band. Facing is the dot product of unit vectors. */
export function cutawayOpacity(facing: number): number {
  const progress = Math.max(0, Math.min(1, facing / .2))
  return 1 - progress * progress * (3 - 2 * progress)
}

/** Kinds a click passes through (translucent ceiling slopes, a closed door's swing area on the floor). */
const CLICK_THROUGH = new Set(['slope', 'swing'])
const PICKABLE = new Set<string>(['door', 'glass', 'sill', 'obstacle', 'reserved', 'furniture'])

/**
 * What a click hits, from raycast hits ordered near to far: the first visible solid stops the
 * ray, so a visible wall in front hides the piece behind it. Returns undefined for floor or walls.
 */
export function pickHit<T extends { visible: boolean; kind?: string }>(hits: T[]): T | undefined {
  const first = hits.find(hit => hit.visible && hit.kind !== undefined && !CLICK_THROUGH.has(hit.kind))
  return first && PICKABLE.has(first.kind!) ? first : undefined
}

/**
 * Whether a click on a door opens or closes it. Where doors can be edited (Plan), the first click
 * selects the door and a click on the already selected door toggles it, so selecting a door to
 * edit it never changes the picture. Where they cannot (Furnish), every click toggles.
 */
export function clickTogglesDoor(selectable: boolean, alreadySelected: boolean): boolean {
  return !selectable || alreadySelected
}

/** `closed`: doors to show closed (a view choice only; it never changes the room or its checks). */
export function roomSolids(room: RoomDraft, closed: ReadonlySet<string> = new Set()): Solid[] {
  const [w, d] = roomSize(room)
  return [
    { id: 'floor', kind: 'floor', x0: -WALL_CM, y0: -WALL_CM, x1: w + WALL_CM, y1: d + WALL_CM, z0: -2, z1: 0, colour: FLOOR },
    ...walls(room),
    ...openings(room, closed),
    ...room.obstacles.map(item => ({ id: item.id, kind: 'obstacle' as const, x0: item.x_cm, y0: item.y_cm, x1: item.x_cm + item.w_cm, y1: item.y_cm + item.d_cm, z0: 0, z1: item.height_cm, colour: RADIATOR })),
    // Keep-free areas lie flat on the floor, as in the 2D plan.
    ...room.keep_free_zones.map(zone => ({ id: zone.id, kind: 'reserved' as const, x0: zone.x_cm, y0: zone.y_cm, x1: zone.x_cm + zone.w_cm, y1: zone.y_cm + zone.d_cm, z0: 0, z1: .6, colour: RESERVED, opacity: .3 })),
    ...furniture(room),
  ]
}

export function roomSlopes(room: RoomDraft): Slope[] {
  return room.sloped_zones.map(zone => ({ id: zone.id, wall: zone.wall, low_cm: wallHeight(room, zone.wall), full_at_cm: zone.full_height_at_cm, ceiling_cm: room.ceiling_height_cm }))
}

/**
 * IDs the draft check currently flags, mapped to the element they belong to (a window's access
 * area counts for the window). Recomputed from the room each time, so a fixed conflict clears.
 */
export function conflictIds(room: RoomDraft): Set<string> {
  return new Set(roomIssues(room).flatMap(issue => issue.ids).map(id => id.replace(/_clearance$/, '')))
}
