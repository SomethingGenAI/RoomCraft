import { useRef } from 'react'
import PlanPage from '../plan/PlanPage'
import type { RoomDraft } from '../plan/model/room'
import type { Pick } from '../picks/picks'
import type { CatalogueView } from '../../../../schema/ts/roomcraft'
import type { FurnishingController } from '../../api/useFurnishing'
import { matchesInput, previewRoom, type CataloguePiece, type CataloguePreviewItem } from './cataloguePreview'

type Props = {
  room: RoomDraft; onChange: (room: RoomDraft) => void; picks: Pick[]; photos: File[]
  catalogue: CatalogueView | null; controller: FurnishingController; onColourChoice: (fromId: string, toId: string) => void; loading: boolean; error: string
}

/** Explicit visual overlays are split out before updating measured room input. */
export default function FurnishPage({ room, onChange, picks, photos, catalogue, controller, onColourChoice, loading, error }: Props) {
  const deletedPins = useRef(new Set<string>())
  const products = catalogue?.products ?? []
  const preview = previewRoom({ ...room, owned_items: controller.ownedItems }, controller.pieces, products, controller.response?.plan, catalogue?.catalogue_snapshot)
  function save(next: RoomDraft) {
    const overlays = next.owned_items.filter((item): item is CataloguePreviewItem => 'product_id' in item)
    const pieces: CataloguePiece[] = overlays.map(item => ({ id: item.id, product_id: item.product_id,
      ...(item.placement ? { placement: item.placement } : {}), ...(item.manuallyAdded ? { manuallyAdded: true } : {}) }))
    for (const piece of pieces) {
      const previous = controller.pieces.find(item => item.id === piece.id)
      if (previous && previous.product_id !== piece.product_id) onColourChoice(previous.product_id, piece.product_id)
    }
    const owned = next.owned_items.filter(item => !('product_id' in item)).map(item => {
      const displayed = controller.ownedItems.find(furniture => furniture.id === item.id)
      const measured = room.owned_items.find(furniture => furniture.id === item.id)
      // Editing a catalogue piece must not feed solver-generated positions back into Plan.
      if (displayed && measured && matchesInput(item.placement, displayed.placement)) {
        return { ...item, placement: measured.placement }
      }
      return item
    })
    const measured = { ...next, revision: room.revision, owned_items: owned }
    if (JSON.stringify(measured) !== JSON.stringify(room)) onChange({ ...measured, revision: room.revision + 1 })
    for (const id of controller.pins) {
      if (!pieces.some(piece => piece.id === id)) deletedPins.current.add(id)
    }
    const pins = [...new Set([...controller.pins, ...deletedPins.current])].filter(id => pieces.some(piece => piece.id === id))
    controller.draft(pieces, pins)
  }
  return <PlanPage room={preview} onChange={save} picks={picks} photos={photos} pins={controller.pins} products={products} pieces={controller.pieces}
    loading={loading} catalogueError={error} pending={controller.pending} status={controller.message} statusDetails={controller.details} response={controller.response} onGenerate={controller.generate} onDraftPreview={controller.invalidate} onColourChoice={onColourChoice}
    onPin={id => { deletedPins.current.delete(id); controller.draft(controller.pieces, controller.pins.includes(id) ? controller.pins.filter(pin => pin !== id) : [...controller.pins, id]) }} />
}
