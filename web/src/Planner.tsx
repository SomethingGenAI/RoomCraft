import { useEffect, useRef } from 'react'
import { blockedAreas, ownedRects, roomSize, wallRect } from './room'
import type { RoomDraft } from './room'

type Props = { room: RoomDraft; onSelect: (id: string) => void }

export function Planner({ room, onSelect }: Props) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const [width, depth] = roomSize(room)
  const scale = Math.min(540 / width, 360 / depth)
  const left = (620 - width * scale) / 2, top = (425 - depth * scale) / 2

  useEffect(() => {
    const ctx = canvas.current?.getContext('2d')
    if (!ctx) return
    ctx.clearRect(0, 0, 620, 425)
    ctx.textAlign = 'left'
    ctx.fillStyle = '#fff'
    ctx.fillRect(left, top, width * scale, depth * scale)
    ctx.save()
    ctx.translate(left, top)
    ctx.scale(scale, scale)
    ctx.lineWidth = 1 / scale
    ctx.strokeStyle = '#eee8df'
    for (let x = 50; x < width; x += 50) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, depth); ctx.stroke() }
    for (let y = 50; y < depth; y += 50) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(width, y); ctx.stroke() }
    for (const rect of blockedAreas(room)) {
      ctx.fillStyle = '#c94e482b'; ctx.strokeStyle = '#b14b43'
      ctx.fillRect(rect.x_cm, rect.y_cm, rect.w_cm, rect.d_cm)
      ctx.strokeRect(rect.x_cm, rect.y_cm, rect.w_cm, rect.d_cm)
    }
    for (const rect of ownedRects(room)) {
      ctx.fillStyle = '#ddc8af'; ctx.strokeStyle = '#89684c'
      ctx.fillRect(rect.x_cm, rect.y_cm, rect.w_cm, rect.d_cm)
      ctx.strokeRect(rect.x_cm, rect.y_cm, rect.w_cm, rect.d_cm)
      ctx.save(); ctx.beginPath(); ctx.rect(rect.x_cm, rect.y_cm, rect.w_cm, rect.d_cm); ctx.clip()
      ctx.fillStyle = '#493220'; ctx.font = `${10 / scale}px system-ui`
      ctx.fillText(rect.label ?? '', rect.x_cm + 3 / scale, rect.y_cm + 13 / scale)
      ctx.restore()
    }
    ctx.strokeStyle = '#62594f'; ctx.lineWidth = 3 / scale
    ctx.strokeRect(0, 0, width, depth)
    for (const opening of room.openings) {
      const rect = wallRect(room, opening.wall, opening.offset_cm, opening.width_cm, 3 / scale)
      ctx.fillStyle = opening.kind === 'window' ? '#72a8c4' : '#c9816f'
      ctx.fillRect(rect.x_cm, rect.y_cm, rect.w_cm, rect.d_cm)
    }
    ctx.restore()
    ctx.fillStyle = '#62594f'; ctx.font = '12px system-ui'; ctx.textAlign = 'center'
    ctx.fillText(`${width} cm`, 310, top - 12)
    ctx.save(); ctx.translate(left - 14, 212); ctx.rotate(-Math.PI / 2); ctx.fillText(`${depth} cm`, 0, 0); ctx.restore()
  }, [room, width, depth, scale, left, top])

  /** Convert pointer coordinates only for choosing an existing drawing element. */
  function select(event: React.MouseEvent<HTMLCanvasElement>) {
    const bounds = event.currentTarget.getBoundingClientRect()
    const x = ((event.clientX - bounds.left) * 620 / bounds.width - left) / scale
    const y = ((event.clientY - bounds.top) * 425 / bounds.height - top) / scale
    const hit = [...ownedRects(room), ...room.obstacles, ...blockedAreas(room)].find(rect => x >= rect.x_cm && x <= rect.x_cm + rect.w_cm && y >= rect.y_cm && y <= rect.y_cm + rect.d_cm)
    if (hit) onSelect(hit.id)
  }

  return (
    <div className="drawing-column">
      <div className="surface"><canvas ref={canvas} width="620" height="425" onClick={select} role="img" aria-label={`Floor plan: ${width} by ${depth} cm, ceiling ${room.ceiling_height_cm} cm, ${room.owned_items.length} owned items. Use the element list to edit.`} /></div>
      <div className="plan-legend"><span><i className="legend-furniture" />Owned furniture</span><span><i className="legend-window" />Window</span><span><i className="legend-blocked" />Blocked area</span></div>
    </div>
  )
}
