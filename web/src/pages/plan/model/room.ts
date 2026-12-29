import type { KeepFreeZone, OwnedItemInfo, Room } from '../../../../../schema/ts/roomcraft'

export type PieceShape = 'rectangle' | 'rounded' | 'oval'
// Illustration choices belong to the editor, not the shared geometry contract.
export type RoomDraft = Required<Room> & {
  owned_item_info?: Record<string, Partial<OwnedItemInfo>>
  piece_shapes?: Record<string, PieceShape>
  window_clearance_depths?: Record<string, number>
  radiator_walls?: Record<string, number>
  origin_offset?: { x_cm: number; y_cm: number }
}
export type Rect = Pick<KeepFreeZone, 'id' | 'label' | 'x_cm' | 'y_cm' | 'w_cm' | 'd_cm'>
export type PieceKind = 'door' | 'window' | 'radiator' | 'reserved' | 'furniture'
export const MAX_ROOM_SIDE_CM = 3000
export const wallNames = ['Top wall', 'Right wall', 'Bottom wall', 'Left wall']

export function newElementId(kind: string): string {
  const prefix = kind.toLowerCase().replace(/[^a-z0-9_-]/g, '_').replace(/^[^a-z]+/, '').slice(0, 31) || 'element'
  return `${prefix}_${crypto.randomUUID().replaceAll('-', '')}`
}

/** Editing keeps the original list order; new elements go at the end. */
export function replaceOrAdd<T extends { id: string }>(items: T[], next: T): T[] {
  return items.some(item => item.id === next.id) ? items.map(item => item.id === next.id ? next : item) : [...items, next]
}

export function roomSize(room: RoomDraft): [number, number] {
  return [Math.max(...room.outline.map(p => p.x_cm)), Math.max(...room.outline.map(p => p.y_cm))]
}

/** Wall offsets follow the shared clockwise outline, not screen pixels. */
export function wallRect(room: RoomDraft, wall: number, offset: number, width: number, depth: number): Rect {
  const [w, d] = roomSize(room)
  return [
    { x_cm: offset, y_cm: 0, w_cm: width, d_cm: depth },
    { x_cm: w - depth, y_cm: offset, w_cm: depth, d_cm: width },
    { x_cm: w - offset - width, y_cm: d - depth, w_cm: width, d_cm: depth },
    { x_cm: 0, y_cm: d - offset - width, w_cm: depth, d_cm: width },
  ].map(rect => ({ ...rect, id: '' }))[wall]
}

export function intersects(a: Rect, b: Rect): boolean {
  return a.x_cm < b.x_cm + b.w_cm && b.x_cm < a.x_cm + a.w_cm &&
    a.y_cm < b.y_cm + b.d_cm && b.y_cm < a.y_cm + a.d_cm
}

/** Door bounds are only a first check; the swept area is a quarter-circle. */
export function overlapsBlockedArea(room: RoomDraft, item: Rect, area: Rect): boolean {
  if (!intersects(item, area)) return false
  const window = room.openings.find(opening => opening.kind === 'window' && `${opening.id}_clearance` === area.id)
  const furniture = room.owned_items.find(piece => piece.id === item.id)
  if (window?.kind === 'window' && furniture && furniture.height_cm <= window.sill_height_cm) return false
  const door = room.openings.find(opening => opening.id === area.id && opening.kind === 'door' && opening.swing === 'inward')
  if (!door || door.kind !== 'door') return true
  const hinge = wallRect(room, door.wall, door.offset_cm + (door.hinge === 'end' ? door.width_cm : 0), 0, 0)
  const dx = Math.max(item.x_cm - hinge.x_cm, 0, hinge.x_cm - item.x_cm - item.w_cm)
  const dy = Math.max(item.y_cm - hinge.y_cm, 0, hinge.y_cm - item.y_cm - item.d_cm)
  return dx * dx + dy * dy < door.width_cm * door.width_cm
}

