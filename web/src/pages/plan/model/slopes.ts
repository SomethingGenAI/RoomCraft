import { newElementId, roomSize, wallRect } from './room'
import type { Rect, RoomDraft } from './room'

/**
 * Sloped ceilings (schema `sloped_zones`): along one whole wall the ceiling starts at the
 * knee-wall height and rises linearly until `full_height_at_cm` from that wall, where it
 * reaches the room height. All numbers are plan centimetres.
 */
export type SlopedZone = RoomDraft['sloped_zones'][number]

/** Distance from a wall into the room for a footprint: the side nearest that wall counts. */
function distanceFromWall(room: RoomDraft, wall: number, rect: Pick<Rect, 'x_cm' | 'y_cm' | 'w_cm' | 'd_cm'>): number {
  const [w, d] = roomSize(room)
  return [rect.y_cm, w - rect.x_cm - rect.w_cm, d - rect.y_cm - rect.d_cm, rect.x_cm][wall]
}

/** Ceiling height a distance from the sloped wall; never above the room height. */
export function ceilingAtDistance(room: RoomDraft, zone: SlopedZone, distance: number): number {
  const rise = room.ceiling_height_cm - zone.low_height_cm
  return Math.min(room.ceiling_height_cm, zone.low_height_cm + rise * Math.max(0, distance) / zone.full_height_at_cm)
}

/**
 * Lowest ceiling above a footprint, rounded down to whole cm, and the slope causing it.
 * The ceiling is lowest on the side of the footprint nearest each sloped wall.
 */
export function headroom(room: RoomDraft, rect: Pick<Rect, 'x_cm' | 'y_cm' | 'w_cm' | 'd_cm'>): { height_cm: number; zone?: SlopedZone } {
  let lowest: { height_cm: number; zone?: SlopedZone } = { height_cm: room.ceiling_height_cm }
  for (const zone of room.sloped_zones) {
    const height = Math.floor(ceilingAtDistance(room, zone, distanceFromWall(room, zone.wall, rect)))
    if (height < lowest.height_cm) lowest = { height_cm: height, zone }
  }
  return lowest
}

/** Floor area under a slope, for drawing; clipped to the room. */
export function slopeArea(room: RoomDraft, zone: SlopedZone): Rect {
  const [w, d] = roomSize(room)
  const along = zone.wall % 2 === 0 ? w : d
  const across = zone.wall % 2 === 0 ? d : w
  return { ...wallRect(room, zone.wall, 0, along, Math.min(zone.full_height_at_cm, across)), id: zone.id }
}

/** Default for a new slope: knee wall at about half the room height, full height 150 cm in. */
export function addSlope(room: RoomDraft, wall: number): RoomDraft {
  const zone: SlopedZone = {
    id: newElementId('slope'), wall,
    low_height_cm: Math.max(1, Math.min(room.ceiling_height_cm - 1, Math.round(room.ceiling_height_cm / 2))),
    full_height_at_cm: 150,
  }
  return { ...room, sloped_zones: [...room.sloped_zones, zone] }
}

export function updateSlope(room: RoomDraft, id: string, change: Partial<Omit<SlopedZone, 'id'>>): RoomDraft {
  return { ...room, sloped_zones: room.sloped_zones.map(zone => zone.id === id ? { ...zone, ...change } : zone) }
}

export function removeSlope(room: RoomDraft, id: string): RoomDraft {
  return { ...room, sloped_zones: room.sloped_zones.filter(zone => zone.id !== id) }
}
