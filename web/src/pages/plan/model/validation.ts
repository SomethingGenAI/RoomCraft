import { blockedAreas, intersects, ownedRects, roomSize, wallNames } from './room'
import type { RoomDraft } from './room'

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
    const conflict = room.openings.find(other => other.id !== opening.id && other.wall === opening.wall && other.offset_cm < opening.offset_cm + opening.width_cm && opening.offset_cm < other.offset_cm + other.width_cm)
    if (conflict) return `The ${opening.kind} overlaps another ${conflict.kind} on the ${wallNames[opening.wall].toLowerCase()}. Move one along the wall.`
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
    for (const zone of blockedAreas(room)) {
      const window = room.openings.find(opening => opening.kind === 'window' && `${opening.id}_clearance` === zone.id)
      const height = room.owned_items.find(owned => owned.id === item.id)!.height_cm
      if (window?.kind === 'window' && height <= window.sill_height_cm) continue
      if (intersects(item, zone)) return `${item.label} overlaps ${zone.label ?? 'a blocked area'}.`
    }
    if (furniture.some(other => other.id !== item.id && intersects(item, other))) return `${item.label} overlaps another piece of furniture.`
  }
  return ''
}