/** Keep a window's access zone aligned after moving or resizing its wall. */
function updateWindowClearance(room: RoomDraft, opening: RoomDraft['openings'][number]) {
  const zone = room.keep_free_zones.find(zone => zone.id === `${opening.id}_clearance`)
  if (!zone) return
  const depth = opening.wall % 2 === 0 ? zone.d_cm : zone.w_cm
  Object.assign(zone, wallRect(room, opening.wall, opening.offset_cm, opening.width_cm, depth), { id: zone.id })
}

/** Give a new piece a free starting spot; the user can then drag it. */
export function freePosition(room: RoomDraft, width: number, depth: number) {
  const [w, d] = roomSize(room)
  if (![w, d].every(n => Number.isSafeInteger(n) && n > 0 && n <= MAX_ROOM_SIDE_CM) ||
      ![width, depth].every(n => Number.isSafeInteger(n) && n > 0 && n <= 850)) return null
  const occupied = [...blockedAreas(room), ...ownedRects(room)]
  for (let y = 0; y + depth <= d; y++) {
    for (let x = 0; x + width <= w; x++) {
      const candidate = { id: '', x_cm: x, y_cm: y, w_cm: width, d_cm: depth }
      const hit = occupied.find(item => overlapsBlockedArea(room, candidate, item))
      if (!hit) return { x_cm: x, y_cm: y }
      // An entire horizontal run is blocked. A door's curved swing is the
      // exception, where a one-centimetre step can still find a usable gap.
      if (!room.openings.some(o => o.id === hit.id)) x = Math.max(x, hit.x_cm + hit.w_cm - 1)
    }
  }
  return null
}

/** Wall-bound elements follow the nearest wall and keep their full width on it. */
export function snapToWall(room: RoomDraft, centre: { x: number; y: number }, width: number, depth: number) {
  const [w, d] = roomSize(room), { x, y } = centre
  const distances = [Math.abs(y), Math.abs(w - x), Math.abs(d - y), Math.abs(x)]
  const wall = distances.indexOf(Math.min(...distances)), length = wall % 2 === 0 ? w : d
  const offset = Math.round(Math.max(0, Math.min(length - width, [x, y, w - x, d - y][wall] - width / 2)))
  return { wall, offset, rect: wallRect(room, wall, offset, width, depth) }
}

/** Expose the actual elements for hit detection, including window and door spans. */
export function editableRects(room: RoomDraft): Rect[] {
  return [...ownedRects(room), ...room.obstacles,
    ...room.openings.map(opening => ({ ...wallRect(room, opening.wall, opening.offset_cm, opening.width_cm, opening.kind === 'door' && opening.swing === 'inward' ? opening.width_cm : 8), id: opening.id })),
    ...room.keep_free_zones.filter(zone => !zone.id.endsWith('_clearance'))]
}

/** Openings remain clickable on both sides of their thin painted wall line. */
export function elementAt(room: RoomDraft, x: number, y: number, tolerance: number): Rect | undefined {
  const furniture = ownedRects(room).reverse()
  const rest = editableRects(room).filter(item => !furniture.some(piece => piece.id === item.id))
  const items = [...furniture, ...room.obstacles.toReversed(), ...rest.filter(item => !room.obstacles.some(obstacle => obstacle.id === item.id)).reverse()]
  return items.find(item => x >= item.x_cm && x <= item.x_cm + item.w_cm && y >= item.y_cm && y <= item.y_cm + item.d_cm) ??
    room.openings.map(opening => ({ ...wallRect(room, opening.wall, opening.offset_cm, opening.width_cm, 0), id: opening.id })).find(item =>
      x >= item.x_cm - tolerance && x <= item.x_cm + item.w_cm + tolerance && y >= item.y_cm - tolerance && y <= item.y_cm + item.d_cm + tolerance)
}

