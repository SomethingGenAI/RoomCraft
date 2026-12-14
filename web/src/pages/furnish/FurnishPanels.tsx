import { useEffect, useRef, useState } from 'react'
import { priceCheckedLabel } from '../../api/priceDate'
import type { CatalogueProductView } from '../../../../schema/ts/roomcraft'
import { PlanIcon } from '../plan/components/PlanIcon'
import { setFurnitureDragImage } from '../plan/interaction/furnitureDragImage'
import type { CataloguePiece } from './cataloguePreview'
import { classroomPhotoCredit, compatibleVariants, euro, productDragType, type ProductChoice } from './products'
import './furnish.css'

type Props = {
  selected?: string; onSelect: (id: string) => void
  tab: 'suggestions' | 'plan'; onTab: (tab: 'suggestions' | 'plan') => void
  products: CatalogueProductView[]; pieces: CataloguePiece[]; loading?: boolean; error?: string; selectedVariantIds?: string[]; onColourChoice?: (fromId: string, toId: string) => void
  onAdd: (choice: ProductChoice) => number; onAsk: (choice: ProductChoice) => void
  pins: string[]; onPin?: (id: string) => void; onRotate: (id: string, direction: -1 | 1) => void
  onFinish: (id: string, productId: string) => void; onRemove: (id: string) => void
}

export function FurnishPanels({ selected, onSelect, tab, onTab, products: catalogue, pieces, loading, error, selectedVariantIds = [], onColourChoice, onAdd, onAsk, pins, onPin, onRotate, onFinish, onRemove }: Props) {
  const list = useRef<HTMLElement>(null)
  useEffect(() => {
    const container = list.current, active = container?.querySelector<HTMLElement>('[aria-current="true"]')
    if (!container || !active) return
    const bounds = container.getBoundingClientRect(), item = active.getBoundingClientRect()
    if (item.top < bounds.top) container.scrollTop += item.top - bounds.top
    else if (item.bottom > bounds.bottom) container.scrollTop += item.bottom - bounds.bottom
  }, [selected, tab])
  const [search, setSearch] = useState(''), [category, setCategory] = useState('All'), [store, setStore] = useState('All stores')
  const products = catalogue.filter(product => (category === 'All' || product.facts.category === category) &&
    (store === 'All stores' || product.retailer_id === store) &&
    [product.title, product.colour_label, product.retailer_id, product.facts.configuration_note].join(' ').toLowerCase().includes(search.toLowerCase().trim()))
  return <aside className="studio-products" aria-label="Furniture">
    <div className="panel-head"><h2>Furniture</h2></div>
    <div className="studio-tabs" role="group" aria-label="Furniture views">
      <button type="button" aria-pressed={tab === 'suggestions'} onClick={() => onTab('suggestions')}>Add to plan</button>
      <button type="button" aria-pressed={tab === 'plan'} onClick={() => onTab('plan')}>In plan <span>{pieces.length}</span></button>
    </div>
    {tab === 'suggestions' ? <>
      <div className="studio-filters">
        <input type="search" aria-label="Search furniture" placeholder="Find your next piece…" value={search} onChange={event => setSearch(event.target.value)} />
        <div className="studio-filter-row"><select aria-label="Furniture category" value={category} onChange={event => setCategory(event.target.value)}>
          {['All', ...new Set(catalogue.map(product => product.facts.category))].map(value => <option key={value}>{value}</option>)}
        </select><select aria-label="Store" value={store} onChange={event => setStore(event.target.value)}>
          {['All stores', ...new Set(catalogue.map(product => product.retailer_id))].map(value => <option key={value}>{value}</option>)}
        </select></div><p>{products.length} catalogue suggestions · fit and delivery checked after planning</p>
      </div>
      <div className="studio-product-list" aria-label="Furniture suggestions">
        {loading && !catalogue.length && <p role="status">Loading real furniture…</p>}
        {error && <p role="status">{error} {catalogue.length ? 'You can browse the loaded catalogue.' : ''}</p>}
        {products.map(product => <ProductCard key={product.facts.product_id + ':' + (selectedVariantIds.find(id => product.compatible_variant_product_ids.includes(id)) ?? '')} product={product} products={catalogue} selectedVariantId={selectedVariantIds.find(id => product.compatible_variant_product_ids.includes(id))} onColourChoice={onColourChoice} onAdd={choice => { const count = onAdd(choice); if (count) onTab('plan'); return count }} onAsk={onAsk} />)}
        {!loading && !products.length && <p className="studio-empty">No catalogue matches. Try another store or category.</p>}
      </div>
    </> : <section ref={list} className="studio-product-list studio-plan-list" aria-label="Furniture in plan">
      {!pieces.length && <p className="studio-empty">Your new furniture will appear here. Find a piece in Add to plan.</p>}
      {pieces.map(item => {
        const product = catalogue.find(product => product.facts.product_id === item.product_id)
        if (!product) return <article className="studio-plan-item" key={item.id}><strong>{item.product_id}</strong><p>Catalogue details unavailable. Generate again.</p></article>
        return <article className="studio-plan-item" key={item.id} tabIndex={0} aria-label={product.title} aria-current={selected === item.id ? 'true' : undefined}
          onClick={() => onSelect(item.id)} onKeyDown={event => { if (event.target === event.currentTarget && ['Enter', ' '].includes(event.key)) { event.preventDefault(); onSelect(item.id) } }}>
          <ProductImage product={product} small />
          <div><a href={product.facts.product_url} target="_blank" rel="noreferrer">{product.title}<span aria-hidden="true"> ↗</span></a>
            <p>{product.retailer_id} · {product.facts.width_cm} × {product.facts.depth_cm} cm</p>
            <p className="studio-price"><strong>{euro(product.facts.merchandise_cents)}</strong> <small>Complete product · delivery checked with plan</small></p>
            <small>{priceCheckedLabel(product.price_checked_at)}</small>
            <FinishPicker product={product} products={catalogue} name={item.id} value={item.product_id} onChange={productId => onFinish(item.id, productId)} />
          </div>
          <div className="studio-plan-actions"><div className="studio-rotation" role="group" aria-label={'Rotation for ' + product.title}>
            <button type="button" aria-label={'Rotate ' + product.title + ' left'} onClick={() => onRotate(item.id, -1)}><PlanIcon name="rotateLeft" /></button>
            <output aria-label={'Rotation of ' + product.title}>{item.placement?.rotation ?? 0}°</output>
            <button type="button" aria-label={'Rotate ' + product.title + ' right'} onClick={() => onRotate(item.id, 1)}><PlanIcon name="rotateRight" /></button>
          </div><button type="button" aria-pressed={pins.includes(item.id)} onClick={() => onPin?.(item.id)}>{pins.includes(item.id) ? 'Allow moving' : 'Keep in place'}</button><button type="button" aria-label={'Remove ' + product.title + ' from plan'} onClick={() => onRemove(item.id)}><PlanIcon name="trash" /></button></div>
        </article>
      })}
    </section>}
  </aside>
}

