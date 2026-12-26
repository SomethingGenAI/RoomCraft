import { sameSize } from './edits'
import { useState } from 'react'
import type { CatalogueProductView as Product } from '../../../schema/ts/roomcraft'
import { classroomPhotoCredit, compatibleVariants, euro } from '../pages/furnish/products'
import { PlanIcon } from '../pages/plan/components/PlanIcon'
import { Artwork } from './Artwork'

const storeName = (product: Product) => product.retailer_id.replace(/_de$/, '').toUpperCase()

function Photo({ product, detail }: { product: Product; detail?: 'product' | 'comparison' }) {
  const [failed, setFailed] = useState('')
  const url = product.image_url
  const { width_cm, depth_cm } = product.facts
  const photo = url && failed !== url && <img src={url} alt={product.image_alt} loading="lazy"
    referrerPolicy="no-referrer" onError={() => setFailed(url)}/>
  const drawing = <svg className="rc-illustration" viewBox={`0 0 ${width_cm} ${depth_cm}`} aria-hidden>
    <Artwork product={product}/>
  </svg>
  if (!detail) return photo || drawing
  const credit = photo && detail === 'product' && classroomPhotoCredit({
    ...product, retailer_id: storeName(product),
  })
  return <>
    <div className="rc-image">
      {photo}
      <span className="rc-plan-sample" title="Plan illustration with approximate colours">
        {drawing}
        <span>{photo ? 'Plan' : 'Plan illustration'}</span>
      </span>
    </div>
    {credit && <small>{credit}</small>}
    {!photo && <small>{detail === 'comparison' ? 'Photo unavailable' : 'Photo unavailable · Colours are approximate'}</small>}
  </>
}

// The retailer image is the colour sample. A guessed CSS colour can misrepresent
// wood grain, upholstery and products with different seat and frame finishes.
export function Finishes({ product, products, choose, locked = false }: {
  product: Product
  products: Product[]
  choose: (option: Product) => void
  locked?: boolean
}) {
  const variants = compatibleVariants(product, products)
  if (variants.length < 2) return null
  return <fieldset className="rc-finishes" disabled={locked}>
    <legend>Available finishes</legend>
    {variants.map(option => {
      const current = option.facts.product_id === product.facts.product_id
      const label = option.colour_label || option.title
      return <button key={option.facts.product_id} type="button" aria-pressed={current}
        disabled={current} onClick={() => choose(option)}>
        <span className="rc-thumb" aria-hidden="true"><Photo product={option}/></span>
        <span>{label}{current && <small>Selected</small>}</span>
        <span>{euro(option.facts.merchandise_cents)}</span>
      </button>
    })}
  </fieldset>
}

export function ProductDetails({ product }: {product: Product}) {
  const f = product.facts
  return <>
    <Photo product={product} detail="product"/>
    <h2>{product.title}</h2>
    <p>{f.width_cm} × {f.depth_cm} × {f.height_cm} cm · {euro(f.merchandise_cents)}</p>
  </>
}

export function ProductRow({product,choose,pinned=false}:{product:Product;choose:()=>void;pinned?:boolean}){
  const f=product.facts
  return <button className="rc-product" onClick={choose}>
    <span className="rc-thumb"><Photo product={product}/></span>
    <span><b>{product.title}</b><small>{storeName(product)} · {f.width_cm} × {f.depth_cm} cm{pinned?' · Pinned':''}</small></span>
    <strong>{euro(f.merchandise_cents)}</strong>
  </button>
}

function searchable(value: string) {
  return value.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase().trim()
}

function categoryName(name: string) {
  return name ? name.charAt(0).toUpperCase() + name.slice(1).replaceAll('_', ' ') : 'All furniture'
}

export function Browse({ products, choose, replace }: {
  products: Product[]
  choose: (p: Product) => void
  replace?: Product
}) {
  const [term, setTerm] = useState('')
  const [limit, setLimit] = useState(20)
  const [category, setCategory] = useState(replace?.facts.category ?? '')
  const categories = [...new Set(products.map(p => p.facts.category))].sort()
  const words = searchable(term).split(/\s+/)
  const results = products.filter(p => {
    if ((category && p.facts.category !== category) || p === replace) return false
    const name = searchable([storeName(p), p.title, p.colour_label, categoryName(p.facts.category)].join(' '))
    return words.every(word => name.includes(word))
  })
  if (replace) results.sort((a, b) => Number(sameSize(replace,b)) - Number(sameSize(replace,a)) ||
    a.facts.merchandise_cents - b.facts.merchandise_cents)
  return <>
    <h3>{replace ? 'Choose a replacement' : 'Browse furniture'}</h3>
    {replace && <p>Keep {replace.title} until you confirm a swap.</p>}
    <input type="search" aria-label="Search furniture" placeholder="Search name, store or finish"
      value={term} onChange={event => {
        setTerm(event.target.value)
        setLimit(20)
      }}/>
    {!replace && <details className="rc-categories">
      <summary>Type · {categoryName(category)}</summary>
      <div className="rc-pairs" role="group" aria-label="Furniture type">
        {['', ...categories].map(name =>
          <button key={name} aria-pressed={name === category} onClick={event => {
            const menu = event.currentTarget.closest('details')!
            menu.open = false
            menu.querySelector('summary')?.focus()
            setCategory(name)
            setLimit(20)
          }}>{categoryName(name)}</button>)}
      </div>
    </details>}
    <p aria-live="polite">{results.length} {results.length === 1 ? 'option' : 'options'} · Prices before delivery</p>
    {!results.length && term && <button className="rc-soft" onClick={() => setTerm('')}>No match. Clear search</button>}
    {results.slice(0, limit).map(q => <ProductRow key={q.facts.product_id} product={q} choose={() => choose(q)}/>)}
    {results.length > limit && <button className="rc-soft" onClick={() => setLimit(limit + 20)}>Show more</button>}
  </>
}

function CompareItem({ product, label }: { product: Product; label: string }) {
  const f = product.facts
  return <section>
    <h3>{label}</h3>
    <Photo product={product} detail="comparison"/>
    <b>{product.title}</b>
    <small>{f.width_cm} × {f.depth_cm} × {f.height_cm} cm</small>
    <strong>{euro(f.merchandise_cents)}</strong>
  </section>
}

export function Compare({ product, previous, products, choose, back, cancel, another }: {
  product: Product
  previous?: Product
  products: Product[]
  choose: (p: Product) => void
  back: () => void
  cancel: () => void
  another?: () => void
}) {
  const delta = product.facts.merchandise_cents - (previous?.facts.merchandise_cents ?? 0)
  return <>
    <button onClick={back}><PlanIcon name="back"/>{previous ? 'All replacements' : 'Back to catalogue'}</button>
    {previous ? <>
      <div className="rc-comparison">
        <CompareItem product={previous} label="In your room"/>
        <CompareItem product={product} label={another ? 'Style match' : 'Your choice'}/>
      </div>
      {!sameSize(previous,product) && <p className="rc-warning">Check the mattress size. These beds may need different mattresses.</p>}
      <p>{delta ? euro(Math.abs(delta)) + (delta < 0 ? ' less' : ' more') : 'Same price'} before delivery</p>
      {another && <button className="rc-soft rc-another" onClick={another}><PlanIcon name="spark"/>Pick another for me</button>}
      <button className="rc-keep" onClick={cancel}>Keep current piece</button>
    </> : <ProductDetails product={product}/>}
    <Finishes product={product} products={products} choose={option => {
      if (option.facts.product_id === previous?.facts.product_id) cancel()
      else choose(option)
    }}/>
  </>
}