/** Copy a pointer edit without changing the saved draft. */
export function moveItem(room: RoomDraft, id: string, x: number, y: number): RoomDraft {
  const next = structuredClone(room)
  const owned = next.owned_items.find(item => item.id === id)
  const zone = next.keep_free_zones.find(item => item.id === id && !item.id.endsWith('_clearance'))
  const radiator = next.obstacles.find(item => item.id === id)
  const opening = next.openings.find(item => item.id === id)
  if (owned?.placement) { owned.placement.x_cm = x; owned.placement.y_cm = y }
  else if (zone) { zone.x_cm = x; zone.y_cm = y }
  else if (radiator) {
    const horizontal = radiatorWall(room, id) % 2 === 0
    const width = horizontal ? radiator.w_cm : radiator.d_cm, depth = horizontal ? radiator.d_cm : radiator.w_cm
    const snapped = snapToWall(room, { x: x + radiator.w_cm / 2, y: y + radiator.d_cm / 2 }, width, depth)
    Object.assign(radiator, snapped.rect, { id })
    next.radiator_walls = { ...next.radiator_walls, [id]: snapped.wall }
  } else if (opening) {
    const footprint = editableRects(room).find(item => item.id === id)!
    const snapped = snapToWall(room, { x: x + footprint.w_cm / 2, y: y + footprint.d_cm / 2 }, opening.width_cm, 0)
    const zone = next.keep_free_zones.find(zone => zone.id === `${id}_clearance`)
    const clearance = zone ? (opening.wall % 2 === 0 ? zone.d_cm : zone.w_cm) : 0
    opening.wall = snapped.wall; opening.offset_cm = snapped.offset
    if (zone) Object.assign(zone, wallRect(room, snapped.wall, snapped.offset, opening.width_cm, clearance), { id: zone.id })
  }
  return next
}

export function resizeRoom(room: RoomDraft, width: number, depth: number): RoomDraft {
  const [w, d] = roomSize(room)
  const next = structuredClone(room)
  next.outline = [{ x_cm: 0, y_cm: 0 }, { x_cm: width, y_cm: 0 }, { x_cm: width, y_cm: depth }, { x_cm: 0, y_cm: depth }]
  // Keep openings at their measured location as clockwise wall lengths change.
  for (const opening of next.openings) {
    if (opening.wall === 2) opening.offset_cm += width - w
    if (opening.wall === 3) opening.offset_cm += depth - d
    updateWindowClearance(next, opening)
  }
  for (const radiator of next.obstacles) {
    const wall = radiatorWall(room, radiator.id)
    if (wall === 1) radiator.x_cm = width - radiator.w_cm
    if (wall === 2) radiator.y_cm = depth - radiator.d_cm
  }
  return next
}

/** Move one wall; normalise the origin without moving the room's contents on screen. */
export function resizeWall(room: RoomDraft, wall: number, delta: number): RoomDraft {
  const [w, d] = roomSize(room)
  const width = Math.max(1, w + (wall === 1 ? delta : wall === 3 ? -delta : 0))
  const depth = Math.max(1, d + (wall === 2 ? delta : wall === 0 ? -delta : 0))
  const x = wall === 3 ? w - width : 0, y = wall === 0 ? d - depth : 0
  const next = resizeRoom(room, width, depth)
  next.origin_offset = { x_cm: (room.origin_offset?.x_cm ?? 0) + x, y_cm: (room.origin_offset?.y_cm ?? 0) + y }
  for (const item of next.owned_items) {
    if (item.placement) { item.placement.x_cm -= x; item.placement.y_cm -= y }
  }
  for (const zone of next.keep_free_zones.filter(zone => !zone.id.endsWith('_clearance'))) {
    zone.x_cm -= x; zone.y_cm -= y
  }
  next.obstacles.forEach((item, index) => {
    const original = room.obstacles[index]
    const wall = radiatorWall(room, original.id)
    if (wall % 2 === 0) item.x_cm -= x
    else item.y_cm -= y
  })
  for (const opening of next.openings) {
    opening.offset_cm += [-x, -y, x, y][opening.wall]
    updateWindowClearance(next, opening)
  }
  return next
}

