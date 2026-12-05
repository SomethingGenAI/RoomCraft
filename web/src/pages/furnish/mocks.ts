import { intersects, ownedRects, type RoomDraft } from '../plan/model/room'
import { roomIssues } from '../plan/model/validation'

export type MockItem = RoomDraft['owned_items'][number] & { product_id?: string; finish?: string }
export type MockFurniture = { items: MockItem[]; pins: string[] }
export const isMockFurniture = (id: string) => id.startsWith('mock_')

function reservedConflicts(room: RoomDraft) {
  return ownedRects(room).filter(item => isMockFurniture(item.id)).flatMap(item =>
    room.keep_free_zones.filter(zone => intersects(item, zone)).map(zone => ({ key: `${item.id}|${zone.id}`, label: item.label })))
}

/** Validate the current combined draft, including reservations that exempt owned items. */
export function furnishDraftIssue(room: RoomDraft): string {
  const conflict = reservedConflicts(room)[0]
  return roomIssues(room)[0]?.message ?? (conflict ? `${conflict.label} overlaps a reserved area.` : '')
}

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
  const key = (issue: { message: string; ids: string[]; code?: string }) => `${issue.code ?? issue.message}|${[...issue.ids].sort().join(',')}`
  const known = new Set(roomIssues(before).map(key))
  const added = roomIssues(next).find(issue => !known.has(key(issue)))
  if (added) return added.message
  const blocked = new Set(reservedConflicts(before).map(item => item.key))
  const conflict = reservedConflicts(next).find(item => !blocked.has(item.key))
  return conflict ? `${conflict.label} overlaps a reserved area.` : ''
}
