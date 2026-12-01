import { roomSize } from '../model/room'
import type { Rect, RoomDraft } from '../model/room'

/** Snap free pieces within a small pointer distance; typed positions stay exact. */
export function snapToWalls(room: RoomDraft, item: Rect, x: number, y: number, tolerance: number) {
  const free = room.owned_items.some(piece => piece.id === item.id) ||
    room.keep_free_zones.some(zone => zone.id === item.id && !zone.id.endsWith('_clearance'))
  if (!free) return { x, y }
  const [width, depth] = roomSize(room)
  function snap(value: number, limit: number) {
    if (limit < 0) return value
    const edge = Math.abs(value) <= Math.abs(value - limit) ? 0 : limit
    return Math.abs(value - edge) <= tolerance ? edge : value
  }
  return { x: snap(x, width - item.w_cm), y: snap(y, depth - item.d_cm) }
}
