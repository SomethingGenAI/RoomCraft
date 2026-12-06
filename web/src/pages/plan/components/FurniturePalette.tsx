import { useEffect, useRef } from 'react'
import { drawFurniture, drawProductFurniture, furnitureKind, loadFurniture } from '../drawing/furniture'
import { customPiece, furniturePresets } from '../model/furniture'
import type { FurniturePreset } from '../model/furniture'
import type { PieceShape } from '../model/room'

export function FurniturePreview({ name, width, depth, shape }: FurniturePreset & { shape?: PieceShape }) {
  const canvas = useRef<HTMLCanvasElement>(null)
  useEffect(() => {
    function draw() {
      const ctx = canvas.current?.getContext('2d')
      if (!ctx) return
      const scale = Math.min(78 / width, 86 / depth), w = width * scale, d = depth * scale
      ctx.clearRect(0, 0, 100, 100); ctx.save(); ctx.translate((100 - w) / 2, (100 - d) / 2); ctx.lineWidth = 1.8
      if (!drawProductFurniture(ctx, name, w, d)) drawFurniture(ctx, furnitureKind(name), w, d, shape)
      ctx.restore()
    }
    draw()
    void loadFurniture().then(draw)
  }, [name, width, depth, shape])
  return <canvas ref={canvas} width="100" height="100" aria-hidden="true" />
}

export function FurniturePalette({ onAdd, mock = false }: { onAdd: (preset?: FurniturePreset) => void; mock?: boolean }) {
  return <section className="furniture-palette" aria-label={mock ? 'Add mock furniture' : 'Add furniture you own'}>
    <h3>{mock ? 'Mock furniture' : 'Existing furniture'}</h3><p>Click or drag onto the floor plan.</p>
    <div className="preset-grid">{furniturePresets.map(preset => <button key={preset.name} type="button" draggable
      onDragStart={event => { event.dataTransfer.setData('application/roomcraft-furniture', preset.name); event.dataTransfer.effectAllowed = 'copy' }} onClick={() => onAdd(preset)}>
      <FurniturePreview {...preset} /><span><strong>{preset.name}</strong><small>{preset.width} × {preset.depth} cm</small></span><span className="add-symbol" aria-hidden="true">+</span>
    </button>)}{!mock && <button className="custom-preset" type="button" draggable onDragStart={event => { event.dataTransfer.setData('application/roomcraft-furniture', customPiece.name); event.dataTransfer.effectAllowed = 'copy' }} onClick={() => onAdd()} aria-label="Make your own piece"><span className="custom-plus">+</span><span><strong>Custom piece</strong><small>Your measurements</small></span></button>}</div>
  </section>
}
