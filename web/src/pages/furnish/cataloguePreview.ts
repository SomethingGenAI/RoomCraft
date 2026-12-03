import type { CatalogueProductView, ItemPlacement, ManualCatalogueItem, Plan, Room } from '../../../../schema/ts/roomcraft'
import type { RoomDraft } from '../plan/model/room'

/** Visual adapter only. Catalogue pieces are never serialized into Room.owned_items. */
export type CataloguePiece = Pick<ManualCatalogueItem, 'id' | 'product_id'> & { placement?: Omit<ItemPlacement, 'item'> }
/** Server serialization may add schema defaults and reorder keys, never change supplied input. */
export function matchesInput(actual: unknown, expected: unknown): boolean {
  if (Array.isArray(expected)) return Array.isArray(actual) && actual.length === expected.length && expected.every((item, index) => matchesInput(actual[index], item))
  if (expected && typeof expected === 'object') return !!actual && typeof actual === 'object' && Object.entries(expected).every(([key, value]) => value === undefined || matchesInput((actual as Record<string, unknown>)[key], value))
  return actual === expected
}
export function measuredRoom(room: RoomDraft): Room {
  const { piece_shapes: _shapes, owned_item_info: _info, ...measured } = room
  return measured
}
export function previewRoom(room: RoomDraft, pieces: CataloguePiece[], products: CatalogueProductView[], plan?: Plan | null): RoomDraft {
  const catalogue = pieces.flatMap(piece => {
    if (!piece.placement) return []
    const product = products.find(product => product.facts.product_id === piece.product_id)
    const snapshot = plan?.items.find(item => item.id === piece.id && item.source === 'catalogue')
    const size = snapshot?.source === 'catalogue' ? { w_cm: snapshot.snapshot.w_cm, d_cm: snapshot.snapshot.d_cm, height_cm: snapshot.snapshot.height_cm } :
      product ? { w_cm: product.facts.width_cm, d_cm: product.facts.depth_cm, height_cm: product.facts.height_cm } : null
    return size ? [{ id: piece.id, product_id: piece.product_id, label: product?.title.split(' - ')[0] ?? piece.product_id, ...size, mode: 'fixed' as const, placement: piece.placement }] : []
  })
  return { ...room, owned_items: [...room.owned_items, ...catalogue] }
}
export function piecesFromPlan(plan: Plan): CataloguePiece[] {
  return plan.items.flatMap(item => {
    if (item.source !== 'catalogue') return []
    const placed = plan.placements?.find(placement => placement.item === item.id)
    if (!placed) return []
    return [{ id: item.id, product_id: item.product_id, placement: { x_cm: placed.x_cm, y_cm: placed.y_cm, rotation: placed.rotation } }]
  })
}
