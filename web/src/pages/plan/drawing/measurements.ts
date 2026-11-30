import { itemDistances } from '../model/measurements'
import type { RoomDraft } from '../model/room'
import type { floorLayout } from './floor'

/** Measurement lines are computed from the current preview, never estimated by the model. */
export function drawMeasurements(ctx: CanvasRenderingContext2D, room: RoomDraft, selected: string | undefined, layout: ReturnType<typeof floorLayout>) {
  const { scale, left, top } = layout
  for (const distance of itemDistances(room, selected)) {
    const x = left + distance.from.x * scale, y = top + distance.from.y * scale
    const endX = left + distance.to.x * scale, endY = top + distance.to.y * scale
    ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(endX, endY)
    ctx.strokeStyle = '#fff'; ctx.lineWidth = 3; ctx.stroke()
    ctx.strokeStyle = '#9b7c55'; ctx.lineWidth = 1; ctx.stroke()
    for (const [px, py] of [[x, y], [endX, endY]]) {
      ctx.beginPath(); ctx.arc(px, py, 2, 0, Math.PI * 2); ctx.fillStyle = '#9b7c55'; ctx.fill()
    }
    const text = `${distance.cm} cm`, cx = (x + endX) / 2, cy = (y + endY) / 2 - 12
    ctx.font = '600 11px system-ui'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'
    const width = ctx.measureText(text).width + 10
    ctx.fillStyle = '#fffdf8'; ctx.fillRect(cx - width / 2, cy - 9, width, 18)
    ctx.fillStyle = '#765c3b'; ctx.fillText(text, cx, cy)
  }
}
