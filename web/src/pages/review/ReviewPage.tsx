import { useEffect, useState } from 'react'
import type { Plan, Room } from '../../../../schema/ts/roomcraft'
import { dimensions, euro, reviewIssue, reviewItems } from './review'
import './review.css'

type Props = { room: Room; plan?: Plan | null; onBack: () => void }

/** Screen and PDF use the same document. No plan is stored or uploaded here. */
export default function ReviewPage({ room, plan = null, onBack }: Props) {
  const [check, setCheck] = useState<{ room: Room; plan: Plan | null; issue: string } | null>(null)
  useEffect(() => {
    let active = true
    void reviewIssue(plan, room).catch(() => 'The plan could not be checked. Try again before exporting.').then(issue => {
      if (active) setCheck({ room, plan, issue })
    })
    return () => { active = false }
  }, [room, plan])
  // Hide old content immediately, including while a newer input is being checked.
  const issue = check && check.room === room && check.plan === plan ? check.issue : 'Checking the plan…'
  const ready = issue === '' && plan?.verification
  return <section className="review-page" aria-label="Room review" data-review-ready={ready ? 'true' : 'false'}>
    <div className="review-actions">
      <p>{ready ? 'Keep a copy of your room and shopping list.' : 'Review and PDF export unlock after a successful plan check.'}</p>
      <button className="primary" type="button" disabled={!ready} onClick={() => { if (ready) window.print() }}>Export PDF</button>
    </div>
    {!ready ? <div className="review-blocked" role="status"><h2>Your plan is not ready to export</h2><p>{issue}</p><button className="secondary" type="button" onClick={onBack}>Return to Furnish</button></div> : <>
      <p className="review-print-help">Choose Save as PDF in the print dialog. Your project stays in this session.</p>
      <ReviewDocument room={room} plan={plan} />
    </>}
  </section>
}

function ReviewDocument({ room, plan }: { room: Room; plan: Plan }) {
  const items = reviewItems(plan, room), verification = plan.verification!
  const width = Math.max(...room.outline.map(point => point.x_cm))
  const depth = Math.max(...room.outline.map(point => point.y_cm))
  const delivery = items.reduce((sum, item) => sum + item.delivery, 0)
  return <article className="review-document">
    <header className="review-document-head"><div><p className="review-brand">RoomCraft</p><h2>{room.name || 'Your room'}</h2><p>Verified against your entered measurements</p></div><p className="review-status">Checks passed</p></header>
    <section className="review-room" aria-labelledby="review-measurements">
      <div><h3 id="review-measurements">Your measured room</h3><dl>
        <div><dt>Bounding size</dt><dd>{width} × {depth} cm</dd></div>
        <div><dt>Ceiling height</dt><dd>{room.ceiling_height_cm} cm</dd></div>
        <div><dt>Room revision</dt><dd>{room.revision}</dd></div>
      </dl><p>Wall lengths, clockwise from the first corner:</p><ol>{room.outline.map((point, index) => {
        const next = room.outline[(index + 1) % room.outline.length]
        return <li key={index}>Wall {index + 1}: {Math.abs(next.x_cm - point.x_cm) + Math.abs(next.y_cm - point.y_cm)} cm</li>
      })}</ol></div>
      <figure><svg className="review-plan" viewBox={`-20 -20 ${width + 40} ${depth + 40}`} role="img" aria-label="Verified furniture footprints in the measured room">
        <polygon points={room.outline.map(point => `${point.x_cm},${point.y_cm}`).join(' ')} fill="#fffefd" stroke="#67482f" strokeWidth="3" />
        {(room.obstacles ?? []).map(item => <rect key={item.id} x={item.x_cm} y={item.y_cm} width={item.w_cm} height={item.d_cm} fill="#f5dcc8"><title>{item.label || item.kind}</title></rect>)}
        {items.map((item, index) => {
          const { x_cm, y_cm, rotation } = item.placement, turned = rotation === 90 || rotation === 270
          const w = turned ? item.d_cm : item.w_cm, d = turned ? item.w_cm : item.d_cm
          return <g key={item.id}><rect x={x_cm} y={y_cm} width={w} height={d} fill={item.owned ? '#ece8e1' : '#dcc7af'} stroke="#67482f"><title>{item.name}: {dimensions(item)}</title></rect><text x={x_cm + w / 2} y={y_cm + d / 2} textAnchor="middle" dominantBaseline="central" fontSize="12">{index + 1}</text></g>
        })}
      </svg><figcaption>Furniture footprints; numbers match the list. Use the centimetre values when measuring.</figcaption></figure>
    </section>
    <section aria-labelledby="review-furniture"><h3 id="review-furniture">Furniture and shopping list</h3><div className="review-table-scroll"><table>
      <thead><tr><th scope="col">Piece</th><th scope="col">Width × depth × height</th><th scope="col">Price</th><th scope="col">Delivery</th></tr></thead>
      <tbody>{items.map((item, index) => <tr key={item.id}><th scope="row">{index + 1}. {item.name}<small>{item.owned ? 'Already owned' : `Price checked: ${item.checked}`}</small><small>x {item.placement.x_cm}, y {item.placement.y_cm} cm · {item.placement.rotation}°</small></th><td>{dimensions(item)}</td><td>{euro(item.price)}</td><td>{euro(item.delivery)}</td></tr>)}</tbody>
    </table></div>{!items.length && <p>No furniture in this plan.</p>}</section>
    <dl className="review-totals"><div><dt>Furniture</dt><dd>{euro(verification.total_cents - delivery)}</dd></div><div><dt>Delivery (per item)</dt><dd>{euro(delivery)}</dd></div><div className="review-total"><dt>Total including delivery</dt><dd>{euro(verification.total_cents)}</dd></div><div><dt>Your budget</dt><dd>{euro(plan.budget_cents)}</dd></div></dl>
    <footer className="review-evidence"><p>Plan {plan.id} · Checked {verification.checked_at} · Checker {verification.checker_version}</p><p>Catalogue snapshot: {plan.catalogue_snapshot}</p><p>Verification: {verification.input_hash}</p><p>Prices are the recorded snapshot, not a live quote. No order has been placed.</p></footer>
  </article>
}
