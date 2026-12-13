import { useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import { drawFurniture, furnitureKind, loadFurniture } from '../drawing/furniture'
import { customPiece, furniturePresets } from '../model/furniture'
import type { FurniturePreset } from '../model/furniture'
import type { PieceShape } from '../model/room'
import { floorDragScale, setFurnitureDragImage } from '../interaction/furnitureDragImage'

export function FurniturePreview({ name, width, depth, shape, floorScale }: FurniturePreset & { shape?: PieceShape; floorScale?: number }) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const canvasWidth = floorScale ? Math.max(1, Math.round(width * floorScale)) : 100
  const canvasHeight = floorScale ? Math.max(1, Math.round(depth * floorScale)) : 100
  useEffect(() => {
    function draw() {
      const ctx = canvas.current?.getContext('2d')
      if (!ctx) return
      const scale = floorScale ?? Math.min(78 / width, 86 / depth), w = width * scale, d = depth * scale
      ctx.clearRect(0, 0, canvasWidth, canvasHeight); ctx.save(); ctx.translate((canvasWidth - w) / 2, (canvasHeight - d) / 2); ctx.lineWidth = 1.8
      drawFurniture(ctx, furnitureKind(name), w, d, shape); ctx.restore()
    }
    draw()
    void loadFurniture().then(draw)
  }, [name, width, depth, shape, floorScale, canvasWidth, canvasHeight])
  return <canvas ref={canvas} width={canvasWidth} height={canvasHeight} aria-hidden="true" />
}

export function FurniturePalette({ onAdd, mock = false }: { onAdd: (preset?: FurniturePreset) => void; mock?: boolean }) {
  const gesture = useRef<{ preset: FurniturePreset; x: number; y: number; moved: boolean } | null>(null)
  const suppressClick = useRef(false)
  const [ghost, setGhost] = useState<{ preset: FurniturePreset; x: number; y: number; scale: number } | null>(null)
  const capture = useRef<{ button: HTMLButtonElement; pointerId: number } | null>(null)
  function cancelDrag() {
    gesture.current = null; setGhost(null)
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

  function pointerProps(preset: FurniturePreset) {
    return {
      onPointerDown(event: React.PointerEvent<HTMLButtonElement>) {
        if (capture.current || event.button !== 0 || !event.currentTarget.closest('.canvas-workspace')?.querySelector('canvas[role="img"]:not([hidden])')) return
        suppressClick.current = false
        gesture.current = { preset, x: event.clientX, y: event.clientY, moved: false }
        capture.current = { button: event.currentTarget, pointerId: event.pointerId }
        event.currentTarget.draggable = false
        event.currentTarget.setPointerCapture(event.pointerId)
      },
      onPointerMove(event: React.PointerEvent<HTMLButtonElement>) {
        const drag = gesture.current
        if (!drag || capture.current?.pointerId !== event.pointerId) return
        if (Math.hypot(event.clientX - drag.x, event.clientY - drag.y) < 4 && !drag.moved) return
        drag.moved = true
        suppressClick.current = true
        setGhost({ preset, x: event.clientX, y: event.clientY, scale: floorDragScale(event.currentTarget) })
      },
      onPointerUp(event: React.PointerEvent<HTMLButtonElement>) {
        const drag = gesture.current
        if (capture.current?.pointerId !== event.pointerId) return
        cancelDrag()
        if (!drag?.moved) return
        const target = document.elementFromPoint(event.clientX, event.clientY)?.closest('.surface')?.querySelector('canvas[role="img"]:not([hidden])')
        target?.dispatchEvent(new CustomEvent('roomcraft:furniture-drop', { detail: { preset, clientX: event.clientX, clientY: event.clientY } }))
      },
      onPointerCancel: cancelDrag,
      onLostPointerCapture: cancelDrag,
      onDragEnd: cancelDrag,
      onClick() {
        if (suppressClick.current) { suppressClick.current = false; return }
        onAdd(preset)
      },
    }
  }
  return <section className="furniture-palette" aria-label={mock ? 'Add mock furniture' : 'Add furniture you own'}>
    <h3>{mock ? 'Mock furniture' : 'Existing furniture'}</h3><p>Click or drag onto the floor plan.</p>
    <div className="preset-grid">{furniturePresets.map(preset => <button key={preset.name} type="button" draggable {...pointerProps(preset)}
      onDragStart={event => { if (event.currentTarget.closest('.canvas-workspace')?.querySelector('canvas[role="img"]:not([hidden])')) { event.preventDefault(); cancelDrag(); return } event.dataTransfer.setData('application/roomcraft-furniture', preset.name); event.dataTransfer.effectAllowed = 'copy'; setFurnitureDragImage(event.dataTransfer, preset, event.currentTarget) }}>
      <FurniturePreview {...preset} /><span><strong>{preset.name}</strong><small>{preset.width} × {preset.depth} cm</small></span><span className="add-symbol" aria-hidden="true">+</span>
    </button>)}{!mock && <button className="custom-preset" type="button" draggable {...pointerProps(customPiece)} onDragStart={event => { if (event.currentTarget.closest('.canvas-workspace')?.querySelector('canvas[role="img"]:not([hidden])')) { event.preventDefault(); cancelDrag(); return } event.dataTransfer.setData('application/roomcraft-furniture', customPiece.name); event.dataTransfer.effectAllowed = 'copy'; setFurnitureDragImage(event.dataTransfer, customPiece, event.currentTarget) }} aria-label="Make your own piece"><span className="custom-plus">+</span><span><strong>Custom piece</strong><small>Your measurements</small></span></button>}</div>
    {ghost && createPortal(<div data-furniture-drag-preview aria-hidden="true" style={{ position: 'fixed', left: ghost.x, top: ghost.y, transform: 'translate(-50%, -50%)', pointerEvents: 'none', zIndex: 10000, opacity: .8 }}><FurniturePreview {...ghost.preset} floorScale={ghost.scale} /></div>, document.body)}
  </section>
}
