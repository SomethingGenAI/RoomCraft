import { useCallback, useEffect, useRef, useState } from 'react'
import type { CatalogueProductView, CatalogueView, PlanDestination, ProductFeedback, StyleRecommendationsRequest, StyleRecommendationsResponse } from '../../../schema/ts/roomcraft'
import type { WishesDraft } from '../pages/ideas/wishes'
import { budgetCents } from '../pages/ideas/wishes'
import { cataloguePickProduct, type Pick } from '../pages/picks/picks'
import { loadCatalogue, recommendFurniture } from './catalogue'

type State = { catalogue: CatalogueView | null; picks: Pick[]; feedback: ProductFeedback[]; loading: boolean; error: string; preferenceRevision: number }
const initial = (): State => ({ catalogue: null, picks: [], feedback: [], loading: false, error: '', preferenceRevision: 0 })

function makePick(record: CatalogueProductView, products: CatalogueProductView[], allowed: string[]): Pick {
  const variants = products.filter(product => allowed.includes(product.facts.product_id))
  return { product: cataloguePickProduct(record, variants.length ? variants : [record]),
    variantId: record.facts.product_id, vote: null }
}

function requestFor(catalogue: CatalogueView, brief: string, feedback: ProductFeedback[], revision: number, limit: number): StyleRecommendationsRequest {
  const [style, messages, budget] = JSON.parse(brief) as [string, string[], string]
  return { catalogue_snapshot: catalogue.catalogue_snapshot, preference_revision: revision,
    style_text: [style, ...messages].filter(Boolean).join(' '),
    budget_cents: budgetCents(budget) ?? 0, limit, feedback }
}

function responsePicks(response: StyleRecommendationsResponse, request: StyleRecommendationsRequest): Pick[] {
  if (response.ranking.catalogue_snapshot !== request.catalogue_snapshot ||
      response.ranking.preference_revision !== request.preference_revision ||
      (request.fulfilment_mode && (response.ranking.fulfilment_mode !== request.fulfilment_mode ||
        response.ranking.pickup_store_id !== request.pickup_store_id || response.ranking.postal_code !== request.postal_code))) {
    throw new Error('The furniture response is out of date. Try again.')
  }
  return response.ranking.hits.map(hit => {
    const record = response.products.find(product => product.facts.product_id === hit.facts.product_id &&
      product.facts.variant_id === hit.facts.variant_id)
    if (!record) throw new Error('The furniture response is incomplete. Try again.')
    return makePick(record, response.products, hit.compatible_variant_product_ids)
  })
}

function browseProducts(catalogue: CatalogueView, request: StyleRecommendationsRequest): CatalogueProductView[] {
  const blocked = new Set([...(request.exclude_product_ids ?? []),
    ...(request.feedback ?? []).filter(vote => vote.vote === 'pass').map(vote => vote.product_id)])
  return catalogue.products.filter(product => !blocked.has(product.facts.product_id) &&
    product.facts.merchandise_cents <= request.budget_cents)
}

/** For a sequence of style votes, offer one finish family at a time. */
function distinctPicks(picks: Pick[], blocked: string[]) {
  const seen = new Set(blocked)
  return picks.filter(pick => {
    if (seen.has(pick.variantId)) return false
    seen.add(pick.variantId)
    for (const variant of pick.product.variants) seen.add(variant.id)
    return true
  })
}

