import { useRef, useState, type CSSProperties, type KeyboardEvent, type PointerEvent } from 'react'
import type { CatalogueProductView as Product } from '../../../schema/ts/roomcraft'
import { editableRects, moveItem, roomSize, type Rect, type RoomDraft } from '../pages/plan/model/room'
import { furnitureIcon } from '../pages/plan/drawing/furniture'
import { conflicts, placementProblem, spaceBands } from './space'
import { snapToWalls } from '../pages/plan/interaction/snapToWalls'
import { PlanIcon } from '../pages/plan/components/PlanIcon'
import { Artwork, Materials } from './Artwork'
import { RoomSheet } from './RoomSheet'
import { useSheet } from './useSheet'
import { WallLengths } from './WallLengths'
import type { Drop } from './RoomPalette'
import { handles, resizeFrom, withDrop, type Handle } from './roomEditing'

type Props = {
  room: RoomDraft
  floor: React.RefObject<SVGSVGElement | null>
  drop?: Drop
  remove: (id: string) => void
  resize: (next: RoomDraft, draggedWall?: number) => void
  selected?: string
  pins: string[]
  busy: boolean
  select: (id: string) => void
  commit: (draft: RoomDraft, id: string) => void
  onDrag: (active: boolean, problem?: string) => void
  finishes: Map<string, Product | undefined>
}

type Gesture = {
  pointer: number
  x: number
  y: number
  handle?: Handle
  item?: Rect
  base: RoomDraft
  left: number
  top: number
  scale: number
  moved?: boolean
  draft?: RoomDraft
}

// Wall fixtures snap to their own wall. Free objects must remain reachable
// even if a drag ends over the inspector or an arrow key stays down.
function moveInside(room: RoomDraft, item: Rect, x: number, y: number) {
  if (room.owned_items.some(i => i.id === item.id) || room.keep_free_zones.some(z => z.id === item.id)) {
    const [w,d] = roomSize(room)
    x = Math.max(0, Math.min(x,w-item.w_cm))
    y = Math.max(0, Math.min(y,d-item.d_cm))
  }
  return x === item.x_cm && y === item.y_cm ? room : moveItem(room,item.id,x,y)
}

