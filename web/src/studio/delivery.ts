import type { CatalogueProductView, PlanResponse } from '../../../schema/ts/roomcraft'

// German standard furniture freight, checked 25 Dec 2026. A separate planning
// estimate. Neither these rates nor a delivery allowance enter the solver.
const ikea = 'https://www.ikea.com/de/de/customer-service/services/delivery/'
const jysk = 'https://jysk.de/customer-service-category/2784?question=ka0P9000000PjmjIAC'

export function estimateDelivery(response: PlanResponse, products: CatalogueProductView[]) {
  const retailers = new Map(products.map(p => [p.facts.product_id, p.retailer_id]))
  const items = new Map((response.plan?.items ?? []).flatMap(item =>
    item.source === 'catalogue' ? [[item.id, retailers.get(item.product_id)] as const] : []))
  const orders = new Map<string, number>()
  for (const line of response.shopping_list ?? []) {
    const retailer = items.get(line.item_id)
    if (!retailer || !['ikea_de', 'jysk_de'].includes(retailer)) return null
    orders.set(retailer, (orders.get(retailer) ?? 0) + line.unit_price_cents * line.quantity)
  }
  if (!orders.size || response.total_cents == null) return null
  const fees = [...orders].map(([retailer, cents]) => retailer === 'ikea_de'
    ? { name: 'IKEA', url: ikea, from: false, cents: cents <= 40000 ? 8900 : cents <= 100000 ? 9900 : 15900 }
    : { name: 'JYSK', url: jysk, from: true, cents: 4999 })
  return {
    fees,
    from: fees.some(fee => fee.from),
    total: fees.reduce((sum, fee) => sum + fee.cents, response.total_cents),
  }
}