/** Preserve the wall identity even for deep radiators and corner contact. */
export function radiatorWall(room: RoomDraft, id: string): number {
  const stored = room.radiator_walls?.[id]
  if (stored !== undefined) return stored
  const item = room.obstacles.find(item => item.id === id)!
  const [width, depth] = roomSize(room)
  if (item.w_cm >= item.d_cm) return item.y_cm === 0 ? 0 : item.y_cm + item.d_cm === depth ? 2 : item.x_cm === 0 ? 3 : 1
  return item.x_cm === 0 ? 3 : item.x_cm + item.w_cm === width ? 1 : item.y_cm === 0 ? 0 : 2
}

/** Resize the displayed footprint while preserving an item's rotation. */
export function resizeItem(room: RoomDraft, id: string, rect: Rect): RoomDraft {
  const next = moveItem(room, id, rect.x_cm, rect.y_cm)
  const item = next.owned_items.find(item => item.id === id)
  const zone = next.keep_free_zones.find(item => item.id === id)
  if (item) {
    const rotated = (item.placement?.rotation ?? 0) % 180 !== 0
    item.w_cm = rotated ? rect.d_cm : rect.w_cm; item.d_cm = rotated ? rect.w_cm : rect.d_cm
  } else if (zone) Object.assign(zone, rect)
  return next
}

/** Rotate by one quarter-turn, keeping the centre within half a centimetre. */
export function rotateItem(room: RoomDraft, id: string, direction: -1 | 1): RoomDraft {
  const next = structuredClone(room), item = next.owned_items.find(item => item.id === id)
  if (!item?.placement) return next
  const before = ownedRects(room).find(item => item.id === id)!
  item.placement.rotation = ((item.placement.rotation + direction * 90 + 360) % 360) as 0 | 90 | 180 | 270
  const after = ownedRects(next).find(item => item.id === id)!
  item.placement.x_cm += Math.trunc((before.w_cm - after.w_cm) / 2)
  item.placement.y_cm += Math.trunc((before.d_cm - after.d_cm) / 2)
  return next
}

/** Shared handle positions keep the drawing and pointer targets aligned. */
export function resizeHandles(room: RoomDraft, selected?: string): Array<{ x: number; y: number; wall?: number; id?: string; corner?: number }> {
  const [w, d] = roomSize(room)
  const item = [...ownedRects(room), ...room.keep_free_zones].find(item => item.id === selected && !item.id.endsWith('_clearance'))
  if (item) return [[0, 0], [1, 0], [1, 1], [0, 1]].map(([x, y], corner) => ({ id: item.id, corner, x: item.x_cm + x * item.w_cm, y: item.y_cm + y * item.d_cm }))
  // Place wall handles in a free span so they do not steal clicks from a window.
  return [0, 1, 2, 3].map(wall => {
    const length = wall % 2 ? d : w
    const openings = room.openings.filter(item => item.wall === wall).sort((a, b) => a.offset_cm - b.offset_cm)
    const ends = [0, ...openings.map(item => item.offset_cm + item.width_cm)]
    const starts = [...openings.map(item => item.offset_cm), length]
    const gaps = ends.map((start, index) => ({ start, width: starts[index] - start }))
    const gap = gaps.reduce((best, candidate) => candidate.width > best.width ? candidate : best)
    const point = wallRect(room, wall, gap.start + gap.width / 2, 0, 0)
    return { wall, x: point.x_cm, y: point.y_cm }
  })
}

/** These are draft exclusion areas, not a solver verification result. */
export function blockedAreas(room: RoomDraft): Rect[] {
  return [
    ...room.keep_free_zones,
    ...room.obstacles,
    ...room.openings.filter(o => o.kind === 'door' && o.swing === 'inward').map(o => ({
      ...wallRect(room, o.wall, o.offset_cm, o.width_cm, o.width_cm), id: o.id, label: 'Door swing',
    })),
  ]
}

export function ownedRects(room: RoomDraft): Rect[] {
  return room.owned_items.filter(item => item.placement).map(item => ({
    id: item.id, label: item.label, x_cm: item.placement!.x_cm, y_cm: item.placement!.y_cm,
    w_cm: item.placement!.rotation % 180 === 0 ? item.w_cm : item.d_cm,
    d_cm: item.placement!.rotation % 180 === 0 ? item.d_cm : item.w_cm,
  }))
}
