import { useState } from 'react'
import type { CatalogueView, ProductFeedback } from '../../../schema/ts/roomcraft'
import type { FurnishingController } from '../api/useFurnishing'
import type { WishesDraft } from '../pages/ideas/wishes'
import type { RoomDraft } from '../pages/plan/model/room'
import type { CataloguePiece } from '../pages/furnish/cataloguePreview'
import { addFurniture } from '../pages/plan/model/furniture'
import { roomIssue } from '../pages/plan/model/validation'
import { previewRoom } from '../pages/furnish/cataloguePreview'

/** Local draft interaction seam; never manufactures independent verification. */
export function useFurnishing(room: RoomDraft | null, _wishes: WishesDraft, catalogue: CatalogueView | null, _feedback: ProductFeedback[], _revision: number, selectedIds: string[] = []): FurnishingController {
  const [pieces, setPieces] = useState<CataloguePiece[]>([])
  const [pins, setPins] = useState<string[]>([])
  const [message, setMessage] = useState('Choose furniture to add to your room.')
  function draft(next: CataloguePiece[], nextPins = pins) { setPieces(next); setPins(nextPins); setMessage('Selection updated. No furnishing plan has been verified.') }
  function reset() { setPieces([]); setPins([]); setMessage('Choose furniture to add to your room.') }
  async function generate(text = '') {
    if (!room || !catalogue) return ''
    const query = text.toLowerCase()
    const matching = catalogue.products.filter(product => query.includes(product.title.split(' - ')[0].toLowerCase()) || query.includes(product.facts.category))
    const candidates = matching.length ? matching : catalogue.products.filter(product => selectedIds.includes(product.facts.product_id))
    let next = [...pieces]
    for (const product of candidates.slice(0, 2)) {
      const current = previewRoom(room, next, catalogue.products)
      const added = addFurniture(current, { name: product.title, width: product.facts.width_cm, depth: product.facts.depth_cm, height: product.facts.height_cm }, undefined, 'catalogue_')
      if (!roomIssue(added.room)) next = [...next, { id: added.id, product_id: product.facts.product_id, placement: added.room.owned_items.find(item => item.id === added.id)!.placement! }]
    }
    setPieces(next)
    const reply = next.length > pieces.length ? 'Added your selected furniture. You can move, rotate or change each piece in the room.' : 'Choose a piece from Furniture, then use Add to plan. You can move and rotate it in your room.'
    setMessage(reply); return reply
  }
  return { pieces, pins, response: null, pending: false, message, inputKey: '', draft, reset, generate, invalidate: () => setMessage('Placement changed. No furnishing plan has been verified.') }
}
