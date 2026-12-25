import { useRef, useState, type CSSProperties, type KeyboardEvent, type PointerEvent } from 'react'
import type { CatalogueProductView as Product } from '../../../schema/ts/roomcraft'
import { editableRects, moveItem, roomSize, type Rect, type RoomDraft } from '../pages/plan/model/room'
import { furnitureIcon } from '../pages/plan/drawing/furniture'
import { roomIssues } from '../pages/plan/model/validation'
import { snapToWalls } from '../pages/plan/interaction/snapToWalls'
import { PlanIcon } from '../pages/plan/components/PlanIcon'
import { Artwork, Materials } from './Artwork'
import { RoomSheet } from './RoomSheet'
import { useSheet } from './useSheet'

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

type Gesture = {
  pointer: number
  x: number
  y: number
  item?: Rect
  base: RoomDraft
  left: number
  top: number
  scale: number
  moved?: boolean
  draft?: RoomDraft
}

export function PlanCanvas({ room, selected, pins, busy, select, commit, finishes, onDrag }: Props) {
  const [percent, setPercent] = useState(100)
  const [measure, setMeasure] = useState(true)
  const [grid, setGrid] = useState(true)
  const [preview, setPreview] = useState<RoomDraft>()
  const viewport = useRef<HTMLDivElement>(null)
  const drag = useRef<Gesture | null>(null)
  const view = preview ?? room
  const [w, d] = roomSize(view)
  const rects = editableRects(view)
  const invalid = new Set(roomIssues(view).flatMap(issue => issue.ids))
  const layout = useSheet(viewport, view, percent / 100, measure)
  const { width, height, left, top, scale } = layout
  const scrollable = percent > 100

  function begin(e: PointerEvent<SVGSVGElement>) {
    if (busy || !e.isPrimary || e.button !== 0 || drag.current) return
    const id = (e.target as Element).closest('[data-id]')?.getAttribute('data-id') ?? ''
    if (id) select(id)
    if (pins.includes(id)) return
    const el = viewport.current!
    drag.current = {
      pointer: e.pointerId, x: e.clientX, y: e.clientY, base: room,
      item: rects.find(a => a.id === id), left: el.scrollLeft, top: el.scrollTop, scale,
    }
    e.currentTarget.setPointerCapture(e.pointerId)
  }

  function move(e: PointerEvent<SVGSVGElement>) {
    const start = drag.current
    if (!start || e.pointerId !== start.pointer) return
    const dx = e.clientX - start.x, dy = e.clientY - start.y
    // A tap on a small object should never move it or trigger a paid request.
    if (!start.moved && Math.hypot(dx, dy) < (e.pointerType === 'touch' ? 5 : 3)) return
    start.moved = true
    if (!start.item) {
      viewport.current!.scrollLeft = start.left - dx
      viewport.current!.scrollTop = start.top - dy
      return
    }
    const { item, base } = start
    const p = snapToWalls(base, item, Math.round(item.x_cm + dx / start.scale),
      Math.round(item.y_cm + dy / start.scale), 5 / start.scale)
    start.draft = moveItem(base, item.id, p.x, p.y)
    onDrag(true)
    setPreview(start.draft)
  }

  function end(e: PointerEvent<SVGSVGElement>, save: boolean) {
    const start = drag.current
    if (!start || start.pointer !== e.pointerId) return
    drag.current = null
    if (save && !busy) {
      if (start.item && start.draft) commit(start.draft, start.item.id)
      else if (!start.item && !start.moved) select('')
    }
    onDrag(false)
    setPreview(undefined)
  }

  function controls(id: string, label: string) {
    return {
      role: 'button', tabIndex: 0, 'aria-label': label,
      'aria-pressed': id === selected, 'aria-disabled': busy,
      'data-id': id, 'data-pinned': pins.includes(id) || undefined,
      onKeyDown: (event: KeyboardEvent) => {
        if (busy) return
        if (event.key === 'Enter' || event.key === ' ') {
          event.preventDefault()
          select(id)
          return
        }
        const rect = rects.find(r => r.id === id)
        if (!rect || pins.includes(id)) return
        const n = event.shiftKey ? 10 : 1
        const delta: Record<string, number[]> = { ArrowLeft: [-n,0], ArrowRight: [n,0], ArrowUp: [0,-n], ArrowDown: [0,n] }
        const step = delta[event.key]
        if (!step) return
        event.preventDefault()
        select(id)
        commit(moveItem(room, id, rect.x_cm + step[0], rect.y_cm + step[1]), id)
      },
    }
  }

  const edge = (id: string) => id === selected ? 'var(--selection)' : 'none'
  const transformWall = (wall: number) => `translate(${[0,w,w,0][wall]} ${[0,0,d,d][wall]}) rotate(${90*wall})`
  return <>
    <div className="rc-zoom">
      <button title="Grid" aria-label="Grid" aria-pressed={grid} onClick={() => setGrid(!grid)}><PlanIcon name="grid"/></button>
      <button title="Dimensions" aria-label="Dimensions" aria-pressed={measure} onClick={() => setMeasure(!measure)}><PlanIcon name="measure"/></button>
      <button aria-label="Zoom out" disabled={percent <= 60} onClick={() => setPercent(percent-20)}>−</button>
      <button aria-label="Fit room" title="Fit room" onClick={() => setPercent(100)}>{percent}%</button>
      <button aria-label="Zoom in" disabled={percent >= 200} onClick={() => setPercent(percent+20)}>+</button>
    </div>
    <div className="rc-scroll" ref={viewport}>
      {measure && layout.compact && <span className="rc-room-size">{w} × {d} cm</span>}
      <div className="rc-sheet" style={{width, height,
        '--print-scale': Math.min(1, 620 / width, 420 / height) } as CSSProperties}>
        <RoomSheet room={view} measure={measure} grid={grid} selected={selected}
          layout={layout}/>
        <svg className="rc-floor" aria-label="Room plan in centimetres"
          viewBox={`${-left/scale} ${-top/scale} ${width/scale} ${height/scale}`}
          style={{ cursor: scrollable ? 'grab' : 'default' }}
          onPointerDown={begin} onPointerMove={move} onPointerUp={e => end(e, true)}
          onPointerCancel={e => end(e, false)} onLostPointerCapture={e => end(e, false)}>
          <Materials/>
          {view.sloped_zones.map(zone => <g key={zone.id} transform={transformWall(zone.wall)} pointerEvents="none">
            <rect width={zone.wall%2 ? d : w} height={Math.min(zone.full_height_at_cm, zone.wall%2 ? w : d)}
              fill="#a28d701c" stroke="#937859" strokeDasharray="4 4" vectorEffect="non-scaling-stroke"/>
          </g>)}
          {[...view.keep_free_zones, ...view.obstacles].map(r => {
            const id = r.id.replace(/_clearance$/, '')
            return <rect key={r.id} {...(id === r.id ? controls(id,r.label ?? 'Area') : { 'data-id': id })}
              x={r.x_cm} y={r.y_cm} width={r.w_cm} height={r.d_cm} fill="transparent"
              stroke={edge(id)} vectorEffect="non-scaling-stroke" strokeWidth="2"/>
          })}
          {view.openings.map(o => {
            const n = o.width_cm, flip = o.kind === 'door' && o.hinge === 'end'
            const hit = Math.max(12, 24/scale)
            return <g key={o.id} {...controls(o.id, o.kind)}
              transform={`${transformWall(o.wall)} translate(${o.offset_cm + (flip ? n : 0)} 0) scale(${flip ? -1 : 1} ${o.kind === 'door' && o.swing === 'outward' ? -1 : 1})`}
              fill="transparent">
              <title>{o.kind} · {n} cm</title>
              <rect y={-hit/2} width={n} height={hit}/>
              <path d={`M0 0h${n}`} stroke={edge(o.id)} strokeWidth="3" vectorEffect="non-scaling-stroke"/>
              {o.kind === 'door' && <path d={`M0 0v${n}A${n} ${n} 0 0 0 ${n} 0Z`}
                stroke={edge(o.id)} strokeWidth="1.5" vectorEffect="non-scaling-stroke"/>}
            </g>
          })}
          {view.owned_items.map(item => {
            const p = item.placement, r = rects.find(a => a.id === item.id)
            if (!p || !r) return null
            const product = finishes.get(item.id)
            const info = view.owned_item_info?.[item.id]
            const icon = furnitureIcon(info?.category ?? item.label)
            const side = ['front','left','back','right'].indexOf(info?.access_sides?.[0] ?? 'front')
            return <g key={item.id} {...controls(item.id,item.label)}
              transform={`translate(${r.x_cm+r.w_cm/2} ${r.y_cm+r.d_cm/2})`}>
              <title>{item.label}</title>
              <g transform={`rotate(${p.rotation})`}>
                <g transform={`translate(${-item.w_cm/2} ${-item.d_cm/2})`}>
                  {product ? <svg className="rc-shadow" width={item.w_cm} height={item.d_cm}>
                    <Artwork product={product}/>
                  </svg> : icon ? <image href={icon} width={item.w_cm} height={item.d_cm} preserveAspectRatio="none"/>
                    : <rect width={item.w_cm} height={item.d_cm} fill="#e6dfd3" stroke="#a29480"/>}
                </g>
                {info && selected === item.id && <g transform={`rotate(${side*90}) translate(0 ${(side%2 ? item.w_cm : item.d_cm)/2})`}>
                  <path d="M-5 -9L0 -1L5 -9Z" fill="#075f9e"/>
                </g>}
              </g>
              <rect x={-r.w_cm/2} y={-r.d_cm/2} width={r.w_cm} height={r.d_cm}
                fill={invalid.has(item.id) ? '#d85b5b33' : 'transparent'}
                stroke={invalid.has(item.id) ? '#b43f3f' : edge(item.id)}
                strokeWidth="2.5" vectorEffect="non-scaling-stroke"/>
              {pins.includes(item.id) && <circle cx={r.w_cm/2-8} cy={8-r.d_cm/2} r={5} fill="var(--accent)" stroke="white"/>}
            </g>
          })}
        </svg>
      </div>
    </div>
  </>
}
