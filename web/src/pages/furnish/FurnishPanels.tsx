import { useEffect, useRef, useState } from 'react'
import { PlanIcon } from '../plan/components/PlanIcon'
import type { RoomDraft } from '../plan/model/room'
import { isMockFurniture, type MockItem } from './mocks'
import { finishes, productDragType, studioProducts, type ProductChoice, type StudioProduct } from './products'
import './furnish.css'

type Props = {
  selected?: string; onSelect: (id: string) => void
  tab: 'suggestions' | 'plan'; onTab: (tab: 'suggestions' | 'plan') => void
  items: RoomDraft['owned_items']; onAdd: (choice: ProductChoice) => number
  onAsk: (choice: ProductChoice) => void
  pins: string[]; onPin?: (id: string) => void; onRotate: (id: string, direction: -1 | 1) => void
  onFinish: (id: string, finish: string) => void; onRemove: (id: string) => void
}

/** Product examples are deliberately separate from the production catalogue. */
export function FurnishPanels({ selected, onSelect, tab, onTab, items, onAdd, onAsk, pins, onPin, onRotate, onFinish, onRemove }: Props) {
  const list = useRef<HTMLElement>(null)
  useEffect(() => {
    const container = list.current
    const active = container?.querySelector<HTMLElement>('[aria-current="true"]')
    if (!container || !active) return
    const bounds = container.getBoundingClientRect(), item = active.getBoundingClientRect()
    if (item.top < bounds.top) container.scrollTop += item.top - bounds.top
    else if (item.bottom > bounds.bottom) container.scrollTop += item.bottom - bounds.bottom
  }, [selected, tab])
  const [search, setSearch] = useState('')
  const [category, setCategory] = useState('All')
  const [store, setStore] = useState('All stores')
  const added = items.filter(item => isMockFurniture(item.id)) as MockItem[]
  const products = studioProducts.filter(product => (category === 'All' || product.category === category) &&
    (store === 'All stores' || product.store === store) &&
    `${product.name} ${product.description} ${product.store}`.toLowerCase().includes(search.toLowerCase().trim()))
  return <aside className="studio-products" aria-label="Furniture">
    <div className="panel-head"><h2>Furniture</h2></div>
    <div className="studio-tabs" role="group" aria-label="Furniture views">
      <button type="button" aria-pressed={tab === 'suggestions'} onClick={() => onTab('suggestions')}>Add to plan</button>
      <button type="button" aria-pressed={tab === 'plan'} onClick={() => onTab('plan')}>In plan <span>{added.length}</span></button>
    </div>
    {tab === 'suggestions' ? <>
      <div className="studio-filters">
        <input type="search" aria-label="Search furniture" placeholder="Find your next piece…" value={search} onChange={event => setSearch(event.target.value)} />
        <div className="studio-filter-row"><select aria-label="Furniture category" value={category} onChange={event => setCategory(event.target.value)}>
          {['All', 'Desks', 'Storage', 'Seating', 'Beds'].map(value => <option key={value}>{value}</option>)}
        </select><select aria-label="Store" value={store} onChange={event => setStore(event.target.value)}>
          {['All stores', ...new Set(studioProducts.map(product => product.store))].map(value => <option key={value}>{value}</option>)}
        </select></div>
        <p>{products.length} ideas for your room</p>
      </div>
      <div className="studio-product-list" aria-label="Furniture suggestions">
        {products.map(product => <ProductCard key={product.id} product={product} onAdd={choice => { const count = onAdd(choice); if (count) onTab('plan'); return count }} onAsk={onAsk} />)}
        {!products.length && <p className="studio-empty">No matches. Try another store or category.</p>}
      </div>
    </> : <section ref={list} className="studio-product-list studio-plan-list" aria-label="Furniture in plan">
      {!added.length && <p className="studio-empty">Your new furniture will appear here. Find a piece in Add to plan.</p>}
      {added.map(item => {
        const product = studioProducts.find(product => product.id === item.product_id)
        return <article className="studio-plan-item" key={item.id} tabIndex={0} aria-label={item.label} aria-current={selected === item.id ? 'true' : undefined}
          onClick={() => onSelect(item.id)} onKeyDown={event => {
            if (event.target === event.currentTarget && ['Enter', ' '].includes(event.key)) {
              event.preventDefault(); onSelect(item.id)
            }
          }}>
          {product && <img src={product.image} alt="" />}
          <div>{product ? <a href={product.url} target="_blank" rel="noreferrer">{item.label}<span aria-hidden="true"> ↗</span></a> : <strong>{item.label}</strong>}
            <p>{product?.store ?? 'Mock furniture'} · {item.w_cm} × {item.d_cm} cm</p>
            {product && <p className="studio-price"><strong>{new Intl.NumberFormat('de-DE', { style: 'currency', currency: 'EUR' }).format(product.demoPriceCents / 100)}</strong> <small>Demo</small></p>}
            <FinishPicker name={item.id} value={item.finish ?? 'white'} onChange={finish => onFinish(item.id, finish)} />
          </div>
          <div className="studio-plan-actions"><div className="studio-rotation" role="group" aria-label={`Rotation for ${item.label}`}>
            <button type="button" aria-label={`Rotate ${item.label} left`} onClick={() => onRotate(item.id, -1)}><PlanIcon name="rotateLeft" /></button>
            <output aria-label={`Rotation of ${item.label}`}>{item.placement?.rotation ?? 0}°</output>
            <button type="button" aria-label={`Rotate ${item.label} right`} onClick={() => onRotate(item.id, 1)}><PlanIcon name="rotateRight" /></button>
          </div><button type="button" aria-pressed={pins.includes(item.id)} onClick={() => onPin?.(item.id)}>{pins.includes(item.id) ? 'Allow moving' : 'Keep in place'}</button><button type="button" aria-label={`Remove ${item.label} from plan`} onClick={() => onRemove(item.id)}><PlanIcon name="trash" /></button></div>
        </article>
      })}
    </section>}
  </aside>
}

export function FinishPicker({ name, value, onChange }: { name: string; value: string; onChange: (finish: string) => void }) {
  return <div className="studio-finishes" role="group" aria-label={`Finish preference for ${name}`}>
    {finishes.map(finish => <label key={finish.id} title={finish.name}>
      <input type="radio" name={`finish-${name}`} aria-label={finish.name} checked={value === finish.id} onChange={() => onChange(finish.id)} />
      <span style={{ backgroundColor: finish.color }} />
    </label>)}<small>{finishes.find(finish => finish.id === value)?.name}</small>
  </div>
}

function ProductCard({ product, onAdd, onAsk }: { product: StudioProduct; onAdd: Props['onAdd']; onAsk: Props['onAsk'] }) {
  const [finish, setFinish] = useState('white')
  const choice = { product, finish }
  return <article className="studio-product" aria-label={product.name} draggable onDragStart={event => {
    event.dataTransfer.setData(productDragType, JSON.stringify({ productId: product.id, finish }))
    event.dataTransfer.effectAllowed = 'copy'
  }}>
    <img src={product.image} alt={product.name} draggable={false} />
    <div className="studio-product-copy">
      <a href={product.url} target="_blank" rel="noreferrer">{product.name} <span aria-hidden="true">↗</span></a>
      <p>{product.description}</p><small>{product.store} · {product.preset.width} × {product.preset.depth} cm</small>
      <FinishPicker name={product.id} value={finish} onChange={setFinish} />
      <div className="studio-product-actions"><button type="button" onClick={() => onAsk(choice)}>Ask</button><button type="button" onClick={() => onAdd(choice)}><PlanIcon name="plus" />Add to plan</button></div>
    </div>
  </article>
}
