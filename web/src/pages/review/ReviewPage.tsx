import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import type { Plan } from '../../../../schema/ts/roomcraft'
import type { RoomDraft } from '../plan/model/room'
import type { MockFurniture } from '../furnish/mocks'
import { RoomPhotos } from '../furnish/RoomPhotos'
import { dimensions, euro, reviewIssue, reviewItems } from './review'
import { draftItems, floorArea } from './preview'
import { ReviewPlan } from './ReviewPlan'
import { PlanIcon } from '../plan/components/PlanIcon'
import { loadFurniture } from '../plan/drawing/furniture'
import { createReviewPdf } from './pdf'
import { concepts, conceptText, conceptTitle, styleTags, samplePriceNote } from './copy'
import './review.css'

type Props = {
  room: RoomDraft; plan?: Plan | null; onBack: () => void
  mocks?: MockFurniture; photos?: File[]; budgetCents?: number
  actionsContainer?: HTMLElement | null
}
const Demo = () => <small className="review-demo">(Demo)</small>
const views = [{ label: '2D', icon: 'floorplan' }, { label: '3D', icon: 'cube' }, { label: 'Photos', icon: 'photo' }] as const

/** A requested mock preview can be exported, but never becomes a verified plan. */
export default function ReviewPage({ room, plan = null, mocks, photos = [], budgetCents = 45000, actionsContainer, onBack }: Props) {
  const [check, setCheck] = useState<{ room: RoomDraft; plan: Plan | null; issue: string } | null>(null)
  const [view, setView] = useState('2D')
  const [exporting, setExporting] = useState(false)
  const [exportError, setExportError] = useState('')
  const page = useRef<HTMLElement>(null)
  const exportInputs = useRef('')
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
  useLayoutEffect(() => { exportInputs.current = JSON.stringify({ room, plan, mocks, budget }) }, [room, plan, mocks, budget])

  async function exportPdf() {
    if (!printable || exporting) return
    const snapshot = exportInputs.current
    setExporting(true); setExportError('')
    try {
      await loadFurniture()
      const canvas = page.current?.querySelector('canvas')
      if (!canvas) throw new Error('Room preview is missing')
      if (snapshot !== exportInputs.current) throw new Error('Inputs changed')
      const pdf = await createReviewPdf({ room, rows, total, budget, draft, planImage: canvas.toDataURL('image/png') })
      if (snapshot !== exportInputs.current) throw new Error('Inputs changed')
      pdf.save(`roomcraft-${(room.name || 'my-room').replace(/[^a-z0-9_-]+/gi, '-').toLowerCase()}.pdf`)
    } catch { setExportError('The PDF could not be downloaded. Please try again.') }
    finally { setExporting(false) }
  }
  const exportButton = <button className="primary review-download" type="button" disabled={!printable || exporting} onClick={exportPdf}>
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5" /></svg>{exporting ? 'Creating PDF…' : 'Export PDF'}
  </button>
  const backButton = <button className="secondary review-back" type="button" onClick={onBack}>Back to Room Planning</button>
  const topActions = <>{backButton}{exportButton}</>
  return <section ref={page} className="review-page" aria-label="Room review">
    {actionsContainer ? createPortal(topActions, actionsContainer) : <div className="review-actions">{topActions}</div>}
    {exportError && <p className="review-export-error" role="alert">{exportError}</p>}
    {!printable ? <div className="review-blocked" role="status"><h2>Your plan is not ready to export</h2><p>{issue}</p><button className="secondary" type="button" onClick={onBack}>Return to Furnish</button></div> : <article className="review-document">
      <section className="review-overview" aria-label="Room summary">
        <div className="review-story"><div><p className="review-kicker">Your room concept <Demo /></p><h2>{conceptTitle} <Demo /></h2><p>{conceptText} <Demo /></p>
          <div className="review-style"><span className="review-palette" aria-hidden="true">{['#d8b992', '#e8dfd3', '#f8f6f1', '#77756f'].map(color => <i key={color} style={{ background: color }} />)}</span><span>{styleTags} <Demo /></span></div>
        </div><div className={`review-budget${remaining < 0 ? ' over-budget' : ''}`}>
          <p>Estimated total incl. delivery</p>{draft && <p className="review-price-note">{samplePriceNote}</p>}<div className="review-budget-main"><strong>{euro(total)}</strong><span>of {euro(budget)} budget</span></div>
          <div className="review-budget-track" role="meter" aria-label="Budget used" aria-valuemin={0} aria-valuemax={Math.max(budget, total, 1)} aria-valuenow={total} aria-valuetext={percent === null ? 'No budget set' : `${percent}% of budget`}><span style={{ width: `${budget > 0 ? Math.min(100, total / budget * 100) : total ? 100 : 0}%` }} /></div>
          <div className="review-budget-bottom"><span>{percent === null ? 'No budget set' : `${percent}% of budget`}</span><strong>{euro(Math.abs(remaining))} {remaining < 0 ? 'over budget' : 'remaining'}</strong></div>
        </div></div>
        <div className="review-stats"><div><strong>{floorArea(room).toFixed(2)} m²</strong><span>Floor area</span></div><div><strong>{added.length}</strong><span>New furniture pieces</span></div><div><strong>Scandinavian <Demo /></strong><span>Room style</span></div></div>
      </section>
      <div className="review-grid"><section className="review-panel" aria-label="Your final room plan">
        <header className="review-panel-head"><h2>Your final room plan</h2><div className="review-view-tabs" role="group" aria-label="Room views">{views.map(({ label, icon }) => <button key={label} type="button" aria-pressed={view === label} onClick={() => setView(label)}><PlanIcon name={icon} />{label}</button>)}</div></header>
        <div className="review-plan-area"><div className={`review-floorplan${view !== '2D' ? ' review-view-hidden' : ''}`}><ReviewPlan room={room} rows={rows} /></div>
          {view === 'Photos' && <div className="review-other-view"><RoomPhotos files={photos} /></div>}
          {view === '3D' && <p className="review-other-view review-3d" role="status">Your 3D view will appear here.</p>}
        </div>
      </section><section className="review-panel"><header className="review-panel-head"><h2>From ideas to your room <Demo /></h2></header><div className="review-outcomes"><p>Here is how your room concept comes together. <Demo /></p>{concepts.map(([title, text], index) => <div className="review-outcome" key={title}><span>{String(index + 1).padStart(2, '0')}</span><div><h3>{title} <Demo /></h3><p>{text} <Demo /></p></div></div>)}
        <dl className="review-room-facts"><div><dt>Room dimensions</dt><dd>{width} × {depth} cm</dd></div><div><dt>Ceiling height</dt><dd>{room.ceiling_height_cm} cm</dd></div></dl>
      </div></section></div>
      <section className="review-panel review-shopping"><header className="review-panel-head"><h2>Your shopping list</h2></header>
        <div className="review-table-scroll"><table><thead><tr><th scope="col">Furniture</th><th scope="col">Seller</th><th scope="col">Width × depth × height</th><th scope="col" className="review-price">Price</th></tr></thead><tbody>
          {added.map((item, index) => <tr key={item.id}><th scope="row"><div className="review-product"><span>{String(index + 1).padStart(2, '0')}</span>{item.image && <img src={item.image} alt="" />}<div><strong>{item.name}</strong>{item.description && <small>{item.description}</small>}{!draft && <small>x {item.placement.x_cm}, y {item.placement.y_cm} cm · {item.placement.rotation}°</small>}</div></div></th><td>{item.store || '—'}{item.url && <a href={item.url} target="_blank" rel="noreferrer">View product ↗</a>}</td><td>{dimensions(item)}</td><td className="review-price">{item.unpriced ? 'Not priced' : euro(item.price)}</td></tr>)}
        </tbody></table></div>{!added.length && <p className="review-empty">No new furniture yet. Add pieces in Furnish to build your shopping list.</p>}
        <footer className="review-shopping-footer">
          <div className="review-pdf-summary"><span className="review-pdf-icon" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round"><path d="M14 3H5v18h14V8zM14 3v5h5M8 13h8m-8 4h5" /></svg></span><div><strong>Your room plan</strong><p>Layout &amp; shopping list · PDF</p>{exportButton}</div></div>
          <dl className="review-totals"><div><dt>Furniture subtotal</dt><dd>{euro(subtotal)}</dd></div><div><dt>Estimated delivery</dt><dd>{euro(delivery)}</dd></div><div className="review-total"><dt>Estimated total</dt><dd>{euro(total)}</dd></div></dl>
        </footer>
      </section>
      {added.some(item => item.unpriced) && <p className="review-empty">Some pieces are not priced; totals include priced pieces only.</p>}
    </article>}
  </section>
}
