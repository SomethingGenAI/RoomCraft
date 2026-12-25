import type { PlanResponse } from '../../../schema/ts/roomcraft'

/** Fail closed if a certificate or any part of the purchase is missing. */
export function canShop(response: PlanResponse | null) {
  const plan = response?.plan
  const proof = plan?.verification
  if (response?.status !== 'verified' || !plan || !proof?.passed || !proof.context_hash ||
      proof.violations?.length || !response.verified_against || response.total_cents == null ||
      response.total_cents !== proof.total_cents || response.total_cents > plan.budget_cents ||
      response.delivery_cents == null || response.delivery_cents < 0) return false

  const lines = response.shopping_list ?? []
  const items = plan.items.filter(item => item.source === 'catalogue')
  for (const item of items) {
    const actual = lines.filter(line => line.item_id === item.id)
    const expected = item.snapshot.purchase_lines
    if (expected?.length) {
      if (expected.length !== actual.length) return false
      for (const part of expected) {
        const index = actual.findIndex(line => part.product_id === line.product_id &&
          part.quantity === line.quantity && part.unit_price_cents === line.unit_price_cents &&
          part.product_url === line.product_url)
        if (index < 0) return false
        actual.splice(index, 1)
      }
    } else if (actual.length !== 1 || actual[0].product_id !== item.product_id ||
        actual[0].quantity !== 1 || actual[0].unit_price_cents !== item.snapshot.price_cents) return false
  }
  return lines.every(line => items.some(item => line.item_id === item.id) && /^https?:\/\//i.test(line.product_url)) &&
    lines.reduce((n,line) => n + line.quantity * line.unit_price_cents, response.delivery_cents) === response.total_cents
}
