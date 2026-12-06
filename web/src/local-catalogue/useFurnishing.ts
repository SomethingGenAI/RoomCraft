import { useState } from 'react'
import type { CatalogueView, ProductFeedback } from '../../../schema/ts/roomcraft'
import { useFurnishing as useLiveFurnishing, type FurnishingController } from '../api/useFurnishing'
import { budgetCents, type WishesDraft } from '../pages/ideas/wishes'
import type { RoomDraft } from '../pages/plan/model/room'
import { addFurniture } from '../pages/plan/model/furniture'
import { roomIssue } from '../pages/plan/model/validation'
import { previewRoom, type CataloguePiece } from '../pages/furnish/cataloguePreview'
import { localCatalogueEnabled } from './catalogue'

/** Local furniture drafts never manufacture a verified response or call paid providers. */
export function useLocalFurnishing(room: RoomDraft | null, wishes: WishesDraft, catalogue: CatalogueView | null, feedback: ProductFeedback[], _revision: number, selectedIds: string[] = []): FurnishingController {
  const [pieces, setPieces] = useState<CataloguePiece[]>([])
  const [pins, setPins] = useState<string[]>([])
  const [message, setMessage] = useState('No furnishing plan has been verified.')
  function draft(next: CataloguePiece[], nextPins = pins) { setPieces(next); setPins(nextPins); setMessage('Unverified draft. Selection updated.') }
  function reset() { setPieces([]); setPins([]); setMessage('No furnishing plan has been verified.') }
  async function generate(text = '') {
    if (!room || !catalogue) return ''
    const budget = budgetCents(wishes.budget)
    if (!budget) return 'Enter a furniture budget greater than zero in Ideas.'
    const passed = new Set(feedback.filter(vote => vote.vote === 'pass').map(vote => vote.product_id))
    const query = text.toLowerCase()
    const matching = catalogue.products.filter(product => query && (query.includes(product.title.split(' - ')[0].toLowerCase()) || query.includes(product.facts.category)))
    const suggested = matching.length ? matching : catalogue.products.filter(product => selectedIds.includes(product.facts.product_id) || wishes.mustHave.some(category => product.facts.category === (category === 'shelf' ? 'shelving' : category === 'lamp' ? 'lighting' : category)))
    let next = [...pieces]
    let total = next.reduce((sum, item) => sum + (catalogue.products.find(product => product.facts.product_id === item.product_id)?.facts.merchandise_cents ?? 0), 0)
    for (const product of suggested) {
      if (passed.has(product.facts.product_id) || next.some(item => item.product_id === product.facts.product_id) || total + product.facts.merchandise_cents > budget) continue
      const view = previewRoom(room, next, catalogue.products)
      const added = addFurniture(view, { name: product.title, width: product.facts.width_cm, depth: product.facts.depth_cm, height: product.facts.height_cm }, undefined, 'catalogue_')
      if (roomIssue(added.room)) continue
      next = [...next, { id: added.id, product_id: product.facts.product_id, placement: added.room.owned_items.find(item => item.id === added.id)!.placement! }]
      total += product.facts.merchandise_cents
    }
    setPieces(next)
    const reply = next.length > pieces.length ? 'Added the selected furniture. Move or rotate any piece to try another arrangement.' : 'Use Add to plan to choose a piece, then move or rotate it in your room.'
    setMessage(reply); return reply
  }
  return { pieces, pins, message, response: null, pending: false, inputKey: '', draft, reset, generate, invalidate: () => setMessage('Unverified draft. Placement changed.') }
}
export const useFurnishing = localCatalogueEnabled ? useLocalFurnishing : useLiveFurnishing
