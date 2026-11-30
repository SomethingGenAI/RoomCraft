import { useEffect, useRef } from 'react'
import { drawFurniture, furnitureKind } from '../drawing/furniture'
import { customPiece, furniturePresets } from '../model/furniture'
import type { FurniturePreset } from '../model/furniture'

function FurniturePreview({ name, width, depth }: FurniturePreset) {
  const canvas = useRef<HTMLCanvasElement>(null)
  useEffect(() => {
    const ctx = canvas.current?.getContext('2d')
    if (!ctx) return
    const scale = Math.min(78 / width, 86 / depth), w = width * scale, d = depth * scale
    ctx.clearRect(0, 0, 100, 100); ctx.save(); ctx.translate((100 - w) / 2, (100 - d) / 2); ctx.lineWidth = 1.8
    drawFurniture(ctx, furnitureKind(name), w, d); ctx.restore()
  }, [name, width, depth])
  return <canvas ref={canvas} width="100" height="100" aria-hidden="true" />
}

export function FurniturePalette({ onAdd }: { onAdd: (preset?: FurniturePreset) => void }) {
  return <section className="furniture-palette" aria-label="Add furniture you own">
    <h3>Add existing furniture</h3><p>Drag a piece onto your plan.</p>
    <div className="preset-grid">{furniturePresets.map(preset => <button key={preset.name} type="button" draggable
      onDragStart={event => { event.dataTransfer.setData('application/roomcraft-furniture', preset.name); event.dataTransfer.effectAllowed = 'copy' }} onClick={() => onAdd(preset)}>
      <FurniturePreview {...preset} /><span><strong>{preset.name}</strong><small>{preset.width} × {preset.depth} cm</small></span><span className="add-symbol" aria-hidden="true">+</span>
    </button>)}<button type="button" draggable onDragStart={event => { event.dataTransfer.setData('application/roomcraft-furniture', customPiece.name); event.dataTransfer.effectAllowed = 'copy' }} onClick={() => onAdd()} aria-label="Make your own piece"><span className="custom-plus">+</span><span><strong>Custom piece</strong><small>Your measurements</small></span></button></div>
    <p className="palette-note">Example sizes. Adjust to yours.</p>
  </section>
}
