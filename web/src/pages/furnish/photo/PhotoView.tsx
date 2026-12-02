import { useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react'
import { moveItem, ownedRects, roomSize } from '../../plan/model/room'
import type { RoomDraft } from '../../plan/model/room'
import { furnishIssue, isMockFurniture } from '../mocks'
import { roomIssues } from '../../plan/model/validation'
import { pixelToPlane, project } from './camera'
import type { Camera } from './camera'
import { confirmedElements, FAR_ONLY_NOTE, RECOMMENDED_POINTS, solveAlignment } from './alignment'
import type { Alignment } from './alignment'
import { setAlignment, useAlignment } from './alignmentStore'
import { estimateDepth, fitDepth } from './depth'
import type { DepthMap } from './depth'
import { boxes, hiddenAt, inside, paintPhoto, projectPolygon, rayHit } from './render'
import type { Painted } from './render'
import { references } from './references'
import { SAMPLE_IMAGE, sampleAlignment } from './sampleAlignment'
import { productDragType, readProductDrop } from '../products'
import type { ProductChoice } from '../products'
import { useCanvasZoom } from '../../plan/interaction/useCanvasZoom'
import './photo.css'

type Props = {
  photos: File[]
  /** The room as currently shown, including a drag preview from any view. */
  room: RoomDraft
  /** The last saved room; drags start from it, like in 2D. */
  saved: RoomDraft
  selected?: string
  locked: string[]
  onSelect: (id: string) => void
  onPreview: (room: RoomDraft) => void
  onCommit: (room: RoomDraft) => void
  /** A product dropped on the photo, placed at the floor point under the pointer (plan cm). */
  onProductDrop?: (choice: ProductChoice, point: { x: number; y: number }) => void
  /** Image-only view: zoom and pan change how the photo is shown, never room coordinates. */
  zoom?: number
  onZoom?: (zoom: number) => void
  panMode?: boolean
  /** Changes when "Fit to view" is pressed; resets panning. */
  resetKey?: number
}

type Loaded = { source: HTMLCanvasElement | HTMLImageElement; width: number; height: number }
const loaded = new WeakMap<File, Promise<Loaded>>()
/** Decode once per file; draw from a copy at most 1600 px long so each frame stays cheap. */
function loadPhoto(file: File): Promise<Loaded> {
  let promise = loaded.get(file)
  if (!promise) {
    promise = (async () => {
      const url = URL.createObjectURL(file)
      try {
        const image = new Image()
        image.src = url
        await image.decode()
        const { naturalWidth: width, naturalHeight: height } = image
        const scale = Math.min(1, 1600 / Math.max(width, height))
        if (scale === 1) return { source: image, width, height }
        const copy = document.createElement('canvas')
        copy.width = Math.round(width * scale); copy.height = Math.round(height * scale)
        copy.getContext('2d')?.drawImage(image, 0, 0, copy.width, copy.height)
        return { source: copy, width, height }
      } finally {
        URL.revokeObjectURL(url)
      }
    })()
    loaded.set(file, promise)
  }
  return promise
}

const SAMPLE_NAME = /^sample-(window|entry|bed|desk)\.webp$/
type Drag = { id: string; z: number; dx: number; dy: number; last?: { x: number; y: number }; next?: RoomDraft }

export function PhotoView({ photos, room, saved, selected, locked, onSelect, onPreview, onCommit, onProductDrop, zoom = 1, onZoom, panMode = false, resetKey = 0 }: Props) {
  const [chosen, setChosen] = useState<File | null>(null)
  const file = photos.find(photo => photo === chosen) ?? photos[0]
  const index = photos.indexOf(file)
  const [photo, setPhoto] = useState<{ file: File; loaded?: Loaded; failed?: boolean } | null>(null)
  const current = photo?.file === file ? photo : null
  const alignment = useAlignment(file)
  const [aligning, setAligning] = useState(false)
  const [activeMark, setActiveMark] = useState<string | null>(null)
  const [notice, setNotice] = useState('')
  const canvas = useRef<HTMLCanvasElement>(null)
  const viewport = useRef<HTMLDivElement>(null)
  const [offset, setOffset] = useState({ x: 0, y: 0, key: '' })
  const view = `${resetKey}:${photos.indexOf(file)}`
  const pan = offset.key === view ? offset : { x: 0, y: 0 }
  const panDrag = useRef<{ x: number; y: number; left: number; top: number } | null>(null)
  useCanvasZoom(viewport, zoom, value => onZoom?.(value), factor => onZoom?.(zoom * factor))
  const painted = useRef<Painted[]>([])
  const drag = useRef<Drag | null>(null)
  const markDrag = useRef<string | null>(null)
  const frame = useRef(0)
  const lastCamera = useRef<Camera | undefined>(undefined)

  // Depth runs once per photo in a worker; the photo is usable meanwhile.
  const [depth, setDepth] = useState<{ file: File; map?: DepthMap; failed?: boolean } | null>(null)
  const currentDepth = depth?.file === file ? depth : null
  useEffect(() => {
    let active = true
    estimateDepth(file).then(map => { if (active) setDepth({ file, map }) }, () => { if (active) setDepth({ file, failed: true }) })
    return () => { active = false }
  }, [file])

  useEffect(() => {
    let active = true
    loadPhoto(file).then(result => { if (active) setPhoto({ file, loaded: result }) }, () => { if (active) setPhoto({ file, failed: true }) })
    return () => { active = false }
  }, [file])

  // The bundled sample photos come with marks for the sample room; other photos start unaligned.
  useEffect(() => {
    const view = SAMPLE_NAME.exec(file.name)?.[1]
    const size = current?.loaded
    if (!alignment && view && file.lastModified === 0 && room.id === 'sample_room' && size?.width === SAMPLE_IMAGE.width && size.height === SAMPLE_IMAGE.height) {
      setAlignment(file, { marks: sampleAlignment[view], source: 'sample', ...SAMPLE_IMAGE })
    }
  }, [file, alignment, current, room.id])

  // Only the measured room and existing furniture define the camera; dragging new pieces does not.
  const fixed = useMemo(() => references(room).map(reference => [reference.id, ...reference.world].join()).join(';'), [room])
  // eslint-disable-next-line react-hooks/exhaustive-deps -- `fixed` captures every input the solve reads from `room`.
  const result = useMemo(() => alignment ? solveAlignment(room, alignment, lastCamera.current) : null, [alignment, fixed])
  lastCamera.current = result?.camera ?? lastCamera.current
  const camera = result?.camera
  const occluders = useMemo(() => confirmedElements(result), [result])
  const depthMap = currentDepth?.map
  // eslint-disable-next-line react-hooks/exhaustive-deps -- `fixed` stands for the plan geometry.
  const depthFit = useMemo(() => depthMap && camera ? fitDepth(depthMap, camera, room) : null, [depthMap, camera, fixed])
  // Same rules as the 2D plan; while a piece is being moved, also the Furnish-only rules
  // (reserved areas, Keep in place). The edit is still only refused when it is released.
  const issue = room !== saved && selected && isMockFurniture(selected) ? furnishIssue(saved, room, locked) : ''
  const invalid = useMemo(() => {
    const ids = new Set(roomIssues(room).flatMap(entry => entry.ids).filter(isMockFurniture))
    if (issue && selected) ids.add(selected)
    return ids
  }, [room, issue, selected])
  const refs = useMemo(() => references(room), [fixed]) // eslint-disable-line react-hooks/exhaustive-deps

  /** Canvas pixels per photo pixel and the photo's offset, fitted into the canvas. */
  function fit(element: HTMLCanvasElement, size: Loaded) {
    const scale = Math.min(element.clientWidth / size.width, element.clientHeight / size.height) * zoom
    return { scale, left: (element.clientWidth - size.width * scale) / 2 + pan.x, top: (element.clientHeight - size.height * scale) / 2 + pan.y }
  }

  function paint() {
    const element = canvas.current, size = current?.loaded
    if (!element || !size) return
    const dpr = window.devicePixelRatio || 1
    const w = element.clientWidth, h = element.clientHeight
    if (element.width !== Math.round(w * dpr) || element.height !== Math.round(h * dpr)) {
      element.width = Math.round(w * dpr); element.height = Math.round(h * dpr)
    }
    const ctx = element.getContext('2d')
    if (!ctx) return
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
    ctx.clearRect(0, 0, w, h)
    const { scale, left, top } = fit(element, size)
    if (camera && !aligning) {
      painted.current = paintPhoto({ ctx, image: size.source, camera, scale, left, top, boxes: boxes(room), selected, occluders, invalid,
        moving: room !== saved ? selected : undefined,
        depth: depthMap && depthFit ? { map: depthMap, fit: depthFit } : undefined })
    } else {
      ctx.drawImage(size.source, left, top, size.width * scale, size.height * scale)
      painted.current = []
    }
    if (aligning && alignment) paintMarks(ctx, scale, left, top)
    // Where each piece appears, in CSS pixels of the canvas: lets end-to-end tests find furniture.
    // The solved camera and each piece's plan position, for the same purpose.
    element.dataset.camera = camera ? JSON.stringify(camera) : ''
    const planAt = new Map(boxes(room).map(box => [box.id, [box.x0, box.y0]]))
    element.dataset.pieces = JSON.stringify(painted.current.map(({ id, added, hull, depthHidden }) => ({
      id, added, depthHidden, at: planAt.get(id),
      x: Math.round(left + scale * hull.reduce((sum, p) => sum + p.u, 0) / hull.length),
      y: Math.round(top + scale * hull.reduce((sum, p) => sum + p.v, 0) / hull.length),
    })))
  }

  /** Alignment overlay: the plan as the current camera sees it, plus every mark and its error. */
  function paintMarks(ctx: CanvasRenderingContext2D, scale: number, left: number, top: number) {
    const at = (u: number, v: number): [number, number] => [left + u * scale, top + v * scale]
    ctx.save()
    ctx.beginPath(); ctx.rect(left, top, alignment!.width * scale, alignment!.height * scale); ctx.clip()
    if (camera) {
      const [w, d] = roomSize(room)
      ctx.strokeStyle = 'rgba(255, 255, 255, .85)'; ctx.lineWidth = 1.5
      const edges = (corners: [number, number, number][]) => {
        const poly = projectPolygon(camera, corners)
        if (poly.length < 2) return
        ctx.beginPath(); poly.forEach((p, i) => (i ? ctx.lineTo : ctx.moveTo).call(ctx, ...at(p.u, p.v))); ctx.closePath(); ctx.stroke()
      }
      edges([[0, 0, 0], [w, 0, 0], [w, d, 0], [0, d, 0]])
      ctx.setLineDash([4, 3])
      for (const rect of ownedRects(room).filter(rect => !isMockFurniture(rect.id))) {
        const h = room.owned_items.find(item => item.id === rect.id)!.height_cm
        for (const z of [0, h]) edges([[rect.x_cm, rect.y_cm, z], [rect.x_cm + rect.w_cm, rect.y_cm, z], [rect.x_cm + rect.w_cm, rect.y_cm + rect.d_cm, z], [rect.x_cm, rect.y_cm + rect.d_cm, z]])
      }
      ctx.setLineDash([])
    }
    const byId = new Map(refs.map(reference => [reference.id, reference]))
    for (const [id, mark] of Object.entries(alignment?.marks ?? {})) {
      const reference = byId.get(id)
      const [x, y] = at(mark.u, mark.v)
      const predicted = reference && camera ? project(camera, reference.world) : null
      if (predicted) {
        ctx.strokeStyle = '#ffd166'; ctx.lineWidth = 1.5
        ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(...at(predicted.u, predicted.v)); ctx.stroke()
      }
      ctx.beginPath(); ctx.arc(x, y, id === activeMark ? 8 : 6, 0, Math.PI * 2)
      ctx.fillStyle = id === activeMark ? 'rgba(138, 90, 53, .6)' : 'rgba(0, 0, 0, .35)'; ctx.fill()
      ctx.strokeStyle = id === activeMark ? '#ffd166' : '#ffffff'; ctx.lineWidth = 2; ctx.stroke()
    }
    ctx.restore()
  }

  // Paint after React commits; coalesce bursts (drags, resizes) into one frame.
  useLayoutEffect(() => {
    cancelAnimationFrame(frame.current)
    frame.current = requestAnimationFrame(paint)
  })
  useEffect(() => {
    const element = canvas.current
    if (!element) return
    const observer = new ResizeObserver(() => { cancelAnimationFrame(frame.current); frame.current = requestAnimationFrame(paint) })
    observer.observe(element)
    return () => { observer.disconnect(); cancelAnimationFrame(frame.current) }
  })

  /** Pointer position in photo pixels. */
  function photoPoint(event: { clientX: number; clientY: number }) {
    const element = canvas.current, size = current?.loaded
    if (!size || !element) return null
    const bounds = element.getBoundingClientRect(), { scale, left, top } = fit(element, size)
    return { u: (event.clientX - bounds.left - left) / scale, v: (event.clientY - bounds.top - top) / scale, scale }
  }

  function down(event: React.PointerEvent<HTMLCanvasElement>) {
    if (event.button !== 0) return
    if (panMode) {
      event.currentTarget.setPointerCapture(event.pointerId)
      panDrag.current = { x: event.clientX, y: event.clientY, left: pan.x, top: pan.y }
      return
    }
    const point = photoPoint(event)
    if (!point || !current?.loaded) return
    event.currentTarget.setPointerCapture(event.pointerId)
    if (aligning) {
      const near = Object.entries(alignment?.marks ?? {}).find(([, mark]) => Math.hypot(mark.u - point.u, mark.v - point.v) * point.scale < 10)
      if (near) { markDrag.current = near[0]; setActiveMark(near[0]); return }
      if (!activeMark) { setNotice('Choose a point in the list, then click where it is in the photo.'); return }
      placeMark(activeMark, point.u, point.v)
      markDrag.current = activeMark
      return
    }
    setNotice('')
    // Nearest painted first: existing furniture in front hides new pieces behind it.
    // Nearest painted first; a new piece is only hit where it is visible, not where the photo covers it.
    const hit = [...painted.current].reverse().find(entry => (entry.shapes ? entry.shapes.some(shape => inside(shape, point.u, point.v)) : inside(entry.hull, point.u, point.v))
      && !hiddenAt(entry, point.u, point.v))
    if (!hit) { onSelect(''); return }
    onSelect(hit.id)
    if (!hit.added) { setNotice('Furniture you own stays where the photo shows it. Move it in 2D.'); return }
    if (locked.includes(hit.id) || !camera) return
    const box = boxes(saved).find(entry => entry.id === hit.id)
    const grab = box && rayHit(camera, box, point.u, point.v)
    if (!box || !grab) return
    drag.current = { id: hit.id, z: grab[2], dx: box.x0 - grab[0], dy: box.y0 - grab[1] }
  }

  function placeMark(id: string, u: number, v: number) {
    const size = current?.loaded
    if (!size || u < 0 || v < 0 || u > size.width || v > size.height) return
    const base: Alignment = alignment && alignment.width === size.width ? alignment : { marks: {}, source: 'user', width: size.width, height: size.height }
    setAlignment(file, { ...base, source: 'user', marks: { ...base.marks, [id]: { u: Math.round(u * 10) / 10, v: Math.round(v * 10) / 10 } } })
  }

  /** Pointer events can outpace the screen; hand React at most one preview per frame. */
  const pending = useRef<{ u: number; v: number } | null>(null)
  const moveFrame = useRef(0)
  function move(event: React.PointerEvent<HTMLCanvasElement>) {
    const start = panDrag.current
    if (start) { setOffset({ x: start.left + event.clientX - start.x, y: start.top + event.clientY - start.y, key: view }); return }
    const point = photoPoint(event)
    if (!point || (!markDrag.current && !drag.current)) return
    pending.current = point
    if (!moveFrame.current) moveFrame.current = requestAnimationFrame(flushMove)
  }

  function flushMove() {
    moveFrame.current = 0
    const point = pending.current
    pending.current = null
    if (!point) return
    if (markDrag.current) { placeMark(markDrag.current, point.u, point.v); return }
    const active = drag.current
    if (!active || !camera) return
    const at = pixelToPlane(camera, point.u, point.v, active.z)
    if (!at) return
    const rect = ownedRects(saved).find(item => item.id === active.id)
    if (!rect) return
    const [w, d] = roomSize(saved)
    const x = Math.round(Math.max(0, Math.min(w - rect.w_cm, at.x + active.dx)))
    const y = Math.round(Math.max(0, Math.min(d - rect.d_cm, at.y + active.dy)))
    if (x === active.last?.x && y === active.last?.y) return
    active.last = { x, y }
    active.next = moveItem(saved, active.id, x, y)
    onPreview(active.next)
  }

  function up() {
    panDrag.current = null
    if (moveFrame.current) { cancelAnimationFrame(moveFrame.current); flushMove() }
    markDrag.current = null
    const active = drag.current
    drag.current = null
    if (active?.next) onCommit(active.next)
  }

  function cancel() {
    panDrag.current = null
    cancelAnimationFrame(moveFrame.current); moveFrame.current = 0; pending.current = null
    markDrag.current = null
    if (drag.current?.next) onPreview(saved)
    drag.current = null
  }

  /** Arrow keys move the selected new piece by 1 cm, as in 2D. */
  function keys(event: React.KeyboardEvent<HTMLElement>) {
    const delta = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[event.key]
    if (event.target === event.currentTarget && delta && !aligning && selected && isMockFurniture(selected)) {
      const rect = ownedRects(room).find(item => item.id === selected)
      if (!rect) return
      event.preventDefault()
      onCommit(moveItem(room, selected, rect.x_cm + delta[0], rect.y_cm + delta[1]))
    }
  }

  function browse(direction: -1 | 1) {
    setChosen(photos[Math.max(0, Math.min(photos.length - 1, index + direction))])
    setAligning(false); setActiveMark(null); setNotice('')
  }

  const depthStatus = currentDepth?.failed ? 'Depth unavailable: new pieces hide only behind furniture in your plan.'
    : !currentDepth ? 'Measuring depth…'
      : depthFit ? 'Depth ready.' : 'Depth too uncertain for this photo: new pieces hide only behind furniture in your plan.'
  const marks = alignment?.marks ?? {}
  const marked = Object.keys(marks).length
  const added = boxes(room).filter(box => box.added).length
  const status = current?.failed ? '' : !current?.loaded ? 'Loading photo…'
    : aligning ? `${marked} of at least ${RECOMMENDED_POINTS} points marked.${result ? ` Typical mark error ${result.solution.median.toFixed(1)} px (${result.quality}).${result.farOnly ? ' All marks are far away: add one closer to you if you can.' : ''}` : ''}`
      : !result ? 'This photo is not aligned with your plan yet. Align it to see new furniture here.'
        : `${alignment?.source === 'sample' ? 'Aligned with sample marks' : 'Aligned with your marks'} · fit ${result.quality} (${result.solution.median.toFixed(1)} px). ${depthStatus}${added ? ' Drag a new piece to move it; the 2D plan follows.' : ' Add furniture to see it here.'}`
  const groups = useMemo(() => {
    const out = new Map<string, typeof refs>()
    for (const reference of refs) out.set(reference.group, [...(out.get(reference.group) ?? []), reference])
    return [...out]
  }, [refs])

  /** Drop a product on the photo: it goes where the floor under the pointer is, as in 2D. */
  function dropProduct(event: React.DragEvent<HTMLElement>) {
    const choice = readProductDrop(event.dataTransfer)
    if (!choice) return
    event.preventDefault()
    const point = photoPoint(event)
    const floor = point && camera && !aligning ? pixelToPlane(camera, point.u, point.v) : null
    const [w, d] = roomSize(saved)
    if (floor && floor.x >= 0 && floor.y >= 0 && floor.x <= w && floor.y <= d) onProductDrop?.(choice, { x: Math.round(floor.x), y: Math.round(floor.y) })
    else setNotice(camera ? 'Drop furniture onto the floor of the room.' : 'Align this photo first to place furniture in it.')
  }

  return <section className="furnish-photos photo-view" aria-label="Room photos" onDragOver={event => {
    if (event.dataTransfer.types.includes(productDragType)) event.preventDefault()
  }} onDrop={dropProduct} onKeyDown={event => {
    if (aligning || event.target !== event.currentTarget && !(event.target as HTMLElement).classList.contains('photo-arrow')) return
    if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') { event.preventDefault(); browse(event.key === 'ArrowLeft' ? -1 : 1) }
  }}>
    <div className="photo-layout">
      <div className="furnish-photo-stage photo-stage">
        <div ref={viewport} className="photo-viewport">{current?.failed
          ? <p role="alert">This photo could not be displayed. Choose another photo.</p>
          : <canvas ref={canvas} tabIndex={0} role="img" aria-label={`Room photo ${index + 1}: ${file.name}`} aria-describedby="photo-status"
            className={aligning ? 'is-aligning' : ''}
            style={{ cursor: panMode ? 'grab' : undefined }} data-zoom={zoom} data-pan={`${pan.x},${pan.y}`}
            onPointerDown={down} onPointerMove={move} onPointerUp={up} onPointerCancel={cancel} onKeyDown={keys} />}</div>
        <button type="button" className="photos-arrow photos-previous photo-arrow" aria-label="Previous room photo" disabled={index === 0} onClick={() => browse(-1)}>‹</button>
        <button type="button" className="photos-arrow photos-next photo-arrow" aria-label="Next room photo" disabled={index === photos.length - 1} onClick={() => browse(1)}>›</button>
        <span className="photos-count">{index + 1} / {photos.length}</span>
        {/* Messages that come and go during a drag float over the photo so they never resize it. */}
        {(issue && !aligning) || notice ? <div className="photo-overlay-messages">
          {issue && !aligning && <p className="photo-overlay-message is-warning" role="alert" title={issue}>Not a valid spot. Releasing here keeps the piece where it was.</p>}
          {notice && <p className="photo-overlay-message" role="status">{notice}</p>}
        </div> : null}
      </div>
      {aligning && <aside className="photo-marks" aria-label="Alignment points">
        <p className="photo-marks-help">Pick a point, then click exactly where it is in the photo. Mark at least {RECOMMENDED_POINTS}, spread across the photo; floor corners help most.</p>
        <div className="photo-marks-list">
          {groups.map(([group, items]) => <div key={group}>
            <h3>{group}</h3>
            {items.map(reference => <button key={reference.id} type="button" data-reference={reference.id} aria-pressed={activeMark === reference.id}
              className={marks[reference.id] ? 'is-marked' : ''} onClick={() => { setActiveMark(reference.id); setNotice('') }}>
              <span aria-hidden="true">{marks[reference.id] ? '●' : '○'}</span>{reference.label}
              {marks[reference.id] && result && <small>{(result.used.find(entry => entry.reference.id === reference.id)?.error ?? 0).toFixed(1)} px</small>}
            </button>)}
          </div>)}
        </div>
        <div className="photo-marks-actions">
          <button type="button" className="secondary" disabled={!activeMark || !marks[activeMark]} onClick={() => {
            if (!activeMark || !alignment) return
            const rest = { ...alignment.marks }
            delete rest[activeMark]
            setAlignment(file, { ...alignment, source: 'user', marks: rest })
          }}>Remove mark</button>
          <button type="button" className="secondary" disabled={!marked} onClick={() => current?.loaded && setAlignment(file, { marks: {}, source: 'user', width: current.loaded.width, height: current.loaded.height })}>Clear all</button>
          <button type="button" className="primary" onClick={() => { setAligning(false); setActiveMark(null) }}>Done</button>
        </div>
      </aside>}
    </div>
    <div className="photo-footer">
      <p id="photo-status" role="status" title={status}>{status}</p>
      {!aligning && result?.hints.length ? <ul className="photo-hints" aria-label="Plan and photo disagree">
        {result.hints.slice(0, 3).map(hint => <li key={hint.element}>{hint.text}</li>)}
      </ul> : null}
      {!aligning && result?.farOnly ? <p className="photo-hints photo-far-only" role="note">{FAR_ONLY_NOTE}</p> : null}
      {current?.loaded && <button type="button" className="secondary" onClick={() => { setAligning(!aligning); setActiveMark(null); setNotice('') }}>
        {aligning ? 'Close alignment' : result ? 'Adjust alignment' : 'Align photo'}
      </button>}
    </div>
  </section>
}
