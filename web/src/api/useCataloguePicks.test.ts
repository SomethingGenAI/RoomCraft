/** Synthetic HTTP responses for state/identity checks; no retailer/model/UAT evidence. */
import { act, renderHook, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import type { CatalogueProductView, CatalogueView, StyleRecommendationsResponse } from '../../../schema/ts/roomcraft'
import { emptyWishes } from '../pages/ideas/wishes'
import { loadCatalogue, recommendFurniture } from './catalogue'
import { useCataloguePicks } from './useCataloguePicks'

vi.mock('./catalogue', () => ({ loadCatalogue: vi.fn(), recommendFurniture: vi.fn() }))
const snapshot = 'sha256:' + 'a'.repeat(64)

function product(id: string, colour: string, cents: number): CatalogueProductView {
  return { facts: { product_id: id, variant_id: 'sku-' + id, category: 'chair', merchandise_cents: cents,
    width_cm: 50, depth_cm: 50, height_cm: 85, product_url: 'https://example.test/' + id,
    source_attribute_tags: [], untrusted_retailer_text: id, configuration_note: null },
    title: id, retailer_id: 'synthetic', colour_label: colour, image_url: 'https://example.test/' + id + '.jpg',
    image_alt: id, photo_status: 'ready', compatible_variant_product_ids: [id], price_checked_at: '2026-12-03T00:00:00Z' }
}
const white = product('white_chair', 'White', 5000)
const grey = product('grey_chair', 'Grey', 7000)
white.compatible_variant_product_ids = grey.compatible_variant_product_ids = ['white_chair', 'grey_chair']
const desk = product('desk', 'Oak', 9900)
const lamp = product('lamp', 'Black', 2900)
const catalogue: CatalogueView = { catalogue_snapshot: snapshot, bundle_id: snapshot,
  products: [white, grey, desk, lamp], available_categories: ['chair'], excluded: {}, assessed_at: '2026-12-03T00:00:00Z' }

function ranked(products: CatalogueProductView[], revision = 1): StyleRecommendationsResponse {
  return { products: catalogue.products, ranking: { catalogue_snapshot: snapshot, media_snapshot: snapshot,
    request_hash: snapshot, preference_revision: revision, space: { provider: 'google', model: 'synthetic', model_revision: '1', dimensions: 2, recipe_id: 'synthetic' },
    status: products.length ? 'ready' : 'empty', hits: products.map(record => ({ facts: record.facts, cosine_similarity: 0.8, media: null,
      photo_status: record.photo_status, compatible_variant_product_ids: record.compatible_variant_product_ids, related_to_passed_family: false })) as StyleRecommendationsResponse['ranking']['hits'],
    excluded: {}, unsupported_categories: [], available_categories: ['chair'], fulfilment_mode: 'delivery', postal_code: '80331',
    pickup_store_id: null, bed_access_profile: 'catalogue_default', assessed_at: '2026-12-03T00:00:00Z', requires_plan_verification: true } }
}
const wishes = { ...emptyWishes(), style: 'Scandinavian', budget: '500' }

beforeEach(() => {
  vi.mocked(loadCatalogue).mockReset().mockResolvedValue(catalogue)
  vi.mocked(recommendFurniture).mockReset().mockImplementation(async request => ranked([white, desk], request.preference_revision))
})

describe('catalogue Picks state', () => {
  it('sends the submitted style/budget without client embeddings or numeric product facts', async () => {
    const { result } = renderHook(() => useCataloguePicks(wishes, true))
    await waitFor(() => expect(result.current.picks).toHaveLength(2))
    const request = vi.mocked(recommendFurniture).mock.calls[0][0]
    expect(request.style_text).toBe('Scandinavian')
    expect(request.budget_cents).toBe(50000)
    expect(request).not.toHaveProperty('query')
    expect(result.current.picks[0].product.variants.map(variant => variant.id)).toEqual(['white_chair', 'grey_chair'])
  })

  it('updates a liked colour to its exact SKU/image/price and removes the old hidden vote', async () => {
    const { result } = renderHook(() => useCataloguePicks(wishes, true))
    await waitFor(() => expect(result.current.picks).toHaveLength(2))
    act(() => result.current.change(result.current.picks.map((pick, index) => index ? pick : { ...pick, vote: 'like' })))
    act(() => result.current.change(result.current.picks.map((pick, index) => index ? pick : { ...pick, variantId: 'grey_chair' })))
    expect(result.current.feedback).toEqual([{ product_id: 'grey_chair', variant_id: 'sku-grey_chair', vote: 'like' }])
    expect(result.current.picks[0].product.image).toBe(grey.image_url)
    expect(result.current.picks[0].product.record?.facts.merchandise_cents).toBe(7000)
  })

  it('keeps the liked card while replacing the passed card through the API', async () => {
    vi.mocked(recommendFurniture).mockImplementationOnce(async request => ranked([white, desk], request.preference_revision))
      .mockImplementationOnce(async request => ranked([lamp], request.preference_revision))
    const { result } = renderHook(() => useCataloguePicks(wishes, true))
    await waitFor(() => expect(result.current.picks).toHaveLength(2))
    act(() => result.current.change(result.current.picks.map((pick, index) => index ? pick : { ...pick, vote: 'like' })))
    act(() => result.current.change(result.current.picks.map((pick, index) => index ? { ...pick, vote: 'pass' } : pick)))
    await waitFor(() => expect(result.current.picks[1].product.id).toBe('lamp'))
    expect(result.current.picks[0].vote).toBe('like')
    const request = vi.mocked(recommendFurniture).mock.calls[1][0]
    expect(request.exclude_product_ids).toContain('white_chair')
    expect(request.feedback).toContainEqual({ product_id: 'desk', variant_id: 'sku-desk', vote: 'pass' })
  })

  it('preserves choices through Back/Continue without asking again for the same brief', async () => {
    const { result, rerender } = renderHook(({ enabled }) => useCataloguePicks(wishes, enabled), { initialProps: { enabled: true } })
    await waitFor(() => expect(result.current.picks).toHaveLength(2))
    act(() => result.current.change(result.current.picks.map((pick, index) => index ? pick : { ...pick, vote: 'like' })))
    rerender({ enabled: false }); rerender({ enabled: true })
    expect(result.current.picks[0].vote).toBe('like')
    expect(recommendFurniture).toHaveBeenCalledTimes(1)
  })

  it('rejects a late response after reset and clears previous feedback', async () => {
    let finish!: (value: StyleRecommendationsResponse) => void
    vi.mocked(recommendFurniture).mockImplementationOnce(() => new Promise(resolve => { finish = resolve }))
      .mockImplementationOnce(async request => ranked([lamp, grey], request.preference_revision))
    const { result } = renderHook(() => useCataloguePicks(wishes, true))
    await waitFor(() => expect(recommendFurniture).toHaveBeenCalledTimes(1))
    act(() => result.current.reset())
    await waitFor(() => expect(result.current.picks[0]?.product.id).toBe('lamp'))
    await act(async () => finish(ranked([white, desk])))
    expect(result.current.picks[0].product.id).toBe('lamp')
    expect(result.current.feedback).toEqual([])
  })

  it('retains catalogue browsing on provider failure without inventing picks', async () => {
    vi.mocked(recommendFurniture).mockRejectedValue(new Error('Style recommendations unavailable'))
    const { result } = renderHook(() => useCataloguePicks(wishes, true))
    await waitFor(() => expect(result.current.error).toBeTruthy())
    expect(result.current.catalogue?.products).toHaveLength(4)
    expect(result.current.picks).toEqual([])
  })

  it.each(['snapshot', 'revision'])('rejects a ranking with the wrong %s identity', async field => {
    vi.mocked(recommendFurniture).mockImplementationOnce(async request => {
      const response = ranked([white, desk], request.preference_revision)
      if (field === 'snapshot') response.ranking.catalogue_snapshot = 'sha256:' + 'b'.repeat(64)
      else response.ranking.preference_revision += 1
      return response
    })
    const { result } = renderHook(() => useCataloguePicks(wishes, true))
    await waitFor(() => expect(result.current.loading).toBe(false))
    expect(result.current.picks).toEqual([])
    expect(result.current.error).toContain('response')
  })

  it('keeps choices when leaving during replacement and ignores the aborted result', async () => {
    let finish!: (value: StyleRecommendationsResponse) => void
    vi.mocked(recommendFurniture).mockImplementationOnce(async request => ranked([white, desk], request.preference_revision))
      .mockImplementationOnce(() => new Promise(resolve => { finish = resolve }))
    const { result, rerender } = renderHook(({ enabled }) => useCataloguePicks(wishes, enabled), { initialProps: { enabled: true } })
    await waitFor(() => expect(result.current.picks).toHaveLength(2))
    act(() => result.current.change(result.current.picks.map((pick, index) => index ? { ...pick, vote: 'pass' } : { ...pick, vote: 'like' })))
    await waitFor(() => expect(recommendFurniture).toHaveBeenCalledTimes(2))
    const version = vi.mocked(recommendFurniture).mock.calls[1][0].preference_revision
    rerender({ enabled: false })
    await act(async () => finish(ranked([lamp], version)))
    rerender({ enabled: true })
    expect(result.current.picks[0].vote).toBe('like')
    expect(result.current.picks[1].product.id).toBe('desk')
    expect(result.current.error).toContain('interrupted')
    expect(recommendFurniture).toHaveBeenCalledTimes(2)
  })

  it('browse replacement colours cannot repeat the other card or a passed SKU', async () => {
    vi.mocked(loadCatalogue).mockResolvedValue({ ...catalogue, products: [white, desk, grey, lamp] })
    const { result } = renderHook(() => useCataloguePicks({ ...wishes, style: '' }, true))
    await waitFor(() => expect(result.current.picks).toHaveLength(2))
    act(() => result.current.change(result.current.picks.map((pick, index) => index ? { ...pick, vote: 'pass' } : { ...pick, vote: 'like' })))
    await waitFor(() => expect(result.current.picks[1].product.id).toBe('grey_chair'))
    expect(result.current.picks[1].product.variants.map(variant => variant.id)).toEqual(['grey_chair'])
    expect(recommendFurniture).not.toHaveBeenCalled()
  })
})

it('Furnish colour swaps move the exact Like and cancel a pending ranking replacement', async () => {
  const { result } = renderHook(() => useCataloguePicks(wishes, true))
  await waitFor(() => expect(result.current.picks).toHaveLength(2))
  act(() => result.current.change(result.current.picks.map((pick, index) => index ? pick : { ...pick, vote: 'like' })))
  let resolve!: (response: StyleRecommendationsResponse) => void
  vi.mocked(recommendFurniture).mockImplementationOnce(async () => new Promise(done => { resolve = done }))
  act(() => result.current.change(result.current.picks.map((pick, index) => index ? { ...pick, vote: 'pass' } : pick)))
  expect(result.current.loading).toBe(true)
  act(() => result.current.selectVariant('white_chair', 'grey_chair'))
  expect(result.current.feedback).toContainEqual({ product_id: 'grey_chair', variant_id: 'sku-grey_chair', vote: 'like' })
  expect(result.current.feedback.some(vote => vote.product_id === 'white_chair')).toBe(false)
  expect(result.current.picks[0].variantId).toBe('grey_chair')
  expect(result.current.loading).toBe(false)
  await act(async () => { resolve(ranked([lamp], 3)) })
  expect(result.current.picks[0].variantId).toBe('grey_chair')
  expect(result.current.picks[1].product.id).toBe('desk')
})

it('keeps distinct card SKUs and Like feedback when an old colour list overlaps a replacement', async () => {
  vi.mocked(recommendFurniture).mockImplementationOnce(async request => ranked([white, desk], request.preference_revision))
    .mockImplementationOnce(async request => ranked([grey], request.preference_revision))
  const { result } = renderHook(() => useCataloguePicks(wishes, true))
  await waitFor(() => expect(result.current.picks).toHaveLength(2))
  act(() => result.current.change(result.current.picks.map((pick, index) => index ? pick : { ...pick, vote: 'like' })))
  act(() => result.current.change(result.current.picks.map((pick, index) => index ? { ...pick, vote: 'pass' } : pick)))
  await waitFor(() => expect(result.current.picks[1].variantId).toBe('grey_chair'))
  const feedback = result.current.feedback
  const revision = result.current.preferenceRevision
  act(() => result.current.change(result.current.picks.map((pick, index) => index ? pick : { ...pick, variantId: 'grey_chair' })))
  expect(result.current.picks.map(pick => pick.variantId)).toEqual(['white_chair', 'grey_chair'])
  expect(result.current.feedback).toEqual(feedback)
  expect(result.current.preferenceRevision).toBe(revision)
  act(() => result.current.selectVariant('white_chair', 'grey_chair'))
  expect(result.current.picks.map(pick => pick.variantId)).toEqual(['white_chair', 'grey_chair'])
  expect(result.current.feedback).toEqual(feedback)
})

it('Studio advances on both votes, skips sister finishes and refills with the exact feedback', async () => {
  vi.mocked(recommendFurniture).mockImplementation(async (request) =>
    ranked(request.feedback?.length ? [grey, lamp] : [white, grey, desk], request.preference_revision))
  const { result } = renderHook(() => useCataloguePicks(wishes, true, 'deck'))
  await waitFor(() => expect(result.current.picks.map(p => p.variantId)).toEqual(['white_chair', 'desk']))
  const [first, second] = result.current.picks
  act(() => result.current.change([{ ...first, variantId: 'grey_chair', vote: 'like' }, second]))
  expect(result.current.picks.map(p => p.variantId)).toEqual(['desk'])
  act(() => result.current.change([{ ...second, vote: 'pass' }]))
  await waitFor(() => expect(result.current.picks.map(p => p.variantId)).toEqual(['lamp']))
  expect(recommendFurniture).toHaveBeenCalledTimes(2)
  const refill = vi.mocked(recommendFurniture).mock.calls[1][0]
  expect(refill.feedback).toEqual([
    {product_id:'grey_chair',variant_id:'sku-grey_chair',vote:'like'},
    {product_id:'desk',variant_id:'sku-desk',vote:'pass'},
  ])
  expect(refill.exclude_product_ids?.sort()).toEqual(['desk', 'grey_chair', 'white_chair'])
})
