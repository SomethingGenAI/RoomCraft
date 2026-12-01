import type { Pick } from '../picks/picks'
import { FurniturePalette } from '../plan/components/FurniturePalette'
import { customPiece, type FurniturePreset } from '../plan/model/furniture'
import type { RoomDraft } from '../plan/model/room'
import { isMockFurniture } from './mocks'
import './furnish.css'

/** Likes remain taste references until real catalogue products are verified. */
export function FurnishPanels({ picks, onAdd }: { picks: Pick[]; onAdd: (preset: FurniturePreset) => void }) {
  const liked = picks.filter(pick => pick.vote === 'like')
  return <aside className="plan-library" aria-label="Furnishing preferences">
    <div className="panel-head"><h2>Add furniture</h2></div>
    <div className="panel-body">
      <FurniturePalette mock onAdd={preset => onAdd(preset ?? customPiece)} />
      <p className="furnish-hint">Test pieces only · No product prices or fit verification.</p>
      <h3>Your picks</h3>
      <p className="furnish-hint">Style references from Picks. These examples are not shopping items.</p>
      {liked.length ? liked.map(({ product, variantId }) => <article className="furnish-pick" key={product.id}>
        <img src={product.image} alt="" /><div><h3>{product.name}</h3><p>{product.variants.find(variant => variant.id === variantId)?.name}</p></div>
      </article>) : <p>No picks liked yet. You can go back to Picks to choose a style.</p>}
      <section className="furnish-integration"><h3>Working with your draft</h3><p>Arrange your existing furniture in the 2D draft. Select a piece and turn on Measurements to inspect the space around it.</p><p>Furniture suggestions and chat edits are not connected yet. Fit, walkway and budget verification are pending.</p></section>
    </div>
  </aside>
}

export function FurnishCart({ items, onSelect }: { items: RoomDraft['owned_items']; onSelect: (id: string) => void }) {
  const mocks = items.filter(item => isMockFurniture(item.id))
  return <section className="furnish-cart" aria-label="Shopping cart">
    <h3>Shopping cart</h3>
    {mocks.length ? <>
      <p>Mock selection · No prices</p>
      {mocks.map(item => <button type="button" className="furnish-item" key={item.id} onClick={() => onSelect(item.id)}>
        {item.label}<span>Mock · Not a catalogue product</span>
      </button>)}
    </> : <p>No products added.</p>}
    <p>Product prices, delivery and budget checks will appear with a verified plan.</p>
  </section>
}
