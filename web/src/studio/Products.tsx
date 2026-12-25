import { canShop } from './shopping'
import { useState } from 'react'
import type { CatalogueProductView as Product, PlanResponse } from '../../../schema/ts/roomcraft'
import { classroomPhotoCredit, compatibleVariants, euro } from '../pages/furnish/products'
import { PlanIcon } from '../pages/plan/components/PlanIcon'

function Photo({product}:{product:Product}) {
  const [failed,setFailed]=useState('')
  const url=product.image_url
  return url && failed!==url ? <img src={url} alt={product.image_alt} loading="lazy"
    referrerPolicy="no-referrer" onError={()=>setFailed(url)}/> : <PlanIcon name="furniture"/>
}

export function ProductRow({product,choose,pinned=false}:{product:Product;choose:()=>void;pinned?:boolean}){
  const f=product.facts
  return <button className="rc-product" onClick={choose}>
    <span className="rc-thumb"><Photo product={product}/></span>
    <span><b>{product.title}</b><small>{f.width_cm} × {f.depth_cm} cm{pinned?' · Pinned':''}</small></span>
    <strong>{euro(f.merchandise_cents)}</strong>
  </button>
}

export function Browse({products,choose,replace}:{products:Product[];choose:(p:Product)=>void;replace?:Product}){
  const [term,setTerm]=useState('')
  const [limit,setLimit]=useState(20)
  const [category,setCategory]=useState(replace?.facts.category??'')
  const results=products.filter(p=>(!category||p.facts.category===category)&&p!==replace&&
    [p.title,p.colour_label,p.facts.category].join(' ').toLowerCase().includes(term.toLowerCase()))
  if(replace)results.sort((a,b)=>a.facts.merchandise_cents-b.facts.merchandise_cents)
  return <>
    <h3>{replace?'Replace '+replace.title:'Browse furniture'}</h3>
    <input type="search" aria-label="Search furniture" placeholder="Search by name or finish" value={term} onChange={e=>setTerm(e.target.value)}/>
    {!replace&&<select aria-label="Furniture type" value={category} onChange={e=>setCategory(e.target.value)}>
      <option value="">All furniture</option>
      {[...new Set(products.map(p=>p.facts.category))].sort().map(c=><option key={c} value={c}>{c.replaceAll('_',' ')}</option>)}
    </select>}
    <p>{results.length} {results.length===1?'option':'options'} · Prices before delivery</p>
    {results.slice(0,limit).map(q=><ProductRow key={q.facts.product_id} product={q} choose={()=>choose(q)}/>)}
    {results.length>limit&&<button onClick={()=>setLimit(limit+20)}>Show more</button>}
  </>
}

export function Compare({product,previous,products,choose,apply,back}:{
  product:Product;previous?:Product;products:Product[];choose:(p:Product)=>void;apply:()=>void;back:()=>void
}){
  const variants=compatibleVariants(product,products)
  const f=product.facts
  return <>
    <button onClick={back}><PlanIcon name="back"/>Back</button>
    <div className="rc-image"><Photo product={product}/></div>
    <small>{classroomPhotoCredit(product)}</small>
    <h2>{product.title}</h2>
    <p>{f.width_cm} × {f.depth_cm} × {f.height_cm} cm · {euro(f.merchandise_cents)}</p>
    {variants.length>1&&<label>Available finish<select value={f.product_id} onChange={e=>{
      const option=variants.find(p=>p.facts.product_id===e.target.value)
      if(option)choose(option)
    }}>{variants.map(p=><option key={p.facts.product_id} value={p.facts.product_id}>{p.colour_label||p.title}</option>)}</select></label>}
    {previous&&<p>Replaces {previous.title} · {previous.facts.width_cm} × {previous.facts.depth_cm} cm · {euro(previous.facts.merchandise_cents)}</p>}
    {previous&&f.merchandise_cents!==previous.facts.merchandise_cents&&<p>
      {euro(Math.abs(f.merchandise_cents-previous.facts.merchandise_cents))}
      {f.merchandise_cents<previous.facts.merchandise_cents?' less':' more'} before delivery
    </p>}
    <button className="rc-primary" disabled={previous===product} onClick={apply}>{previous?'Check replacement':'Add to room'}</button>
  </>
}

export function Shopping({response}:{response:PlanResponse}){
  if(!canShop(response))return null
  return <>
    <h2>Shopping list</h2>
    <p>Delivery to 80331 · Owned furniture excluded</p>
    <p>Checked for {response.verified_against?.name||'this room'} · Ceiling {response.verified_against?.ceiling_height_cm} cm</p>
    <details>
      <summary>Verified measurements</summary>
      {response.verified_against?.outline.map((point,index)=><p key={index}>Corner {index+1} · {point.x_cm}, {point.y_cm} cm</p>)}
      {response.verified_against?.openings?.map(o=><p key={o.id}>{o.kind} · Wall {o.wall+1}, {o.offset_cm} cm offset, {o.width_cm} cm wide</p>)}
      {response.verified_against?.obstacles?.map(o=><p key={o.id}>{o.label??o.kind} · {o.w_cm} × {o.d_cm} cm at {o.x_cm}, {o.y_cm} cm</p>)}
    </details>
    {response.shopping_list?.map((line,i)=><a key={i} href={line.product_url} target="_blank" rel="noopener noreferrer" className="rc-line">
      <span>{line.quantity} × {line.title} ↗<small>Price checked {line.price_checked_at??'date unavailable'}</small></span>
      <b>{euro(line.unit_price_cents*line.quantity)}</b>
    </a>)}
    <p>Delivery {euro(response.delivery_cents!)}</p>
    <h2>Total {euro(response.total_cents!)}</h2>
    <button className="rc-soft" onClick={()=>window.print()}>Print or save PDF</button>
  </>
}
