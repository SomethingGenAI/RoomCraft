import { act, renderHook } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { useLocalCataloguePicks } from './useCataloguePicks'
import { useLocalFurnishing } from './useFurnishing'
import { catalogue, products } from './catalogue'
import { createRoom } from '../pages/plan/model/sample'
import { emptyWishes } from '../pages/ideas/wishes'

const wishes = () => ({ ...emptyWishes(), style: 'Scandinavian', budget: '1000' })
describe('local catalogue integration', () => {
  it('passes a family once and retains Like feedback after replacement', () => {
    const { result } = renderHook(() => useLocalCataloguePicks(wishes(), true))
    const [liked, passed] = result.current.picks
    act(() => result.current.change([{ ...liked, vote: 'like' }, { ...passed, vote: 'pass' }]))
    expect(result.current.picks[0].vote).toBe('like')
    expect(result.current.picks.some(pick => pick.product.name === passed.product.name)).toBe(false)
    expect(result.current.feedback).toEqual(expect.arrayContaining([expect.objectContaining({ product_id: liked.variantId, vote: 'like' })]))
  })
  it('changes an exact colour SKU and keeps its matching photograph', () => {
    const { result } = renderHook(() => useLocalCataloguePicks(wishes(), true))
    const options = products.filter(product => product.title.startsWith('EKENÄSET'))
    act(() => result.current.selectVariant(options[0].facts.product_id, options[1].facts.product_id))
    expect(options[0].compatible_variant_product_ids).toContain(options[1].facts.product_id)
    expect(options[0].image_url).not.toBe(options[1].image_url)
    act(() => result.current.reset())
    expect(result.current.feedback).toEqual([])
  })
  it('keeps manual placement and pins without fabricating verification', () => {
    const { result } = renderHook(() => useLocalFurnishing(createRoom(false), wishes(), catalogue, [], 0))
    const piece = { id: 'my_chair', product_id: products[0].facts.product_id, placement: { x_cm: 20, y_cm: 20, rotation: 0 as const } }
    act(() => result.current.draft([piece], [piece.id]))
    expect(result.current.pieces).toEqual([piece])
    expect(result.current.pins).toEqual([piece.id])
    expect(result.current.response).toBeNull()
    act(() => result.current.reset())
    expect(result.current.pieces).toEqual([])
    expect(result.current.pins).toEqual([])
  })
  it('does not auto-add passed products or raise a smaller budget', async () => {
    const product = products.find(product => product.facts.category === 'bed')!
    const { result } = renderHook(() => useLocalFurnishing(createRoom(false), { ...wishes(), budget: '1' }, catalogue,
      [{ product_id: product.facts.product_id, variant_id: product.facts.variant_id, vote: 'pass' }], 0, [product.facts.product_id]))
    await act(async () => { await result.current.generate() })
    expect(result.current.pieces).toEqual([])
    expect(result.current.response).toBeNull()
  })
})
