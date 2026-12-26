import { beforeEach, expect, test, vi } from 'vitest'
import type { CatalogueProductView, StyleRecommendationsResponse } from '../../../schema/ts/roomcraft'
import { catalogue, product, snapshot } from '../api/planning.fixtures'
import { recommendFurniture } from '../api/catalogue'
import { furnitureOnly } from '../api/fulfilment'
import { alternatives } from './alternatives'

vi.mock('../api/catalogue', () => ({ recommendFurniture: vi.fn() }))

const original = product('original', 'Black', 6000)
const first = product('first', 'Oak', 4500)
const second = product('second', 'Beech', 4400)
const costly = product('costly', 'Ash', 6100)
const wrongType = product('chair', 'Walnut', 1500)
wrongType.facts.category = 'chair'
const source = { ...catalogue, products: [original, first, second, costly, wrongType] }
const query = { source, current: original, style:'minimal', available:6200, feedback:[], revision:12,
  passed: [first], cheaper:true, signal: new AbortController().signal }
function response(records: CatalogueProductView[], revision = 12) {
  return { products: records, ranking: { ...furnitureOnly, catalogue_snapshot:snapshot, preference_revision: revision,
    hits: records.map(p => ({facts:p.facts, compatible_variant_product_ids:p.compatible_variant_product_ids})) }
  } as StyleRecommendationsResponse
}
beforeEach(() => vi.mocked(recommendFurniture).mockReset())

test('another suggestion scopes the pass to the current comparison and cannot override price or category', async () => {
  vi.mocked(recommendFurniture).mockResolvedValue(response(source.products))
  const feedback = [{ product_id:second.facts.product_id, variant_id:second.facts.variant_id, vote:'like' as const }]
  expect(await alternatives({...query,feedback})).toEqual([second])
  const request = vi.mocked(recommendFurniture).mock.calls[0][0]
  expect(request).toMatchObject(furnitureOnly)
  expect(request.categories).toEqual(['desk'])
  expect(request.budget_cents).toBe(5999)
  expect(request.style_text).toBe('desk minimal')
  expect(request.feedback).toEqual([...feedback, {product_id:'first',variant_id:'sku-first',vote:'pass'}])
  expect(feedback).toHaveLength(1)
  expect(request.exclude_product_ids).toEqual(['original','first'])
  expect(await alternatives({...query, available:4300})).toEqual([])
})

test('stale rankings and foreign finish IDs cannot supply a product for the room', async () => {
  vi.mocked(recommendFurniture).mockResolvedValueOnce(response([first], 11))
    .mockResolvedValueOnce(response([{...first,compatible_variant_product_ids:['second']}]))
  await expect(alternatives(query)).rejects.toThrow('out of date')
  expect(await alternatives(query)).toEqual([])
})

test('price and variant facts are resolved from the loaded snapshot', async () => {
  vi.mocked(recommendFurniture).mockResolvedValue(response([
    product('costly','Ash',1), {...second, facts:{...second.facts,variant_id:'other'}},
  ]))
  expect(await alternatives(query)).toEqual([])
})

test('a requested addition excludes products in the room and respects the money left', async () => {
  vi.mocked(recommendFurniture).mockResolvedValue(response(source.products))
  const picks = await alternatives({source,category:'desk',style:'Scandinavian',inRoom:['original','first'],
    available:4400,feedback:[],revision:12,signal:new AbortController().signal})
  expect(picks).toEqual([second])
  expect(vi.mocked(recommendFurniture).mock.lastCall?.[0]).toMatchObject({
    categories:['desk'],exclude_product_ids:['original','first'],budget_cents:4400,
  })
})
