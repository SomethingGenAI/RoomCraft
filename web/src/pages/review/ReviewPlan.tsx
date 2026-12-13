import { useEffect, useRef } from 'react'
import type { RoomDraft } from '../plan/model/room'
import { drawFloor, floorLayout } from '../plan/drawing/floor'
import { loadFurniture } from '../plan/drawing/furniture'
import type { ReviewRow } from './preview'

/** Reuse the editor's art and geometry without editing controls; number only new pieces. */
export function ReviewPlan({ room, rows }: { room: RoomDraft; rows: ReviewRow[] }) {
  const canvas = useRef<HTMLCanvasElement>(null)
  useEffect(() => {
    const element = canvas.current!, ctx = element.getContext('2d')
    if (!ctx) return
    const preview: RoomDraft = { ...room, owned_items: rows.map(item => ({
      id: item.id, label: item.drawingName ?? item.name, w_cm: item.w_cm, d_cm: item.d_cm, height_cm: item.height_cm,
      mode: 'fixed', placement: item.placement,
    })) }
    const layout = floorLayout(preview, 1000, 650)
    let active = true
    function draw() {
      if (!active) return
      drawFloor(ctx!, preview, 1000, undefined, layout, true, true)
      ctx!.fillStyle = '#69645d'; ctx!.font = '18px Arial'; ctx!.textAlign = 'center'; ctx!.textBaseline = 'alphabetic'
      const width = Math.max(...room.outline.map(point => point.x_cm))
      const depth = Math.max(...room.outline.map(point => point.y_cm))
      ctx!.fillText(`${(width / 100).toFixed(2)} m`, 500, layout.top - 36)
      ctx!.save(); ctx!.translate(layout.left - 37, 325); ctx!.rotate(-Math.PI / 2)
      ctx!.fillText(`${(depth / 100).toFixed(2)} m`, 0, 0); ctx!.restore()
      rows.filter(item => !item.owned).forEach((item, index) => {
        const x = layout.left + item.placement.x_cm * layout.scale + 12
        const y = layout.top + item.placement.y_cm * layout.scale + 12
        ctx!.beginPath(); ctx!.arc(x, y, 13, 0, Math.PI * 2); ctx!.fillStyle = '#765037'; ctx!.fill()
        ctx!.strokeStyle = '#fff'; ctx!.lineWidth = 2; ctx!.stroke()
        ctx!.fillStyle = '#fff'; ctx!.font = 'bold 16px Arial'; ctx!.textBaseline = 'middle'
        ctx!.fillText(String(index + 1), x, y)
      })
    }
    draw()
    void loadFurniture().then(draw)
    return () => { active = false }
  }, [room, rows])
  return <canvas ref={canvas} width={1000} height={650} role="img" aria-label={`Room plan with ${rows.filter(item => !item.owned).length} numbered new pieces`} />
}
