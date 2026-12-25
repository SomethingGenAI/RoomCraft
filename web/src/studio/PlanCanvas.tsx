import { useRef, useState, type PointerEvent } from 'react'
import { editableRects, moveItem, roomSize, type RoomDraft } from '../pages/plan/model/room'
import type { CatalogueProductView as Product } from '../../../schema/ts/roomcraft'
import { furnitureKind } from '../pages/plan/drawing/furniture'
import { PlanIcon } from '../pages/plan/components/PlanIcon'

type Props = {
  room: RoomDraft
  selected?: string
  pins: string[]
  busy: boolean
  select: (id: string) => void
  commit: (draft: RoomDraft, id: string) => void
  onDrag: (active: boolean) => void
  finishes: Map<string, Product | undefined>
}

function Artwork({ label, product }: { label: string; product?: Product }) {
  const symbol = furnitureKind(label)
  if (!product && symbol !== 'cabinet') {
    return <image width="100%" height="100%" preserveAspectRatio="none"
      href={`/furniture/${symbol.replaceAll(' ', '-')}.svg`}/>
  }
  const finish = product?.colour_label || ''
  const kind = product?.facts.category ?? 'cabinet'
  const timber = /black|charcoal/i.test(finish) ? '#433b35' : /dark gr[ae]y/i.test(finish) ? '#525253'
    : /dark|walnut/i.test(finish) ? '#825736'
    : /white/i.test(finish) ? '#f8f6f1' : /grey|gray/i.test(finish) ? '#918c84' : '#cda278'
  const textile = /beige|white/i.test(finish) ? '#e2d7c6' : /green/i.test(finish) ? '#778974'
    : /blue/i.test(finish) ? '#57728b' : /black|dark/i.test(finish) ? '#5d534d' : '#9a9791'
  const double = (product?.facts.width_cm ?? 0) >= 135
  return <svg width="100%" height="100%" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden>
    <rect width="100" height="100" fill="transparent"/>
    {kind === 'floor_lamp' ? <>
      <circle cx="50" cy="50" r="48" fill={timber}/>
      <circle cx="50" cy="50" r="42" fill="url(#pillow)"/>
      <circle cx="50" cy="50" r="12" fill="#fff9db"/>
    </> : ['chair','armchair','sofa'].includes(kind) ? <>
      <rect x="3" y="2" width="94" height="96" rx="22" fill={timber}/>
      <rect x="8" y="15" width="84" height="80" rx="16" fill={textile}/>
      <rect x="8" y="15" width="84" height="80" rx="16" fill="url(#sheen)"/>
      <rect x="12" y="20" width="76" height="70" rx="13" fill="none" stroke="#48312233" strokeDasharray="2 2"/>
      <path d="M7 15Q50 2 93 15" stroke="#ffffff70" fill="none" strokeWidth="3"/>
      {kind==='sofa'&&<path d="M50 17v78" stroke="#44332977"/>}
    </> : <>
      <rect x="1" y="1" width="98" height="98" rx="3" fill={timber} stroke="#57422d55"/>
      <rect x="1" y="1" width="98" height="98" rx="3" fill="url(#woodgrain)"/>
      {kind === 'bed' ? <>
        <rect x="4" y="5" width="92" height="91" rx="5" fill="#f3efe7"/>
        {(double?[7,52]:[14]).map(x => <rect key={x} x={x} y="7" width={double?41:72} height="16" rx="4" fill="url(#pillow)" stroke="#d6cdc2"/>)}
        <rect x="3" y="26" width="94" height="69" rx="3" fill="url(#quilt)"/>
        <path d="M5 31v61h90V31" stroke="#ffffff69" fill="none" strokeDasharray="1 1" strokeWidth=".45"/>
        <path d="M4 28h92" stroke="url(#pillow)" strokeWidth="6"/>
        <path d="M3 76h94" stroke="#e1cfb4" strokeWidth="15"/>
        <path d="M3 71h94M3 81h94" stroke="#af9270" strokeWidth=".7"/>
        <path d="M3 68h94v16H3z" fill="url(#sheen)"/>
      </> : kind==='desk' ? <>
        <rect x="32" y="24" width="34" height="52" rx="2" fill="#d2d0cb"/>
        <path d="M32 24h34M35 42h28M35 51h28" stroke="#4b4a47" strokeWidth="7"/>
        <rect x="45" y="60" width="9" height="12" fill="#aeadaa"/>
        <path d="m9 31 13-6 4 33-13 6z" fill="#a16447"/>
        <path d="m11 31 4 32" stroke="#fdf1dd"/>
        <circle cx="85" cy="27" r="10" fill="#d1c5aa"/>
        {[0,60,120].map(a=><ellipse key={a} cx="85" cy="27" rx="4" ry="15" fill={a===60?'#81995d':'#596f41'} transform={`rotate(${a} 85 27)`}/>)}
      </> : !kind.includes('table') && <>
        <path d="M4 89h92M50 89v9" stroke="#493a2e66" strokeWidth="2"/>
        <path d="M42 92h5m6 0h5" stroke="#564d41" strokeWidth="4"/>
      </>}
    </>}
  </svg>
}

