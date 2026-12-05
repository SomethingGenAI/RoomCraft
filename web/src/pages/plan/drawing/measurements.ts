import { itemDistances } from '../model/measurements'
import type { RoomDraft } from '../model/room'
import type { floorLayout } from './floor'
import { dimensionTargets, elementLabelObstacles, placeLabel } from './labelLayout'

/** Measurement lines are computed from the current preview, never estimated by the model. */
export function drawMeasurements(ctx: CanvasRenderingContext2D, room: RoomDraft, selected: string | undefined, layout: ReturnType<typeof floorLayout>) {
  const { scale, left, top } = layout
  const occupied = [...elementLabelObstacles(room, layout, selected), ...dimensionTargets(room, selected, layout).map(target => target.box)]
  for (const distance of itemDistances(room, selected)) {
    const x = left + distance.from.x * scale, y = top + distance.from.y * scale
    const endX = left + distance.to.x * scale, endY = top + distance.to.y * scale
    ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(endX, endY)
    ctx.strokeStyle = '#fff'; ctx.lineWidth = 3; ctx.stroke()
    ctx.strokeStyle = '#9b7c55'; ctx.lineWidth = 1; ctx.stroke()
    for (const [px, py] of [[x, y], [endX, endY]]) {
      ctx.beginPath(); ctx.arc(px, py, 2, 0, Math.PI * 2); ctx.fillStyle = '#9b7c55'; ctx.fill()
    }
    const text = `${distance.cm} cm`
    ctx.font = '600 11px system-ui'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'
    const width = ctx.measureText(text).width + 10
    const label = placeLabel({ x: (x + endX) / 2, y: (y + endY) / 2 - 12, width, height: 18 }, occupied, layout.width, layout.height)
    if (!label) continue
    occupied.push(label)
    const { x: cx, y: cy } = label
    if (cy !== (y + endY) / 2 - 12) {
      ctx.beginPath(); ctx.moveTo((x + endX) / 2, (y + endY) / 2); ctx.lineTo(cx, cy)
      ctx.strokeStyle = '#9b7c55'; ctx.lineWidth = .7; ctx.stroke()
    }
    ctx.fillStyle = '#fffdf8'; ctx.fillRect(cx - width / 2, cy - 9, width, 18)
    ctx.fillStyle = '#765c3b'; ctx.fillText(text, cx, cy)
  }
}
