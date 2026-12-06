import { useMemo, useState } from 'react'
import type { ProductFeedback } from '../../../schema/ts/roomcraft'
import { useCataloguePicks as useLiveCataloguePicks } from '../api/useCataloguePicks'
import { cataloguePickProduct, type Pick } from '../pages/picks/picks'
import { budgetCents, type WishesDraft } from '../pages/ideas/wishes'
import { catalogue, localCatalogueEnabled, products } from './catalogue'

export function useLocalCataloguePicks(wishes: WishesDraft, _enabled: boolean) {
  const [choices, setChoices] = useState<Record<string, { variant: string; vote: 'like' | 'pass' | null }>>({})
  const [feedback, setFeedback] = useState<ProductFeedback[]>([])
  const [preferenceRevision, setRevision] = useState(0)
  const blocked = new Set(feedback.filter(vote => vote.vote === 'pass').map(vote => products.find(product => product.facts.product_id === vote.product_id)?.title))
  const picks = useMemo(() => {
    const budget = budgetCents(wishes.budget) ?? Number.MAX_SAFE_INTEGER
    const eligible = products.filter(product => !blocked.has(product.title) && product.facts.merchandise_cents <= budget)
    eligible.sort((a, b) => Number(b.facts.source_attribute_tags.includes(wishes.style.toLowerCase())) - Number(a.facts.source_attribute_tags.includes(wishes.style.toLowerCase())))
    const families = eligible.filter((product, index) => eligible.findIndex(other => other.title === product.title) === index)
    return families.slice(0, 2).map(product => {
      const choice = choices[product.title]
      const exact = products.find(option => option.facts.product_id === choice?.variant) ?? product
      const variants = products.filter(option => product.compatible_variant_product_ids.includes(option.facts.product_id))
      return { product: cataloguePickProduct(exact, variants), variantId: exact.facts.product_id, vote: choice?.vote ?? null } satisfies Pick
    })
  // Feedback and choices are the complete local preference state.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [wishes.budget, wishes.style, choices, feedback])
  function change(next: Pick[]) {
    setChoices(previous => ({ ...previous, ...Object.fromEntries(next.map(pick => [pick.product.name, { variant: pick.variantId, vote: pick.vote }])) }))
    setFeedback(previous => {
      const votes = new Map(previous.map(vote => [vote.product_id, vote]))
      for (const pick of next) if (pick.vote) votes.set(pick.variantId, { product_id: pick.variantId, variant_id: pick.product.variants.find(option => option.id === pick.variantId)?.record?.facts.variant_id ?? pick.variantId, vote: pick.vote })
      return [...votes.values()]
    })
    setRevision(value => value + 1)
  }
  function selectVariant(from: string, to: string) {
    const product = products.find(product => product.facts.product_id === from)
    if (!product?.compatible_variant_product_ids.includes(to)) return
    setChoices(previous => ({ ...previous, [product.title]: { variant: to, vote: previous[product.title]?.vote ?? null } }))
    setFeedback(previous => previous.map(vote => vote.product_id === from ? { ...vote, product_id: to, variant_id: products.find(product => product.facts.product_id === to)!.facts.variant_id } : vote))
    setRevision(value => value + 1)
  }
  function reset() { setChoices({}); setFeedback([]); setRevision(value => value + 1) }
  return { catalogue, picks, feedback, preferenceRevision, loading: false, error: '', change, selectVariant, reset, retry: () => setRevision(value => value + 1) }
}
export const useCataloguePicks = localCatalogueEnabled ? useLocalCataloguePicks : useLiveCataloguePicks