/** One room's transient choices. Late responses cannot replace newer preferences or a reset. */
export function useCataloguePicks(wishes: WishesDraft, enabled: boolean, mode: 'pair' | 'deck' = 'pair', destination?: PlanDestination) {
  const [state, setState] = useState<State>(initial)
  const [reload, setReload] = useState(0)
  const current = useRef(state)
  const revision = useRef(0)
  const pending = useRef<AbortController | null>(null)
  const loadedBrief = useRef('')
  const loadedReload = useRef(-1)
  const brief = JSON.stringify([wishes.style, wishes.messages.map(message => message.text), wishes.budget, destination])
  const apply = useCallback((next: State) => {
    const updated = { ...next, preferenceRevision: revision.current }
    current.current = updated; setState(updated)
  }, [])

  useEffect(() => {
    if (!enabled) {
      pending.current?.abort()
      if (current.current.loading) apply({ ...current.current, loading: false, error: 'Update interrupted. Try again.' })
      return
    }
    if (loadedBrief.current === brief && loadedReload.current === reload && current.current.picks.length) return
    const controller = new AbortController()
    pending.current?.abort(); pending.current = controller
    const version = ++revision.current
    apply({ ...current.current, loading: true, error: '', picks: [] })
    async function load() {
      try {
        const catalogue = await loadCatalogue(controller.signal, destination)
        if (version !== revision.current || controller.signal.aborted) return
        apply({ ...current.current, catalogue })
        const deck = mode === 'deck'
        const query = { ...requestFor(catalogue, brief, current.current.feedback, version, deck ? 12 : 2), ...destination }
        if (deck) {
          const voted = new Set(current.current.feedback.map(vote => vote.product_id))
          query.exclude_product_ids = [...new Set(catalogue.products
            .filter(product => voted.has(product.facts.product_id))
            .flatMap(product => [product.facts.product_id, ...product.compatible_variant_product_ids]))]
        }
        let picks: Pick[]
        if (query.style_text.trim()) {
          const result = await recommendFurniture(query, controller.signal)
          picks = responsePicks(result, query)
        } else {
          // No style requested: browse real products without inventing a query embedding.
          const products = browseProducts(catalogue, query)
          if (deck) {
            // Mix categories on the first unranked cards instead of showing an
            // alphabetical run of near-identical beds or chairs.
            const first = new Map<string, CatalogueProductView>()
            for (const p of products) if (!first.has(p.facts.category)) first.set(p.facts.category, p)
            const featured = [...new Set([...first.values(), ...products])].slice(0, 40)
            picks = featured.map(product => makePick(product, products, product.compatible_variant_product_ids))
          } else {
            picks = products.slice(0, 2).map(product => makePick(product, products, product.compatible_variant_product_ids))
          }
        }
        if (deck) picks = distinctPicks(picks, query.exclude_product_ids ?? []).slice(0, 12)
        if (version !== revision.current || controller.signal.aborted) return
        loadedBrief.current = brief; loadedReload.current = reload
        apply({ ...current.current, catalogue, picks, loading: false, error: '' })
      } catch (error) {
        if (version !== revision.current || controller.signal.aborted) return
        apply({ ...current.current, loading: false, error: error instanceof Error ? error.message : 'Furniture is unavailable. Try again.' })
      }
    }
    void load()
    return () => { controller.abort(); pending.current?.abort() }
  }, [apply, brief, enabled, reload, mode, destination])

  async function replace(index: number) {
    const catalogue = current.current.catalogue
    if (!catalogue) return
    const controller = new AbortController()
    pending.current?.abort(); pending.current = controller
    const version = ++revision.current
    apply({ ...current.current, loading: true, error: '' })
    try {
      const query = { ...requestFor(catalogue, brief, current.current.feedback, version, 1), ...destination }
      query.exclude_product_ids = current.current.picks.filter((_, position) => position !== index).map(pick => pick.variantId)
      let next: Pick | null = null
      if (query.style_text.trim()) {
        const result = await recommendFurniture(query, controller.signal)
        next = responsePicks(result, query)[0] ?? null
      } else {
        const products = browseProducts(catalogue, query)
        const record = products[0]
        if (record) next = makePick(record, products, record.compatible_variant_product_ids)
      }
      if (version !== revision.current || controller.signal.aborted) return
      apply({ ...current.current, picks: current.current.picks.map((pick, position) => position === index && next ? next : pick), loading: false })
    } catch (error) {
      if (version !== revision.current || controller.signal.aborted) return
      apply({ ...current.current, loading: false, error: error instanceof Error ? error.message : 'Furniture is unavailable. Try again.' })
    }
  }

  function change(picks: Pick[]) {
    const before = current.current
    // Replacement cards can overlap another card's previously loaded colour choices.
    if (before.loading || new Set(picks.map(pick => pick.variantId)).size !== picks.length) return
    ++revision.current
    const votes = new Map(before.feedback.map(vote => [vote.product_id, vote]))
    const next = picks.map((pick, index) => {
      const previous = before.picks[index]
      const record = pick.product.variants.find(option => option.id === pick.variantId)?.record
      if (previous?.vote === 'like' && previous.variantId !== pick.variantId) votes.delete(previous.variantId)
      if (record && pick.vote) votes.set(record.facts.product_id, { product_id: record.facts.product_id, variant_id: record.facts.variant_id, vote: pick.vote })
      return record ? { ...pick, product: cataloguePickProduct(record, pick.product.variants.flatMap(option => option.record ? [option.record] : [])) } : pick
    })
    const passed = next.findIndex((pick, index) => pick.vote === 'pass' && before.picks[index]?.vote !== 'pass')
    if (mode === 'deck') {
      // Both votes advance. Keep the vote on the exact SKU after its card leaves.
      apply({ ...before, picks: next.filter(p => !p.vote), feedback: [...votes.values()] })
      if (next.length && next.every(p => p.vote)) setReload(value => value + 1)
      return
    }
    apply({ ...before, picks: next, feedback: [...votes.values()] })
    if (passed >= 0) void replace(passed)
  }

  function reset() { pending.current?.abort(); ++revision.current; loadedBrief.current = ''; loadedReload.current = -1; apply(initial()); setReload(value => value + 1) }
  function selectVariant(fromId: string, toId: string) {
    const before = current.current, catalogue = before.catalogue
    const from = catalogue?.products.find(product => product.facts.product_id === fromId)
    const to = catalogue?.products.find(product => product.facts.product_id === toId)
    if (!from || !to || (fromId !== toId && !from.compatible_variant_product_ids.includes(toId))) return
    if (fromId !== toId && before.picks.some(pick => pick.variantId === fromId) && before.picks.some(pick => pick.variantId === toId)) return
    pending.current?.abort(); ++revision.current
    const votes = new Map(before.feedback.map(vote => [vote.product_id, vote]))
    if (votes.get(fromId)?.vote === 'like' && fromId !== toId) {
      votes.delete(fromId); votes.set(toId, { product_id: toId, variant_id: to.facts.variant_id, vote: 'like' })
    }
    const variants = catalogue!.products.filter(product => from.compatible_variant_product_ids.includes(product.facts.product_id))
    apply({ ...before, loading: false, error: before.loading ? 'Ranking update interrupted by a colour choice. Retry to continue ranking.' : before.error,
      feedback: [...votes.values()], picks: before.picks.map(pick => pick.variantId === fromId ? { ...pick, variantId: toId, product: cataloguePickProduct(to, variants) } : pick) })
  }
  function retry() { const index = current.current.picks.findIndex(pick => pick.vote === 'pass'); if (index >= 0) void replace(index); else setReload(value => value + 1) }
  return { ...state, change, selectVariant, reset, retry }
}
