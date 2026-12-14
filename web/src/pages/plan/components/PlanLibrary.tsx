import { useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import { roomSize, snapToWall } from '../model/room'
import type { RoomDraft } from '../model/room'
import { roomElements } from '../model/elements'
import type { ElementKind } from '../model/elements'
import { customPiece } from '../model/furniture'
import type { FurniturePreset } from '../model/furniture'
import { FurniturePalette } from './FurniturePalette'
import { PlanIcon } from './PlanIcon'

type Props = {
  room: RoomDraft
  onFurniture: (preset: FurniturePreset) => void
  onElement: (kind: ElementKind, point: { x: number; y: number }) => void
}

export function PlanLibrary({ room, onFurniture, onElement }: Props) {
  const [width, depth] = roomSize(room)
  const drag = useRef<{ x: number; y: number; moved: boolean } | null>(null)
  const suppressClick = useRef(false)
  const [preview, setPreview] = useState<{ kind: ElementKind; x: number; y: number; width: number; depth: number; wall: number } | null>(null)

  const capture = useRef<{ button: HTMLButtonElement; pointerId: number } | null>(null)
  function cancelDrag() {
    drag.current = null; setPreview(null)
    const active = capture.current
    capture.current = null
    if (active) {
      active.button.draggable = true
      if (active.button.hasPointerCapture?.(active.pointerId)) active.button.releasePointerCapture(active.pointerId)
    }
  }
  useEffect(() => {
    const cancel = () => cancelDrag()
    const visibility = () => { if (document.hidden) cancel() }
    window.addEventListener('blur', cancel)
    document.addEventListener('visibilitychange', visibility)
    return () => {
      window.removeEventListener('blur', cancel)
      document.removeEventListener('visibilitychange', visibility)
      const active = capture.current
      if (active) {
        active.button.draggable = true
        if (active.button.hasPointerCapture?.(active.pointerId)) active.button.releasePointerCapture(active.pointerId)
      }
    }
  }, [])

  function placement(button: HTMLButtonElement, kind: ElementKind, clientX: number, clientY: number) {
    const canvas = button.closest('.canvas-workspace')?.querySelector<HTMLCanvasElement>('canvas[data-floor-scale]:not([hidden])')
    if (!canvas) return null
    const bounds = canvas.getBoundingClientRect(), scale = Number(canvas.dataset.floorScale)
    if (!(scale > 0)) return null
    const left = Number(canvas.dataset.floorLeft), top = Number(canvas.dataset.floorTop)
    const point = { x: ((clientX - bounds.left) * canvas.clientWidth / bounds.width - left) / scale,
      y: ((clientY - bounds.top) * canvas.clientHeight / bounds.height - top) / scale }
    const snapped = snapToWall(room, point, 80, kind === 'door' ? 80 : kind === 'window' ? 10 : 17)
    const rect = kind === 'reserved' ? { x_cm: Math.round(point.x - 40), y_cm: Math.round(point.y - 25), w_cm: 80, d_cm: 50 } : snapped.rect
    return { point, preview: { kind, wall: snapped.wall,
      x: bounds.left + (left + rect.x_cm * scale) * bounds.width / canvas.clientWidth,
      y: bounds.top + (top + rect.y_cm * scale) * bounds.height / canvas.clientHeight,
      width: rect.w_cm * scale * bounds.width / canvas.clientWidth,
      depth: rect.d_cm * scale * bounds.height / canvas.clientHeight } }
  }

  function dragElement(event: React.DragEvent<HTMLButtonElement>, kind: ElementKind) {
    if (event.currentTarget.closest('.canvas-workspace')?.querySelector('canvas[data-floor-scale]:not([hidden])')) { event.preventDefault(); cancelDrag(); return }
    event.dataTransfer.setData('application/roomcraft-element', kind)
    event.dataTransfer.effectAllowed = 'copy'
  }

  return (
    <aside className="plan-library">
      <div className="panel-head"><h2 id="plan-title">Room elements</h2></div>
      <div className="panel-body">
        <section className="plan-tools">
          <h3>Architecture</h3>
          <div className="plan-tool-group" aria-label="Room elements">
            {roomElements.map(({ kind, name }) => (
              <button key={kind} type="button" aria-label={name} draggable
                style={{ touchAction: 'none' }}
                onPointerDown={event => {
                  if (capture.current || event.button !== 0 || !placement(event.currentTarget, kind, event.clientX, event.clientY)) return
                  suppressClick.current = false
                  drag.current = { x: event.clientX, y: event.clientY, moved: false }
                  capture.current = { button: event.currentTarget, pointerId: event.pointerId }
                  event.currentTarget.draggable = false
                  event.currentTarget.setPointerCapture(event.pointerId)
                }}
                onPointerMove={event => {
                  const current = drag.current
                  if (!current || capture.current?.pointerId !== event.pointerId || (!current.moved && Math.hypot(event.clientX - current.x, event.clientY - current.y) < 4)) return
                  current.moved = true; suppressClick.current = true
                  setPreview(placement(event.currentTarget, kind, event.clientX, event.clientY)?.preview ?? null)
                }}
                onPointerUp={event => {
                  const current = drag.current
                  if (capture.current?.pointerId !== event.pointerId) return
                  cancelDrag()
                  if (!current?.moved) return
                  const target = document.elementFromPoint(event.clientX, event.clientY)
                  const next = placement(event.currentTarget, kind, event.clientX, event.clientY)
                  if (target?.closest('.surface') && next) onElement(kind, next.point)
                }}
                onPointerCancel={cancelDrag}
                onLostPointerCapture={cancelDrag}
                onDragEnd={cancelDrag}
                onDragStart={event => dragElement(event, kind)}
                onClick={() => { if (suppressClick.current) { suppressClick.current = false; return } onElement(kind, { x: width / 2, y: kind === 'reserved' ? depth / 2 : 0 }) }}>
                <PlanIcon name={kind} />{kind === 'reserved' ? 'Reserved' : name}
              </button>
            ))}
          </div>
        </section>
        <FurniturePalette onAdd={preset => onFurniture(preset ?? customPiece)} />
      </div>
      {preview && createPortal(<div data-architecture-drag-preview aria-hidden="true" style={{ position: 'fixed', pointerEvents: 'none', zIndex: 10000, left: preview.x, top: preview.y, width: preview.width, height: preview.depth }}>
        <svg width="100%" height="100%" viewBox="0 0 80 80" preserveAspectRatio="none" style={{ width: '100%', height: '100%', overflow: 'visible' }}>
          {preview.kind === 'door' ? <path transform={`rotate(${preview.wall * 90} 40 40)`} d="M0 0 L80 0 A80 80 0 0 1 0 80 Z" fill="#d5b68b66" stroke="#98764c" strokeWidth="1.5" /> : <rect x="0" y="0" width="80" height="80" fill={preview.kind === 'window' ? '#b8deefbb' : '#d5b68b99'} stroke="#98764c" strokeWidth="1.5" />}
        </svg>
      </div>, document.body)}
    </aside>
  )
}
