/** Authored synthetic API fixtures. No retailer, live model or measured-room evidence. */
import type { CatalogueProductView, CatalogueView, PlanRequest, PlanResponse } from '../../../schema/ts/roomcraft'
import { createRoom } from '../pages/plan/model/sample'
import { emptyWishes } from '../pages/ideas/wishes'

export const snapshot = 'sha256:' + 'a'.repeat(64)
export function product(id: string, colour: string, cents: number): CatalogueProductView {
  return { facts: { product_id: id, variant_id: 'sku-' + id, category: 'desk', merchandise_cents: cents,
    width_cm: 60, depth_cm: 40, height_cm: 75, product_url: 'https://example.test/' + id,
    source_attribute_tags: [], untrusted_retailer_text: id, configuration_note: null }, title: 'Synthetic ' + id, retailer_id: 'synthetic', colour_label: colour,
    image_url: null, image_alt: id, photo_status: 'rights_unconfirmed', compatible_variant_product_ids: [id], price_checked_at: '2026-12-03T00:00:00Z' }
}
export const white = product('desk_white', 'White', 5000), grey = product('desk_grey', 'Grey', 7000)
white.compatible_variant_product_ids = grey.compatible_variant_product_ids = ['desk_white', 'desk_grey']
export const catalogue: CatalogueView = { catalogue_snapshot: snapshot, bundle_id: snapshot, products: [white, grey], available_categories: ['desk'], excluded: {}, assessed_at: '2026-12-03T00:00:00Z' }
export const wishes = { ...emptyWishes(), style: 'Scandinavian', budget: '500', mustHave: ['desk' as const], messages: [{ id: 'wish_1', text: 'A calm study room' }] }
export function roomFixture() {
  const room = createRoom(false)
  room.openings = [{ id: 'door', kind: 'door', wall: 0, offset_cm: 200, width_cm: 80, hinge: 'start', swing: 'outward' }]
  return room
}
export function verified(request: PlanRequest): PlanResponse {
  return { status: 'verified', reason: 'Synthetic backend verification passed.', verified_against: request.room, total_cents: 6000, delivery_cents: 1000,
    plan: { schema_version: '1.0', id: 'plan', room_id: request.room.id, room_revision: request.room.revision, budget_cents: request.budget_cents,
      catalogue_snapshot: snapshot, items: [{ id: 'catalogue_desk', source: 'catalogue', product_id: white.facts.product_id, role: 'must_have', priority: 1,
        snapshot: { w_cm: 60, d_cm: 40, height_cm: 75, front_clearance_cm: 50, price_cents: 5000, delivery_fee_cents: 1000, price_checked_at: white.price_checked_at } }],
      placements: [{ item: 'catalogue_desk', x_cm: 20, y_cm: 20, rotation: 0 }], verification: { passed: true, checker_version: 'synthetic', checked_at: white.price_checked_at, input_hash: snapshot, context_hash: snapshot, total_cents: 6000, violations: [] } },
    shopping_list: [{ item_id: 'catalogue_desk', product_id: white.facts.product_id, title: white.title, product_url: white.facts.product_url, quantity: 1, unit_price_cents: 5000 }] }
}
