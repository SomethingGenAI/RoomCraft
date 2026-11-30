import type { KeepFreeZone, Room } from '../../schema/ts/roomcraft'

export type RoomDraft = Required<Room>
export type Rect = Pick<KeepFreeZone, 'id' | 'label' | 'x_cm' | 'y_cm' | 'w_cm' | 'd_cm'>
export type PieceKind = 'door' | 'window' | 'radiator' | 'reserved' | 'furniture'
export const wallNames = ['Top wall', 'Right wall', 'Bottom wall', 'Left wall']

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

/** Reject malformed measurements and visible draft conflicts before changing state. */
export function roomIssue(room: RoomDraft): string {
  const [w, d] = roomSize(room)
  const positive = (n: number) => Number.isSafeInteger(n) && n > 0 && n <= 850
  if (![w, d, room.ceiling_height_cm].every(positive)) return 'Use whole centimetres between 1 and 850.'
  for (const opening of room.openings) {
    if (!Number.isInteger(opening.wall) || opening.wall < 0 || opening.wall > 3) return 'Choose one of the four walls.'
    const length = opening.wall % 2 === 0 ? w : d
    if (!positive(opening.width_cm) || !Number.isSafeInteger(opening.offset_cm) || opening.offset_cm < 0 || opening.offset_cm + opening.width_cm > length) return 'The opening must fit on its wall.'
    if (opening.kind === 'window' && (!Number.isSafeInteger(opening.sill_height_cm) || opening.sill_height_cm < 0 || opening.sill_height_cm >= room.ceiling_height_cm)) return 'The window sill must be below the ceiling.'
    if (room.openings.some(other => other.id !== opening.id && other.wall === opening.wall && other.offset_cm < opening.offset_cm + opening.width_cm && opening.offset_cm < other.offset_cm + other.width_cm)) return 'Door and window openings cannot overlap.'
  }
  for (const rect of [...blockedAreas(room), ...ownedRects(room)]) {
    if (![rect.w_cm, rect.d_cm].every(positive) || ![rect.x_cm, rect.y_cm].every(n => Number.isSafeInteger(n) && n >= 0) || rect.x_cm + rect.w_cm > w || rect.y_cm + rect.d_cm > d) return 'Every item and blocked area must stay inside the room.'
  }
  for (const item of [...room.owned_items, ...room.obstacles]) {
    if (!positive(item.height_cm) || item.height_cm > room.ceiling_height_cm) return 'Item height must not exceed the ceiling.'
  }
  for (const radiator of room.obstacles.filter(o => o.kind === 'radiator')) {
    if (radiator.x_cm !== 0 && radiator.y_cm !== 0 && radiator.x_cm + radiator.w_cm !== w && radiator.y_cm + radiator.d_cm !== d) return 'Radiators must stay against a wall.'
  }
  const furniture = ownedRects(room)
  for (const item of furniture) {
    if (blockedAreas(room).some(zone => intersects(item, zone))) return `${item.label} overlaps a blocked area.`
    if (furniture.some(other => other.id !== item.id && intersects(item, other))) return `${item.label} overlaps another piece of furniture.`
  }
  return ''
}

/** Prototype fixture; ceiling, radiator height and window reserve are demo assumptions. */
export function createRoom(example: boolean): RoomDraft {
  const w = example ? 340 : 390, d = example ? 500 : 325
  return {
    schema_version: '1.0', id: example ? 'sample_room' : 'my_room', revision: 1,
    name: example ? '17 m² example' : 'My room', ceiling_height_cm: 250,
    outline: [{ x_cm: 0, y_cm: 0 }, { x_cm: w, y_cm: 0 }, { x_cm: w, y_cm: d }, { x_cm: 0, y_cm: d }],
    openings: example ? [
      { id: 'sample_door', kind: 'door', wall: 2, offset_cm: 188, width_cm: 86, hinge: 'end', swing: 'inward' },
      { id: 'sample_window', kind: 'window', wall: 0, offset_cm: 15, width_cm: 310, sill_height_cm: 88 },
    ] : [],
    obstacles: example ? [{ id: 'sample_radiator', kind: 'radiator', label: 'Radiator', x_cm: 186, y_cm: 0, w_cm: 133, d_cm: 17, height_cm: 60 }] : [],
    keep_free_zones: example ? [{ id: 'sample_window_clearance', label: 'Window access (demo assumption)', x_cm: 15, y_cm: 0, w_cm: 310, d_cm: 30 }] : [],
    sloped_zones: [],
    owned_items: example ? [
      { id: 'sample_bed', label: 'Existing bed', w_cm: 144, d_cm: 209, height_cm: 88, mode: 'fixed', placement: { x_cm: 196, y_cm: 291, rotation: 0 } },
      { id: 'sample_nightstand', label: 'Existing nightstand', w_cm: 40, d_cm: 44, height_cm: 52, mode: 'fixed', placement: { x_cm: 154, y_cm: 453, rotation: 0 } },
      { id: 'sample_wardrobe', label: 'Existing wardrobe', w_cm: 60, d_cm: 80, height_cm: 190, mode: 'fixed', placement: { x_cm: 0, y_cm: 420, rotation: 0 } },
      { id: 'sample_dresser', label: 'Existing dresser', w_cm: 45, d_cm: 99, height_cm: 75, mode: 'fixed', placement: { x_cm: 0, y_cm: 316, rotation: 0 } },
      { id: 'sample_desk', label: 'Existing desk', w_cm: 59, d_cm: 115, height_cm: 75, mode: 'fixed', placement: { x_cm: 281, y_cm: 38, rotation: 0 } },
      { id: 'sample_chair', label: 'Existing desk chair', w_cm: 54, d_cm: 55, height_cm: 94, mode: 'fixed', placement: { x_cm: 224, y_cm: 76, rotation: 0 } },
    ] : [],
  }
}
