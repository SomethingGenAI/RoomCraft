import { MAX_ROOM_SIDE_CM, blockedAreas, intersects, overlapsBlockedArea, ownedRects, roomSize, wallNames } from './room'
import { headroom } from './slopes'
import type { RoomDraft } from './room'

export type RoomIssue = { message: string; ids: string[]; code?: string }

/** Keep warning text and affected objects together; colours never decide validity. */
export function roomIssues(room: RoomDraft): RoomIssue[] {
  const issues: RoomIssue[] = []
  const add = (message: string, ...ids: string[]) => issues.push({ message, ids })
  const [w, d] = roomSize(room)
  const positive = (n: number) => Number.isSafeInteger(n) && n > 0 && n <= 850
  if (![w, d].every(n => Number.isSafeInteger(n) && n > 0 && n <= MAX_ROOM_SIDE_CM)) return [{ message: 'Use whole centimetres between 1 and 3000 for room sides.', ids: [] }]
  if (!positive(room.ceiling_height_cm)) return [{ message: 'Use whole centimetres between 1 and 850 for room height.', ids: [] }]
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
    if (!Number.isInteger(zone.full_height_at_cm) || zone.full_height_at_cm < 1 || zone.full_height_at_cm > MAX_ROOM_SIDE_CM) add('Enter where the ceiling reaches full height, in whole centimetres between 1 and 3000.', zone.id)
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
      if (!overlapsBlockedArea(room, item, zone)) continue
      const reserved = room.keep_free_zones.some(area => area.id === zone.id && !area.id.endsWith('_clearance'))
      if (reserved && room.owned_items.some(owned => owned.id === item.id && owned.mode === 'replace')) continue
      const message = reserved
        ? `${item.label} overlaps a reserved area. Move the item or adjust the reserved area before continuing.`
        : `${item.label} overlaps ${zone.label ?? 'a blocked area'}.`
      issues.push({ code: 'blocked-area', message, ids: [item.id, zone.id] })
    }
    for (const other of furniture.filter(other => other.id !== item.id && intersects(item, other))) {
      issues.push({ code: 'furniture-overlap', message: `${item.label} overlaps another piece of furniture.`, ids: [item.id, other.id] })
    }
  }
  for (const obstacle of room.obstacles) {
    for (const area of blockedAreas(room).filter(area => area.id !== obstacle.id && (room.obstacles.some(item => item.id === area.id) || room.openings.some(item => item.id === area.id)))) {
      if (overlapsBlockedArea(room, obstacle, area)) issues.push({ code: 'obstacle-overlap', message: `${obstacle.label ?? 'Obstacle'} overlaps ${area.label ?? 'a blocked area'}.`, ids: [obstacle.id, area.id] })
    }
  }
  return issues
}

export function roomIssue(room: RoomDraft): string {
  return roomIssues(room)[0]?.message ?? ''
}
