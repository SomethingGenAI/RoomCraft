import { intersects, ownedRects, type RoomDraft } from '../plan/model/room'
import { roomIssue } from '../plan/model/validation'

/** Editor feedback only. Acceptance always comes from the backend independent checker. */
export function furnishIssue(before: RoomDraft, next: RoomDraft, pins: string[]): string {
  for (const id of pins) {
    const original = before.owned_items.find(item => item.id === id)
    const changed = next.owned_items.find(item => item.id === id)
    if (!original || !changed) continue
    const moved = original.placement?.x_cm !== changed.placement?.x_cm ||
      original.placement?.y_cm !== changed.placement?.y_cm || original.placement?.rotation !== changed.placement?.rotation
    if (moved || original.w_cm !== changed.w_cm || original.d_cm !== changed.d_cm) return 'Choose Allow moving before changing this piece.'
  }
  const catalogueIds = new Set(next.owned_items.filter(item => 'product_id' in item).map(item => item.id))
  const conflict = ownedRects(next).filter(item => catalogueIds.has(item.id)).find(item => next.keep_free_zones.some(zone => intersects(item, zone)))
  return roomIssue(next) || (conflict ? conflict.label + ' overlaps a reserved area.' : '')
}
