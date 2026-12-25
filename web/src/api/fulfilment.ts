import type { PlanDestination, PlanResponse } from '../../../schema/ts/roomcraft'

// Use the existing Munich self-transport policy. This reference store does
// not establish local stock or a reservation for any product.
export const furnitureOnly = {
  postal_code: '80331',
  fulfilment_mode: 'self_transport',
  pickup_store_id: 'ikea_de_066',
} as const satisfies PlanDestination

export function matchesFulfilment(response: PlanResponse, destination: PlanDestination) {
  const quote = response.plan?.delivery
  if (destination.fulfilment_mode !== 'self_transport') return quote?.fulfilment_mode !== 'self_transport'
  return quote?.fulfilment_mode === 'self_transport' &&
    quote.postal_code === destination.postal_code &&
    quote.pickup_store_id === destination.pickup_store_id &&
    quote.orders?.length === 0 && response.delivery_cents === 0 &&
    response.total_cents != null && quote.product_subtotal_cents === response.total_cents
}
