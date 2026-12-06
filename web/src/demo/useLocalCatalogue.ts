import { useState } from 'react'
import type { ProductFeedback } from '../../../schema/ts/roomcraft'
import type { WishesDraft } from '../pages/ideas/wishes'
import { cataloguePickProduct, type Pick } from '../pages/picks/picks'
import { localCatalogue, localProducts } from './localCatalogue'

const pickFor = (index: number): Pick => {
  const product = localProducts[index % localProducts.length]
  return { product: cataloguePickProduct(product, [product]), variantId: product.facts.product_id, vote: null }
}
const startingPicks = () => ['local_poang', 'local_trappedal-shelf'].map(id => pickFor(localProducts.findIndex(product => product.facts.product_id === id)))

export function useCataloguePicks(_wishes: WishesDraft, _enabled: boolean) {
  const [picks, setPicks] = useState<Pick[]>(startingPicks)
  const [cursor, setCursor] = useState(0)
  const [preferenceRevision, setRevision] = useState(0)
  const feedback: ProductFeedback[] = picks.filter(pick => pick.vote).map(pick => ({ product_id: pick.variantId, variant_id: pick.product.record!.facts.variant_id, vote: pick.vote! }))
  function change(next: Pick[]) {
    let index = cursor
    setPicks(next.map(pick => {
      if (pick.vote !== 'pass') return pick
      while (next.some(other => other.variantId === pickFor(index).variantId)) index++
      return pickFor(index++)
    }))
    setCursor(index); setRevision(value => value + 1)
  }
  function reset() { setPicks(startingPicks()); setCursor(0); setRevision(value => value + 1) }
  return { picks, catalogue: localCatalogue, feedback, preferenceRevision, loading: false, error: '', change, reset, retry: () => {}, selectVariant: (_from: string, _to: string) => {} }
}
