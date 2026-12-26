import type { PlanResponse } from '../../../schema/ts/roomcraft'
import { euro } from '../pages/furnish/products'
import { wallNames } from '../pages/plan/model/room'
import { canShop } from './shopping'
import type { estimateDelivery } from './delivery'

export function Review({ response, estimate }: {
  response: PlanResponse
  estimate: ReturnType<typeof estimateDelivery>
}) {
  const room = response.verified_against
  const total = response.total_cents
  const plan = response.plan
  if (!plan || !room || !canShop(response) || total == null) return null
  const width = Math.max(...room.outline.map(p => p.x_cm))
  const depth = Math.max(...room.outline.map(p => p.y_cm))
  const sides = ['left', 'top', 'right', 'bottom']
  const faces = ['bottom', 'left', 'top', 'right']
  const poses = new Map(plan.placements?.map(p => [p.item,p]))
  const hasMeasurements = [room.openings, room.obstacles, room.keep_free_zones, room.sloped_zones]
    .some(entries => entries?.length)

  return <section className="rc-receipt">
    <h2>Plan &amp; costs</h2>
    <p>{room.name || 'Room'} · {width} × {depth} cm · {room.ceiling_height_cm} cm high</p>
    <p>Fit and budget checked. Walking route unchecked.</p>
    {hasMeasurements && <details>
      <summary>Verified measurements</summary>
      {room.openings?.map(o => <p key={o.id}>
        <b>{o.kind === 'door' ? 'Door' : 'Window'}</b> · {wallNames[o.wall]}, {o.offset_cm} cm from the {sides[o.wall]}
        <small>{o.width_cm} cm wide · {o.kind === 'window'
          ? `Sill ${o.sill_height_cm} cm high`
          : `Opens ${o.swing}`}</small>
      </p>)}
      {[...room.obstacles ?? [], ...room.keep_free_zones ?? []].map(o =>
        <p key={o.id}><b>{o.label || 'Reserved area'}</b> · {o.w_cm} × {o.d_cm} cm
          <small>{o.x_cm} cm from left · {o.y_cm} cm from top</small>
        </p>)}
      {room.sloped_zones?.map(z =>
        <p key={z.id}><b>Slope</b> · {wallNames[z.wall]}
          <small>{z.low_height_cm} cm high at wall · {z.full_height_at_cm} cm to full height</small>
        </p>)}
    </details>}
    <details className="rc-positions">
      <summary>Furniture positions ({plan.items.length})</summary>
      <p>Measure from the inside of each wall to the nearest edge of the piece.</p>
      {plan.items.map(item => {
        const pose = poses.get(item.id)!
        const owned = item.source === 'owned' ? room.owned_items!.find(i => i.id === item.owned_item_id) : null
        const size = item.source === 'catalogue' ? item.snapshot : owned!
        const name = owned?.label ?? response.shopping_list!.find(line => line.item_id === item.id)!.title.split(' - ')[0]
        const sideways = pose.rotation % 180 !== 0
        const across = sideways ? size.d_cm : size.w_cm
        const down = sideways ? size.w_cm : size.d_cm
        return <p key={item.id}>
          <b>{name}</b> · {owned ? 'Already owned' : 'New'}
          <small>{size.w_cm} × {size.d_cm} × {size.height_cm} cm (W × D × H)</small>
          <small>{pose.x_cm} cm from left · {pose.y_cm} cm from top</small>
          <small>Front faces {faces[pose.rotation / 90]} wall{sideways && ` · ${across} × ${down} cm on plan`}</small>
        </p>
      })}
    </details>
    <h3>Products</h3>
    <p>{response.shopping_list?.length ? 'Open a product to check its current price. Your own furniture is excluded.' :
      'This plan uses your own furniture. No purchases are needed.'}</p>
    {response.shopping_list?.map((line, i) =>
      <a key={i} href={line.product_url} target="_blank" rel="noopener noreferrer" className="rc-line">
        <span>{line.quantity} × {line.title} ↗
          <small>{line.price_checked_at ? 'Price checked ' + line.price_checked_at.slice(0, 10) : 'Price date unavailable'}</small>
        </span>
        <b>{euro(line.unit_price_cents * line.quantity)}</b>
      </a>)}
    <dl className="rc-checked-total">
      <div><dt>Furniture total</dt><dd>{euro(total)}</dd></div>
    </dl>
    {estimate ? <>
      <h3>Estimated delivery</h3>
      <dl>
        {estimate.fees.map(fee => <div key={fee.name}>
          <dt><a href={fee.url} target="_blank" rel="noopener noreferrer">{fee.name} ↗</a></dt>
          <dd>{fee.from && 'from '}{euro(fee.cents)}</dd>
        </div>)}
        <div><dt>Est. with delivery</dt><dd>{estimate.from && 'from '}{euro(estimate.total)}</dd></div>
      </dl>
      <small>German freight rates. Check availability and the final delivery price at checkout.</small>
    </> : !!response.shopping_list?.length && <p>Delivery is extra. Check the price and availability with each store.</p>}
    <button className="rc-soft" onClick={() => window.print()}>Print or save PDF</button>
  </section>
}