export function PlanCanvas({ room, selected, pins, busy, select, commit, finishes, onDrag, floor, drop, resize, remove }: Props) {
  const [percent, setPercent] = useState(100)
  const [measure, setMeasure] = useState(true)
  const [grid, setGrid] = useState(true)
  const [preview, setPreview] = useState<{draft:RoomDraft; wall?:number}>()
  const viewport = useRef<HTMLDivElement>(null)
  const drag = useRef<Gesture | null>(null)
  const view = drop ? withDrop(room,drop) : preview?.draft ?? room
  const active = drop?.id ?? selected
  const [w, d] = roomSize(view)
  const rects = editableRects(view)
  const invalid = new Set(conflicts(view).flatMap(issue => issue.ids))
  const covered = active && invalid.has(active) ? [...view.keep_free_zones,...view.obstacles].find(r=>r.id===active) : undefined
  // Keep the original transform until release. This also handles an outward
  // door turning a corner and the origin shifting as a wall is resized.
  const sheet = useSheet(viewport, room, percent / 100, measure)
  const wall = preview?.wall
  const [baseWidth,baseDepth] = roomSize(room)
  const layout = wall === 0 || wall === 3 ? { ...sheet,
    left: sheet.left + (baseWidth-w)*sheet.scale,
    top: sheet.top + (baseDepth-d)*sheet.scale,
  } : sheet
  const grips = !pins.length && !drop && !finishes.has(selected ?? '') ? handles(view, selected) : []
  const { width, height, left, top, scale } = layout
  const showSpace = !!drop || !!preview
  const bands = spaceBands(view).filter(band => band.id === active || invalid.has(band.id) ||
    (showSpace && (band.kind !== 'window' || view.owned_items.some(i => i.id === active && i.height_cm > band.sill!))))
  const scrollable = percent > 100

  function begin(e: PointerEvent<SVGSVGElement>) {
    if (busy || !e.isPrimary || e.button !== 0 || drag.current) return
    const target = e.target as Element
    const handle = grips[Number(target.closest('[data-handle]')?.getAttribute('data-handle'))]
    const node = target.closest<SVGElement>('[data-id]')
    const id = handle && handle.kind !== 'wall' ? handle.id : node?.getAttribute('data-id') ?? ''
    if (node) {
      // The window and its optional keep-clear rectangle are one control.
      const control = node.tabIndex >= 0 ? node :
        [...e.currentTarget.querySelectorAll<SVGElement>('[role="button"]')].find(el => el.dataset.id === id)
      control?.focus({preventScroll:true})
      if (control !== node) e.preventDefault()
      select(id)
    }
    if (handle && handle.kind !== 'wall') {
      e.currentTarget.querySelector<SVGElement>('[aria-pressed="true"]')?.focus({preventScroll:true})
      e.preventDefault()
    }
    if (pins.includes(id) || (id && pins.length && !finishes.has(id))) return
    const el = viewport.current!
    drag.current = {
      pointer: e.pointerId, x: e.clientX, y: e.clientY, base: room,
      handle, item: rects.find(a => a.id === id), left: el.scrollLeft, top: el.scrollTop, scale,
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
    if (start.handle) {
      start.draft = resizeFrom(start.base, start.handle, Math.round(dx/start.scale), Math.round(dy/start.scale))
      onDrag(true, placementProblem(start.draft, start.handle.kind === 'wall' ? undefined : start.handle.id, pins))
      setPreview({draft:start.draft, wall:start.handle.kind === 'wall' ? start.handle.wall : undefined})
      return
    }
    if (!start.item) {
      viewport.current!.scrollLeft = start.left - dx
      viewport.current!.scrollTop = start.top - dy
      return
    }
    const { item, base } = start
    const p = snapToWalls(base, item, Math.round(item.x_cm + dx / start.scale),
      Math.round(item.y_cm + dy / start.scale), 5 / start.scale)
    start.draft = moveInside(base,item,p.x,p.y)
    onDrag(true, placementProblem(start.draft, start.item?.id, pins))
    setPreview({draft:start.draft})
  }

  function end(e: PointerEvent<SVGSVGElement>, save: boolean) {
    const start = drag.current
    if (!start || start.pointer !== e.pointerId) return
    drag.current = null
    if (save && !busy) {
      if (start.handle?.kind === 'wall' && start.draft) resize(start.draft, start.handle.wall)
      else if (start.item && start.draft && start.draft !== start.base) commit(start.draft, start.item.id)
      else if (!start.item && !start.moved && !start.handle) select('')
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
        if (busy || drag.current) return
        if (event.key === 'Delete' || event.key === 'Backspace') {
          event.preventDefault()
          if (!event.repeat && selected === id) remove(id)
          return
        }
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
        const draft = moveInside(room, rect, rect.x_cm + step[0], rect.y_cm + step[1])
        if (draft !== room) commit(draft, id)
      },
    }
  }

  const edge = (id: string) => id === active ? 'var(--selection)' : 'none'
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
      <div className="rc-sheet" style={{width, height,
        '--print-scale': Math.min(1, 620 / width, 420 / height) } as CSSProperties}>
        <RoomSheet room={view} measure={measure} grid={grid} selected={active}
          layout={layout}/>
        {measure && <WallLengths room={view} layout={layout} selected={active} disabled={busy || !!pins.length || !!preview || !!drop} save={resize}/>}
        <svg ref={floor} className="rc-floor" aria-label="Room plan in centimetres"
          viewBox={`${-left/scale} ${-top/scale} ${width/scale} ${height/scale}`}
          style={{ cursor: scrollable ? 'grab' : 'default' }}
          onKeyDown={event => {
            if (event.key === 'Escape' && drag.current) {
              drag.current = null
              setPreview(undefined)
              onDrag(false)
            }
          }}
          onPointerDown={begin} onPointerMove={move} onPointerUp={e => end(e, true)}
          onPointerCancel={e => end(e, false)} onLostPointerCapture={e => end(e, false)}>
          <Materials/>
          {view.sloped_zones.map(zone => <g key={zone.id} transform={transformWall(zone.wall)} pointerEvents="none">
            <rect width={zone.wall%2 ? d : w} height={Math.min(zone.full_height_at_cm, zone.wall%2 ? w : d)}
              fill="#a28d701c" stroke="#937859" strokeDasharray="4 4" vectorEffect="non-scaling-stroke"/>
          </g>)}
          {bands.map(band => {
            const x = Math.max(0,band.x_cm), y = Math.max(0,band.y_cm)
            const conflict = invalid.has(band.id)
            return <rect key={band.id+band.side} data-space={band.kind} pointerEvents="none"
              x={x} y={y} width={Math.max(0,Math.min(w,band.x_cm+band.w_cm)-x)}
              height={Math.max(0,Math.min(d,band.y_cm+band.d_cm)-y)}
              fill={conflict ? '#d85b5b40' : '#c47e1628'} stroke={conflict ? '#b43f3f' : '#97651b'}
              strokeDasharray="4 3" strokeWidth="1.2" vectorEffect="non-scaling-stroke"/>
          })}
          {[...view.keep_free_zones, ...view.obstacles].map(r => {
            const id = r.id.replace(/_clearance$/, '')
            return <rect key={r.id} {...(id === r.id ? controls(id,r.label ?? 'Area') : { 'data-id': id })}
              x={r.x_cm} y={r.y_cm} width={r.w_cm} height={r.d_cm} fill="transparent"
              stroke={invalid.has(id) || invalid.has(r.id) ? '#b43f3f' : edge(id)} vectorEffect="non-scaling-stroke" strokeWidth="2"/>
          })}
          {view.openings.map(o => {
            const n = o.width_cm, flip = o.kind === 'door' && o.hinge === 'end'
            const hit = Math.max(12, 24/scale)
            return <g key={o.id} {...controls(o.id, o.kind)}
              transform={`${transformWall(o.wall)} translate(${o.offset_cm + (flip ? n : 0)} 0) scale(${flip ? -1 : 1} ${o.kind === 'door' && o.swing === 'outward' ? -1 : 1})`}
              fill="transparent">
              <title>{o.kind} · {n} cm</title>
              <rect y={-hit/2} width={n} height={hit}/>
              <path d={`M0 0h${n}`} stroke={edge(o.id)} strokeWidth="1.5" vectorEffect="non-scaling-stroke"/>
              {o.kind === 'door' && <path d={`M0 0v${n}A${n} ${n} 0 0 0 ${n} 0Z`}
                stroke={edge(o.id)} strokeWidth="1.5" vectorEffect="non-scaling-stroke"/>}
            </g>
          })}
          {view.owned_items.map(item => {
            const p = item.placement, r = rects.find(a => a.id === item.id)
            if (!p || !r) return null
            const product = finishes.get(item.id)
            const info = view.owned_item_info?.[item.id]
            const shape = view.piece_shapes?.[item.id]
            const icon = furnitureIcon(info?.category ?? item.label)
            const side = ['front','left','back','right'].indexOf(info?.access_sides?.[0] ?? 'front')
            const halfEdge = (side%2 ? item.d_cm : item.w_cm)/4
            return <g key={item.id} {...controls(item.id,item.label)}
              transform={`translate(${r.x_cm+r.w_cm/2} ${r.y_cm+r.d_cm/2})`}>
              <title>{item.label}</title>
              <g transform={`rotate(${p.rotation})`}>
                <g transform={`translate(${-item.w_cm/2} ${-item.d_cm/2})`}>
                  {product ? <svg className="rc-shadow" width={item.w_cm} height={item.d_cm}>
                    <Artwork product={product}/>
                  </svg> : shape === 'oval' ? <ellipse cx={item.w_cm/2} cy={item.d_cm/2}
                    rx={item.w_cm/2} ry={item.d_cm/2} fill="#dfccb4" stroke="#998775"/>
                    : icon ? <image href={icon} width={item.w_cm} height={item.d_cm} preserveAspectRatio="none"/>
                    : <rect width={item.w_cm} height={item.d_cm} rx={shape === 'rounded' ? Math.min(item.w_cm,item.d_cm)*.16 : 1} fill="#dfccb4" stroke="#998775"/>}
                </g>
                {info && selected === item.id && <g transform={`rotate(${side*90}) translate(0 ${(side%2 ? item.w_cm : item.d_cm)/2})`}>
                  <path d={`M${-halfEdge} -2H${halfEdge}`} stroke="#075f9e" strokeLinecap="round" strokeWidth="3" vectorEffect="non-scaling-stroke"/>
                  <path d="M-5 -10L0 -2L5 -10Z" fill="#075f9e"/>
                </g>}
              </g>
              <rect x={-r.w_cm/2} y={-r.d_cm/2} width={r.w_cm} height={r.d_cm}
                fill={invalid.has(item.id) ? '#d85b5b33' : 'transparent'}
                stroke={invalid.has(item.id) ? '#b43f3f' : edge(item.id)}
                strokeWidth="1.5" vectorEffect="non-scaling-stroke"/>
              {pins.includes(item.id) && <circle cx={r.w_cm/2-8} cy={8-r.d_cm/2} r={5} fill="var(--accent)" stroke="white"/>}
            </g>
          })}
          {/* A piece can hide a selected area completely. Keep the area draggable
              until the user can move it clear, with one keyboard control below. */}
          {covered && <rect data-id={covered.id} aria-hidden="true" x={covered.x_cm} y={covered.y_cm}
            width={covered.w_cm} height={covered.d_cm} fill="#b43f3f20"
            stroke="#92352f" strokeDasharray="5 3" strokeWidth="1.5" vectorEffect="non-scaling-stroke"/>}
          {grips.map((handle,index) => {
            const axis = handle.kind === 'corner' ? (handle.corner%2 ? 'nesw' : 'nwse')
              : (handle.wall%2 === (handle.kind === 'span' && handle.end !== 'depth' ? 0 : 1) ? 'ew' : 'ns')
            const size = handle.kind === 'wall' ? 9 : 8
            return <g key={index} data-handle={index} transform={`translate(${handle.x} ${handle.y}) scale(${1/scale})`}
              aria-hidden="true" style={{cursor:axis+'-resize'}}>
              <rect x={-10} y={-10} width={20} height={20} fill="transparent"/>
              <rect x={-size/2} y={-size/2} width={size} height={size} fill="white" rx={2}
                stroke={handle.kind === 'wall' ? '#6d665d' : 'var(--selection)'} strokeWidth={1.4}/>
            </g>
          })}
        </svg>
      </div>
    </div>
  </>
}
