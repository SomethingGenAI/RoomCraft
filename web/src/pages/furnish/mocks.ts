import { intersects, ownedRects, type RoomDraft } from '../plan/model/room'
import { roomIssues } from '../plan/model/validation'

export type MockItem = RoomDraft['owned_items'][number] & { product_id?: string; finish?: string }
export type MockFurniture = { items: MockItem[]; pins: string[] }
export const isMockFurniture = (id: string) => id.startsWith('mock_')

/** Additional draft rules for mock additions; this is not solver verification. */
export function furnishIssue(before: RoomDraft, next: RoomDraft, pins: string[]): string {
  for (const id of pins) {
    const original = before.owned_items.find(item => item.id === id)
    const changed = next.owned_items.find(item => item.id === id)
    if (!original || !changed) continue
    const moved = original.placement?.x_cm !== changed.placement?.x_cm ||
      original.placement?.y_cm !== changed.placement?.y_cm ||
      original.placement?.rotation !== changed.placement?.rotation
    const resized = original.w_cm !== changed.w_cm || original.d_cm !== changed.d_cm
    if (moved || resized) return 'Choose Allow moving before changing this piece.'
  }
  // Reject only problems this edit adds. A room can already be in conflict (e.g. pieces left
  // over from an earlier room); removing or moving pieces to resolve that must stay possible.
  const key = (issue: { message: string; ids: string[] }) => `${issue.message}|${[...issue.ids].sort().join(',')}`
  const known = new Set(roomIssues(before).map(key))
  const added = roomIssues(next).find(issue => !known.has(key(issue)))
  if (added) return added.message
  const reserved = (room: RoomDraft) => ownedRects(room).filter(item => isMockFurniture(item.id) && room.keep_free_zones.some(zone => intersects(item, zone)))
  const blocked = new Set(reserved(before).map(item => item.id))
  const conflict = reserved(next).find(item => !blocked.has(item.id))
  return conflict ? `${conflict.label} overlaps a reserved area.` : ''
}