export function FinishPicker({ product, products, name, value, onChange }: { product: CatalogueProductView; products: CatalogueProductView[]; name: string; value: string; onChange: (productId: string) => void }) {
  const variants = compatibleVariants(product, products)
  return <div className="studio-finishes" role="group" aria-label={'Colour for ' + name}>
    {variants.map(variant => <label key={variant.facts.product_id} title={variant.colour_label ?? 'Original'}>
      <input type="radio" name={'finish-' + name} aria-label={variant.colour_label ?? 'Original'} checked={value === variant.facts.product_id} onChange={() => onChange(variant.facts.product_id)} />
      <span />
    </label>)}<small>{variants.find(variant => variant.facts.product_id === value)?.colour_label ?? 'Original'}</small>
  </div>
}

function ProductImage({ product, small = false }: { product: CatalogueProductView; small?: boolean }) {
  const [failedUrl, setFailedUrl] = useState<string | null>(null)
  return product.image_url && product.image_url !== failedUrl ? <img src={product.image_url} alt={product.image_alt} title={classroomPhotoCredit(product) ?? undefined} draggable={false} referrerPolicy="no-referrer" onError={() => setFailedUrl(product.image_url)} /> :
    <div role="img" aria-label={'Photo unavailable for ' + product.title} style={{ width: small ? 65 : 96, height: small ? 78 : 120, fontSize: 10 }}>Photo unavailable</div>
}

function ProductCard({ product, products, selectedVariantId, onColourChoice, onAdd, onAsk }: { product: CatalogueProductView; products: CatalogueProductView[]; selectedVariantId?: string; onColourChoice?: Props['onColourChoice']; onAdd: Props['onAdd']; onAsk: Props['onAsk'] }) {
  const [variantId, setVariantId] = useState(selectedVariantId ?? product.facts.product_id)
  const exact = compatibleVariants(product, products).find(option => option.facts.product_id === variantId) ?? product
  const choice = { product: exact }
  return <article className="studio-product" aria-label={exact.title} draggable onDragStart={event => {
    event.dataTransfer.setData(productDragType, JSON.stringify({ productId: exact.facts.product_id })); event.dataTransfer.effectAllowed = 'copy'
    setFurnitureDragImage(event.dataTransfer, { name: exact.facts.category, width: exact.facts.width_cm, depth: exact.facts.depth_cm, height: exact.facts.height_cm }, event.currentTarget)
  }}><ProductImage product={exact} />
    <div className="studio-product-copy"><a href={exact.facts.product_url} target="_blank" rel="noreferrer">{exact.title} <span aria-hidden="true">↗</span></a>
      <p>{exact.facts.configuration_note ?? exact.colour_label}</p>{classroomPhotoCredit(exact) && <small className="photo-credit">{classroomPhotoCredit(exact)}</small>}<small>{exact.retailer_id} · {exact.facts.width_cm} × {exact.facts.depth_cm} cm · {euro(exact.facts.merchandise_cents)}</small>
      <small>{priceCheckedLabel(exact.price_checked_at)}</small>
      <FinishPicker product={product} products={products} name={product.facts.product_id} value={exact.facts.product_id} onChange={id => { onColourChoice?.(exact.facts.product_id, id); setVariantId(id) }} />
      <div className="studio-product-actions"><button type="button" onClick={() => onAsk(choice)}>Ask</button><button type="button" onClick={() => onAdd(choice)}><PlanIcon name="plus" />Add to plan</button></div>
    </div></article>
}