/** Only preview a drag locally. Let the parent submit one change on release. */
export function PlanCanvas({ room, selected, pins, busy, select, commit, finishes, onDrag }: Props) {
  const [zoom, setZoom] = useState(1)
  const [measure, setMeasure] = useState(true)
  const [preview, setPreview] = useState<RoomDraft>()
  const drag = useRef<{ id: string; dx: number; dy: number; base: RoomDraft } | null>(null)
  const view = preview ?? room
  const [w,d] = roomSize(view)
  const rects = editableRects(view)
  const point = (e: PointerEvent<SVGSVGElement>) =>
    new DOMPoint(e.clientX, e.clientY).matrixTransform(e.currentTarget.getScreenCTM()!.inverse())
  function begin(e: PointerEvent<SVGSVGElement>) {
    if (busy || !e.isPrimary || e.button !== 0) return
    const id = (e.target as Element).closest('[data-id]')?.getAttribute('data-id') ?? ''
    select(id)
    const item = rects.find(a => a.id === id)
    if (!item || pins.includes(id)) return
    const p = point(e)
    drag.current = { id, dx: p.x-item.x_cm, dy: p.y-item.y_cm, base: room }
    e.currentTarget.setPointerCapture(e.pointerId)
  }
  function move(e: PointerEvent<SVGSVGElement>) {
    const start = drag.current
    if (!start) return
    const p = point(e)
    onDrag(true)
    setPreview(moveItem(start.base, start.id, Math.round(p.x-start.dx), Math.round(p.y-start.dy)))
  }
  function end(save: boolean) {
    if (save && preview && drag.current && !busy) commit(preview, drag.current.id)
    onDrag(false)
    drag.current = null
    setPreview(undefined)
  }
  function controls(id:string,label:string) {
    return {
      role:'button', tabIndex:0, 'aria-label':label,
      onKeyDown:(event: React.KeyboardEvent) => {
        if (busy) return
        if (event.key==='Enter'||event.key===' ') {
          event.preventDefault()
          select(id)
          return
        }
        const rect=rects.find(r=>r.id===id)
        if (!rect||pins.includes(id)) return
        const n=event.shiftKey?10:1
        const delta:Record<string,number[]>={ArrowLeft:[-n,0],ArrowRight:[n,0],ArrowUp:[0,-n],ArrowDown:[0,n]}
        const step=delta[event.key]
        if (!step) return
        event.preventDefault()
        commit(moveItem(room,id,rect.x_cm+step[0],rect.y_cm+step[1]),id)
      },
    }
  }
  const pad = 40
  return <>
    <div className="rc-zoom">
      <button title="Dimensions" aria-label="Dimensions" aria-pressed={measure} onClick={() => setMeasure(!measure)}><PlanIcon name="measure"/></button>
      <button aria-label="Zoom out" disabled={zoom <= .6} onClick={() => setZoom(zoom-.2)}>−</button>
      <button title="Fit room" onClick={() => setZoom(1)}>{Math.round(zoom*100)}%</button>
      <button aria-label="Zoom in" disabled={zoom >= 2} onClick={() => setZoom(zoom+.2)}>+</button>
    </div>
    <div className="rc-scroll">
      <svg className="rc-floor" aria-label="Room plan in centimetres" viewBox={`${-pad} ${-pad} ${w+pad*2} ${d+pad*2}`}
        style={{width: zoom*100+'%',height:zoom*100+'%',margin:'auto'}}
        onPointerDown={begin} onPointerMove={move} onPointerUp={() => end(true)} onPointerCancel={() => end(false)} onLostPointerCapture={() => end(false)}>
        <defs>
          <linearGradient id="sheen" x2="0" y2="1"><stop stopColor="#0002"/><stop offset=".25" stopColor="#fff3"/><stop offset="1" stopColor="#0002"/></linearGradient>
          <pattern id="woodgrain" width="100" height="13" patternUnits="userSpaceOnUse">
            <path d="M0 1q30 4 55 0T100 1M0 9h100" stroke="#402a171f" fill="none"/>
            <path d="M0 5h100" stroke="#ffffff17"/>
          </pattern>
          <linearGradient id="oak" x2="0" y2="1"><stop stopColor="#f4e5d1"/><stop offset="1" stopColor="#e9d4b8"/></linearGradient>
          <linearGradient id="pillow" x2="0" y2="1"><stop stopColor="#fff"/><stop offset="1" stopColor="#ddd8cf"/></linearGradient>
          <linearGradient id="quilt" x2="0" y2="1"><stop stopColor="#63798b"/><stop offset=".6" stopColor="#8194a5"/><stop offset="1" stopColor="#4a6074"/></linearGradient>
          <pattern id="grain" width="150" height="45" patternUnits="userSpaceOnUse">
            {[0,15,30].map(y=><rect key={y} y={y} width="150" height="15" fill="url(#oak)"/>)}
            <path d="M0 0h150M0 15h150M0 30h150M24 0v15m82 0v15m-44 0v15" stroke="#bca486" strokeOpacity=".45" strokeWidth=".6"/>
          </pattern>
        </defs>
        <rect x="-4" y="-4" width={w+8} height={d+8} stroke="#534d47" strokeWidth="8" fill="url(#grain)" className="rc-shadow"/>
        {measure && <g fontSize="10" textAnchor="middle" fill="#62594f">
          <text x={w/2} y="-19">{w} cm</text>
          <text transform={`translate(-20 ${d/2}) rotate(-90)`}>{d} cm</text>
        </g>}
        {view.sloped_zones.map(zone => <g key={zone.id} transform={`translate(${[0,w,w,0][zone.wall]} ${[0,0,d,d][zone.wall]}) rotate(${90*zone.wall})`}>
          <rect width={zone.wall%2?d:w} height={zone.full_height_at_cm} fill="#806b5540" stroke="#937859" strokeDasharray="4 4"/>
        </g>)}
        {view.openings.map(o => {
          const n=o.width_cm, flip=o.kind==='door'&&o.hinge==='end'
          return <g key={o.id} data-id={o.id} {...controls(o.id,o.kind)} transform={`translate(${[0,w,w,0][o.wall]} ${[0,0,d,d][o.wall]}) rotate(${90*o.wall}) translate(${o.offset_cm+(flip?n:0)} 0) scale(${flip?-1:1} 1)`}>
            <rect y="-9" width={n} height="12" fill={o.kind==='door'?'var(--canvas)':'#e5f6fb'} stroke={selected===o.id?'var(--accent)':'#808682'}/>
            {o.kind==='window'?<path d={`M0 -3h${n}M${n/2} -9v12`} stroke="#89a5af"/>:
              o.swing==='inward'?<><path d={`M0 0v${n}A${n} ${n} 0 0 0 ${n} 0`} fill="#fff5" stroke="#957858"/><path d={`M0 0v${n}`} stroke="#856440" strokeWidth="3"/></>:<text x={n/2} y={-13}>↑</text>}
          </g>
        })}
        {[...view.obstacles,...view.keep_free_zones].map(r=><rect key={r.id} data-id={r.id.replace(/_clearance$/, '')} {...controls(r.id.replace(/_clearance$/, ''),r.label??'Area')} x={r.x_cm} y={r.y_cm} width={r.w_cm} height={r.d_cm}
          fill={'kind' in r?'#c6b8a2':'#fbfbfb66'} stroke={selected===r.id?'var(--accent)':'#988674'} strokeWidth={selected===r.id?2:1} strokeDasharray={'kind' in r?'':'4 3'}/>)}
        {view.owned_items.map(item=>{
          const p=item.placement, r=rects.find(a=>a.id===item.id)
          if(!p||!r)return null
          return <g key={item.id} data-id={item.id} {...controls(item.id,item.label)} transform={`translate(${r.x_cm+r.w_cm/2} ${r.y_cm+r.d_cm/2})`}>
            <title>{item.label}</title>
            <g className="rc-shadow" transform={`rotate(${p.rotation}) translate(${-item.w_cm/2} ${-item.d_cm/2})`}>
              <svg width={item.w_cm} height={item.d_cm}><Artwork label={view.owned_item_info?.[item.id]?.category??item.label} product={finishes.get(item.id)}/></svg>
            </g>
            {selected===item.id&&<rect x={-r.w_cm/2} y={-r.d_cm/2} width={r.w_cm} height={r.d_cm} fill="none" stroke="var(--accent)" strokeWidth="2.5"/>}
            {pins.includes(item.id)&&<circle cx={r.w_cm/2-8} cy={8-r.d_cm/2} r={5} fill="var(--accent)" stroke="white"/>}
          </g>
        })}
      </svg>
    </div>
  </>
}
