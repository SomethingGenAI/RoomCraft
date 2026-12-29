import type { CatalogueProductView, ItemPlacement, ManualCatalogueItem, OwnedItem, Plan, ProductSnapshot, Room } from '../../../../schema/ts/roomcraft'
import type { RoomDraft } from '../plan/model/room'

/** Visual adapter only. Catalogue pieces are never serialized into Room.owned_items. */
export type CataloguePiece = Pick<ManualCatalogueItem, 'id' | 'product_id'> & { placement?: Omit<ItemPlacement, 'item'>; manuallyAdded?: true }

/** Match resizeWall's change of origin without turning purchases into possessions. */
export function shiftedPieces(room: RoomDraft | null, next: RoomDraft, pieces: CataloguePiece[]) {
  const dx = (next.origin_offset?.x_cm ?? 0) - (room?.origin_offset?.x_cm ?? 0)
  const dy = (next.origin_offset?.y_cm ?? 0) - (room?.origin_offset?.y_cm ?? 0)
  if (!dx && !dy) return
  return pieces.map(item => item.placement ? {...item, placement: {...item.placement,
    x_cm: item.placement.x_cm - dx, y_cm: item.placement.y_cm - dy,
  }} : item)
}

// Provenance belongs to this visual adapter and is stripped with the catalogue overlay.
export type CataloguePreviewItem = OwnedItem & { product_id: string; clearance_source?: 'plan_snapshot' | 'catalogue_policy'; manuallyAdded?: true; wall_anchored?: true }
export const clearanceFields = ['front_clearance_cm', 'left_clearance_cm', 'back_clearance_cm', 'right_clearance_cm'] as const
export function hasClearances(item: OwnedItem | ProductSnapshot): boolean {
  return clearanceFields.every(field => Number.isInteger(item[field]) && item[field]! >= 0)
}
function matchesProduct(snapshot: ProductSnapshot, product: CatalogueProductView): boolean {
  const facts = product.facts
  return snapshot.w_cm === facts.width_cm && snapshot.d_cm === facts.depth_cm && snapshot.height_cm === facts.height_cm &&
    snapshot.price_cents === facts.merchandise_cents && (!snapshot.purchase_lines?.length ||
      snapshot.purchase_lines[0].product_id === facts.product_id && snapshot.purchase_lines[0].quantity === 1)
}
/** Server serialization may add schema defaults and reorder keys, never change supplied input. */
export function matchesInput(actual: unknown, expected: unknown): boolean {
  if (Array.isArray(expected)) return Array.isArray(actual) && actual.length === expected.length && expected.every((item, index) => matchesInput(actual[index], item))
  if (expected && typeof expected === 'object') return !!actual && typeof actual === 'object' && Object.entries(expected).every(([key, value]) => value === undefined || matchesInput((actual as Record<string, unknown>)[key], value))
  return actual === expected
}
export function measuredRoom(room: RoomDraft): Room {
  const { piece_shapes: _shapes, owned_item_info: _info, radiator_walls: _walls, origin_offset: _origin, window_clearance_depths: _depths, ...measured } = room
  return measured
}
/** Reuse the solver's poses for movable owned items without changing the measured room. */
export function ownedWithPlanPositions(room: RoomDraft, plan?: Plan | null): OwnedItem[] {
  if (!plan?.verification?.passed || plan.room_id !== room.id || plan.room_revision !== room.revision) return room.owned_items
  const positions = new Map((plan.placements ?? []).map(placement => [placement.item, placement]))
  const ownedPositions = new Map(plan.items.flatMap(item => {
    const placement = positions.get(item.id)
    if (item.source !== 'owned' || !placement) return []
    const { x_cm, y_cm, rotation } = placement
    return [[item.owned_item_id, { x_cm, y_cm, rotation }] as const]
  }))
  return room.owned_items.map(item => {
    const placement = ownedPositions.get(item.id)
    return item.mode === 'place_anywhere' && placement ? { ...item, placement } : item
  })
}
export function previewRoom(room: RoomDraft, pieces: CataloguePiece[], products: CatalogueProductView[], plan?: Plan | null, catalogueSnapshot?: string): RoomDraft {
  const currentPlan = plan?.room_id === room.id && plan.room_revision === room.revision && plan.catalogue_snapshot === catalogueSnapshot &&
    plan.verification?.passed && plan.verification.context_hash && !plan.verification.violations?.length ? plan : null
  const catalogue = pieces.flatMap(piece => {
    if (!piece.placement) return []
    const product = products.find(product => product.facts.product_id === piece.product_id)
    const snapshot = currentPlan?.items.find(item => item.id === piece.id && item.source === 'catalogue' && item.product_id === piece.product_id &&
      (!item.snapshot.purchase_lines?.length || item.snapshot.purchase_lines[0].product_id === piece.product_id && item.snapshot.purchase_lines[0].quantity === 1) &&
      (!product || matchesProduct(item.snapshot, product)))
    const source = snapshot?.source === 'catalogue' ? snapshot.snapshot :
      product?.planning_snapshot && matchesProduct(product.planning_snapshot, product) ? product.planning_snapshot : null
    const size = source ? { w_cm: source.w_cm, d_cm: source.d_cm, height_cm: source.height_cm } :
      product ? { w_cm: product.facts.width_cm, d_cm: product.facts.depth_cm, height_cm: product.facts.height_cm } : null
    const clearance = source && hasClearances(source) ? { ...Object.fromEntries(clearanceFields.map(field => [field, source[field]])),
      clearance_source: snapshot?.source === 'catalogue' ? 'plan_snapshot' as const : 'catalogue_policy' as const } : {}
    return size ? [{ id: piece.id, product_id: piece.product_id, label: product?.title.split(' - ')[0] ?? piece.product_id, ...size, ...clearance, mode: 'fixed' as const, placement: piece.placement,
      ...(source?.wall_anchoring ? { wall_anchored: true as const } : {}),
      ...(piece.manuallyAdded ? { manuallyAdded: true as const } : {}) }] : []
  })
  return { ...room, owned_items: [...room.owned_items, ...catalogue] }
}
export function piecesFromPlan(plan: Plan, manuallyAdded: ReadonlySet<string> = new Set()): CataloguePiece[] {
  return plan.items.flatMap(item => {
    if (item.source !== 'catalogue') return []
    const placed = plan.placements?.find(placement => placement.item === item.id)
    if (!placed) return []
    return [{ id: item.id, product_id: item.product_id, placement: { x_cm: placed.x_cm, y_cm: placed.y_cm, rotation: placed.rotation },
      ...(manuallyAdded.has(item.product_id) ? { manuallyAdded: true as const } : {}) }]
  })
}
