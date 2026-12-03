import { blockedAreas, intersects, overlapsBlockedArea, ownedRects, roomSize, wallNames } from './room'
import type { RoomDraft } from './room'
import { headroom } from './slopes'

export type RoomIssue = { message: string; ids: string[] }

/** Keep warning text and affected objects together; colours never decide validity. */
export function roomIssues(room: RoomDraft): RoomIssue[] {
  const issues: RoomIssue[] = []
  const add = (message: string, ...ids: string[]) => issues.push({ message, ids })
  const [w, d] = roomSize(room)
  const positive = (n: number) => Number.isSafeInteger(n) && n > 0 && n <= 850
  if (![w, d, room.ceiling_height_cm].every(positive)) return [{ message: 'Use whole centimetres between 1 and 850.', ids: [] }]
  for (const opening of room.openings) {
    if (!Number.isInteger(opening.wall) || opening.wall < 0 || opening.wall > 3) { add('Choose one of the four walls.', opening.id); continue }
    const length = opening.wall % 2 === 0 ? w : d
    if (!positive(opening.width_cm) || !Number.isSafeInteger(opening.offset_cm) || opening.offset_cm < 0 || opening.offset_cm + opening.width_cm > length) add('The opening must fit on its wall.', opening.id)
    if (opening.kind === 'window' && (!Number.isSafeInteger(opening.sill_height_cm) || opening.sill_height_cm < 0 || opening.sill_height_cm >= room.ceiling_height_cm)) add('The window sill must be below the ceiling.', opening.id)
    const conflict = room.openings.find(other => other.id !== opening.id && other.wall === opening.wall && other.offset_cm < opening.offset_cm + opening.width_cm && opening.offset_cm < other.offset_cm + other.width_cm)
    if (conflict) add(`The ${opening.kind} overlaps another ${conflict.kind} on the ${wallNames[opening.wall].toLowerCase()}. Move one along the wall.`, opening.id, conflict.id)
  }
  for (const rect of [...blockedAreas(room), ...ownedRects(room)]) {
    if (![rect.w_cm, rect.d_cm].every(positive) || ![rect.x_cm, rect.y_cm].every(n => Number.isSafeInteger(n) && n >= 0) || rect.x_cm + rect.w_cm > w || rect.y_cm + rect.d_cm > d) add('Every item and blocked area must stay inside the room.', rect.id)
  }
  for (const item of [...room.owned_items, ...room.obstacles]) {
    if (!positive(item.height_cm) || item.height_cm > room.ceiling_height_cm) add('Item height must not exceed the ceiling.', item.id)
  }
  const walls = new Set<number>()
  const before = issues.length
  for (const zone of room.sloped_zones) {
    if (!Number.isInteger(zone.wall) || zone.wall < 0 || zone.wall > 3) add('Choose one of the four walls for the sloped ceiling.', zone.id)
    else if (walls.has(zone.wall)) add(`The ${wallNames[zone.wall].toLowerCase()} already has a sloped ceiling.`, zone.id)
    walls.add(zone.wall)
    if (!positive(zone.low_height_cm) || zone.low_height_cm >= room.ceiling_height_cm) add('The ceiling at the wall must be lower than the room height.', zone.id)
    if (!positive(zone.full_height_at_cm)) add('Enter where the ceiling reaches full height, in whole centimetres between 1 and 850.', zone.id)
  }
  // Only check headroom once the slopes themselves are valid, so one mistake gives one message.
  if (room.sloped_zones.length && issues.length === before) {
    const pieces = [
      ...ownedRects(room).map(rect => ({ ...rect, height_cm: room.owned_items.find(item => item.id === rect.id)!.height_cm })),
      ...room.obstacles.map(item => ({ ...item, label: item.label ?? (item.kind === 'radiator' ? 'Radiator' : 'Obstacle') })),
    ]
    for (const piece of pieces) {
      const above = headroom(room, piece)
      if (above.zone && piece.height_cm > above.height_cm) add(`${piece.label} is ${piece.height_cm} cm tall, but the sloped ceiling above it is only ${above.height_cm} cm. Move it further from the ${wallNames[above.zone.wall].toLowerCase()}.`, piece.id, above.zone.id)
    }
  }
  for (const radiator of room.obstacles.filter(o => o.kind === 'radiator')) {
    if (radiator.x_cm !== 0 && radiator.y_cm !== 0 && radiator.x_cm + radiator.w_cm !== w && radiator.y_cm + radiator.d_cm !== d) add('Radiators must stay against a wall.', radiator.id)
  }
  const furniture = ownedRects(room)
  for (const item of furniture) {
    for (const zone of blockedAreas(room)) {
      // User-reserved space blocks future additions, not furniture already owned.
      if (room.keep_free_zones.some(reserved => reserved.id === zone.id && !reserved.id.endsWith('_clearance'))) continue
      if (overlapsBlockedArea(room, item, zone)) add(`${item.label} overlaps ${zone.label ?? 'a blocked area'}.`, item.id, zone.id)
    }
    const other = furniture.find(other => other.id !== item.id && intersects(item, other))
    if (other) add(`${item.label} overlaps another piece of furniture.`, item.id, other.id)
  }
  return issues
}

export function roomIssue(room: RoomDraft): string {
  return roomIssues(room)[0]?.message ?? ''
}
