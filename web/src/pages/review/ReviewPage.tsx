import { useEffect, useState } from 'react'
import type { Plan } from '../../../../schema/ts/roomcraft'
import type { RoomDraft } from '../plan/model/room'
import type { MockFurniture } from '../furnish/mocks'
import { RoomPhotos } from '../furnish/RoomPhotos'
import { dimensions, euro, reviewIssue, reviewItems } from './review'
import { draftItems, floorArea } from './preview'
import { ReviewPlan } from './ReviewPlan'
import './review.css'

type Props = {
  room: RoomDraft; plan?: Plan | null; onBack: () => void
  mocks?: MockFurniture; photos?: File[]; budgetCents?: number
  onBudgetChange?: (cents: number) => void
}
const Ai = () => <small className="review-ai">(AI)</small>
const concepts = [
  ['A dedicated place to focus', 'A defined study area brings a little more focus to your daily routine.'],
  ['A corner to slow down', 'Soft textures and warm wood create a welcoming place to unwind.'],
  ['More space, less clutter', 'Thoughtful storage helps make room for the things you love.'],
]

/** A requested mock preview can be exported, but never becomes a verified plan. */
export default function ReviewPage({ room, plan = null, mocks, photos = [], budgetCents = 45000, onBudgetChange, onBack }: Props) {
  const [check, setCheck] = useState<{ room: RoomDraft; plan: Plan | null; issue: string } | null>(null)
  const [view, setView] = useState('2D')
  useEffect(() => {
    let active = true
    void reviewIssue(plan, room).catch(() => 'The plan could not be checked. Try again before exporting.').then(issue => {
      if (active) setCheck({ room, plan, issue })
    })
    return () => { active = false }
  }, [room, plan])
  const issue = check && check.room === room && check.plan === plan ? check.issue : 'Checking the plan…'
  const draft = !plan && mocks !== undefined
  const printable = draft || issue === ''
  const rows = draft ? draftItems(room, mocks.items) : printable && plan ? reviewItems(plan, room) : []
  const added = rows.filter(item => !item.owned)
  const subtotal = added.reduce((sum, item) => sum + item.price, 0)
  const delivery = added.reduce((sum, item) => sum + item.delivery, 0)
  const total = plan?.verification?.total_cents ?? subtotal + delivery
  const budget = plan?.budget_cents ?? budgetCents
  const remaining = budget - total
  const percent = budget > 0 ? Math.round(total / budget * 100) : null
  const width = Math.max(...room.outline.map(point => point.x_cm))
  const depth = Math.max(...room.outline.map(point => point.y_cm))
  return <section className="review-page" aria-label="Room review" data-review-printable={printable}>
    <div className="review-actions">
      <button className="secondary" type="button" onClick={onBack}>Back to Furnish</button>
      <button className="primary" type="button" disabled={!printable} onClick={() => { if (printable) window.print() }}>Export PDF</button>
    </div>
    {!printable ? <div className="review-blocked" role="status"><h2>Your plan is not ready to export</h2><p>{issue}</p><button className="secondary" type="button" onClick={onBack}>Return to Furnish</button></div> : <article className="review-document">
      <header className="review-report-head"><strong>RoomCraft</strong><h2>{room.name || 'My room'}</h2><p>Your ideas, brought together in one plan.</p></header>
      <aside className="review-order-note"><strong>Before you order</strong><p>Confirm dimensions, current prices, availability and delivery with the retailer. {draft ? 'Design preview: prices are sample estimates; fit and clearance have not been verified.' : 'Verified against your entered measurements. Prices include the recorded delivery estimate.'}</p>{added.some(item => item.unpriced) && <p>Some pieces are not priced; totals include priced pieces only.</p>}</aside>
      <section className="review-overview" aria-label="Room summary">
        <div className="review-story"><div><p className="review-kicker">Your room concept <Ai /></p><h2>A calmer space for everyday life. <Ai /></h2><p>A comfortable place to work, a corner to unwind, and a little more room for the things you love. Warm wood, soft neutrals and an open feel bring your ideas together. <Ai /></p>
          <div className="review-style"><span className="review-palette" aria-hidden="true">{['#d8b992', '#e8dfd3', '#f8f6f1', '#77756f'].map(color => <i key={color} style={{ background: color }} />)}</span><span>Scandinavian · Warm wood · Soft neutrals <Ai /></span></div>
        </div><div className={`review-budget${remaining < 0 ? ' over-budget' : ''}`}>
          <p>Estimated total incl. delivery</p><div className="review-budget-main"><strong>{euro(total)}</strong><span>of {onBudgetChange && draft ? <><label className="review-budget-editor"><span className="sr-only">Budget in euros</span>€ <input aria-label="Budget in euros" type="number" min="0" max="100000" step="0.01" value={budget / 100} onChange={event => {
            const value = event.currentTarget.valueAsNumber
            if (Number.isFinite(value) && value >= 0 && value <= 100000) onBudgetChange(Math.round(value * 100))
          }} /></label><span className="review-budget-print">{euro(budget)}</span></> : euro(budget)} budget</span></div>
          <div className="review-budget-track" role="meter" aria-label="Budget used" aria-valuemin={0} aria-valuemax={Math.max(budget, total, 1)} aria-valuenow={total} aria-valuetext={percent === null ? 'No budget set' : `${percent}% of budget`}><span style={{ width: `${budget > 0 ? Math.min(100, total / budget * 100) : total ? 100 : 0}%` }} /></div>
          <div className="review-budget-bottom"><span>{percent === null ? 'No budget set' : `${percent}% of budget`}</span><strong>{euro(Math.abs(remaining))} {remaining < 0 ? 'over budget' : 'remaining'}</strong></div>
        </div></div>
        <div className="review-stats"><div><strong>{floorArea(room).toFixed(2)} m²</strong><span>Floor area</span></div><div><strong>{added.length}</strong><span>New furniture pieces</span></div><div><strong>Scandinavian</strong><span>Room style</span></div></div>
      </section>
      <div className="review-grid"><section className="review-panel" aria-label="Your final room plan">
        <header className="review-panel-head"><h2>Your final room plan</h2><div className="review-view-tabs" role="group" aria-label="Room views">{['2D', 'Photos', '3D'].map(tab => <button key={tab} type="button" aria-pressed={view === tab} onClick={() => setView(tab)}>{tab}</button>)}</div></header>
        <div className="review-plan-area"><div className={`review-floorplan${view !== '2D' ? ' review-view-hidden' : ''}`}><ReviewPlan room={room} rows={rows} /></div>
          {view === 'Photos' && <div className="review-other-view"><RoomPhotos files={photos} /></div>}
          {view === '3D' && <p className="review-other-view review-3d" role="status">Your 3D view will appear here.</p>}
        </div><div className="review-plan-key"><span><i>1</i> New furniture</span><span>Numbers match the shopping list</span></div>
      </section><section className="review-panel"><header className="review-panel-head"><h2>From ideas to your room <Ai /></h2></header><div className="review-outcomes"><p>Here is how your room concept comes together. <Ai /></p>{concepts.map(([title, text], index) => <div className="review-outcome" key={title}><span>{String(index + 1).padStart(2, '0')}</span><div><h3>{title} <Ai /></h3><p>{text} <Ai /></p></div></div>)}
        <dl className="review-room-facts"><div><dt>Room dimensions</dt><dd>{width} × {depth} cm</dd></div><div><dt>Ceiling height</dt><dd>{room.ceiling_height_cm} cm</dd></div></dl>
      </div></section></div>
      <section className="review-panel review-shopping"><header className="review-panel-head"><h2>Your shopping list</h2><span>{added.length} new {added.length === 1 ? 'piece' : 'pieces'} to buy</span></header>
        <div className="review-table-scroll"><table><thead><tr><th scope="col">Furniture</th><th scope="col">Retailer</th><th scope="col">Width × depth × height</th><th scope="col" className="review-price">Price</th></tr></thead><tbody>
          {added.map((item, index) => <tr key={item.id}><th scope="row"><div className="review-product"><span>{String(index + 1).padStart(2, '0')}</span>{item.image && <img src={item.image} alt="" />}<div><strong>{item.name}</strong>{item.description && <small>{item.description}</small>}{!draft && <small>x {item.placement.x_cm}, y {item.placement.y_cm} cm · {item.placement.rotation}°</small>}</div></div></th><td>{item.store || '—'}{item.url && <a href={item.url} target="_blank" rel="noreferrer">View product ↗</a>}</td><td>{dimensions(item)}</td><td className="review-price">{item.unpriced ? 'Not priced' : euro(item.price)}</td></tr>)}
        </tbody></table></div>{!added.length && <p className="review-empty">No new furniture yet. Add pieces in Furnish to build your shopping list.</p>}
        <dl className="review-totals"><div><dt>Furniture subtotal</dt><dd>{euro(subtotal)}</dd></div><div><dt>Estimated delivery</dt><dd>{euro(delivery)}</dd></div><div className="review-total"><dt>Estimated total</dt><dd>{euro(total)}</dd></div></dl>
      </section>
    </article>}
  </section>
}
