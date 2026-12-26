import type { CatalogueProductView as Product, CatalogueView, ProductFeedback, StyleRecommendationsRequest } from '../../../schema/ts/roomcraft'
import { recommendFurniture } from '../api/catalogue'
import { furnitureOnly } from '../api/fulfilment'
import { sameSize } from './edits'

type Query = {
  source: CatalogueView
  style: string
  available: number
  feedback: ProductFeedback[]
  revision: number
  signal: AbortSignal
  inRoom?: string[]
} & (
  | { current: Product; passed: Product[]; cheaper: boolean; category?: never }
  | { category: string; current?: never; passed?: never; cheaper?: never }
)

/** Rank with the same model and feedback used during planning. A skip is local
 * to this comparison, so cancelling never invalidates the plan the user kept. */
export async function alternatives({ source, current, category: requested, style, available, feedback, revision, passed=[], cheaper, signal, inRoom=[] }: Query) {
  const category = current ? current.facts.category : requested
  const candidates = new Map(source.products.map(p => [p.facts.product_id, p]))
  const votes = new Map(feedback.map(f => [f.product_id, f]))
  for (const p of passed) {
    const { product_id, variant_id } = p.facts
    votes.set(product_id, { product_id, variant_id, vote: 'pass' })
  }
  const excluded = new Set(inRoom)
  if (current) excluded.add(current.facts.product_id)
  for (const vote of votes.values()) if (vote.vote === 'pass') excluded.add(vote.product_id)
  const cap = cheaper ? Math.min(available, current.facts.merchandise_cents-1) : available
  if (cap <= 0) return []
  const query: StyleRecommendationsRequest = {
    ...furnitureOnly,
    catalogue_snapshot: source.catalogue_snapshot,
    preference_revision: revision,
    categories: [category],
    budget_cents: cap,
    feedback: [...votes.values()],
    exclude_product_ids: [...excluded],
    style_text: [category.replaceAll('_', ' '), style.trim()].filter(Boolean).join(' ').slice(0, 3000),
    limit: 20,
  }
  const { ranking } = await recommendFurniture(query, signal)
  if (ranking.catalogue_snapshot !== source.catalogue_snapshot || ranking.preference_revision !== revision ||
      ranking.fulfilment_mode !== furnitureOnly.fulfilment_mode ||
      ranking.pickup_store_id !== furnitureOnly.pickup_store_id ||
      ranking.postal_code !== furnitureOnly.postal_code) {
    throw Error('These suggestions are out of date. Try again.')
  }
  // The ranking supplies identifiers only. Draw dimensions and prices from the
  // loaded snapshot, including compatible finishes in the same ranked family.
  const options = new Set<Product>()
  for (const hit of ranking.hits) {
    const match = candidates.get(hit.facts.product_id)
    if (!match || match.facts.variant_id !== hit.facts.variant_id) continue
    for (const id of [hit.facts.product_id, ...hit.compatible_variant_product_ids]) {
      const p = candidates.get(id)
      if (!p || excluded.has(id) || p.facts.category !== category ||
          p.facts.merchandise_cents > cap || (current && !sameSize(current, p))) continue
      if (p === match || match.compatible_variant_product_ids.includes(id)) options.add(p)
    }
  }
  return [...options]
}
