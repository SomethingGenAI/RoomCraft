import { editableRects, ownedRects, resizeHandles, roomSize, wallRect } from '../model/room'
import type { RoomDraft } from '../model/room'
import { drawFurniture, furnitureKind } from './furniture'
import { roomIssues } from '../model/validation'
import { slopeArea } from '../model/slopes'

export function floorLayout(room: RoomDraft, width: number, availableHeight?: number) {
  const [w, d] = roomSize(room)
  const height = availableHeight ?? Math.max(420, Math.min(640, width * 1.15))
  const scale = Math.min((width - 100) / w, (height - 96) / d)
  return { width, height, scale, left: (width - w * scale) / 2, top: (height - d * scale) / 2 + 8 }
}

/** Draw the draft in centimetres; canvas scaling is presentation only. */
export function drawFloor(ctx: CanvasRenderingContext2D, room: RoomDraft, width: number, selected?: string, layout = floorLayout(room, width), grid = true) {
  const [w, d] = roomSize(room)
  const invalid = new Set(roomIssues(room).flatMap(issue => issue.ids))
  const { height, scale: s, left, top } = layout
  const X = (x: number) => left + x * s, Y = (y: number) => top + y * s
  function line(x: number, y: number, endX: number, endY: number, color = '#d9dadc', weight = 1) {
    ctx.beginPath(); ctx.moveTo(X(x), Y(y)); ctx.lineTo(X(endX), Y(endY))
    ctx.strokeStyle = color; ctx.lineWidth = weight; ctx.stroke()
  }
  ctx.clearRect(0, 0, width, height)
  ctx.fillStyle = '#fffefd'; ctx.fillRect(X(0), Y(0), w * s, d * s)
  if (grid) {
    for (let x = 20; x < w; x += 20) line(x, 0, x, d, x % 100 ? '#e5dfd6' : '#d5cdc1', .7)
    for (let y = 20; y < d; y += 20) line(0, y, w, y, y % 100 ? '#e5dfd6' : '#d5cdc1', .7)
  }
  // Sloped ceilings: darker at the low knee wall, fading to where the ceiling is full height.
  for (const zone of room.sloped_zones) {
    const area = slopeArea(room, zone)
    if (area.w_cm <= 0 || area.d_cm <= 0) continue
    const [x0, y0, x1, y1] = [X(area.x_cm), Y(area.y_cm), X(area.x_cm + area.w_cm), Y(area.y_cm + area.d_cm)]
    const [fromX, fromY, toX, toY] = [[x0, y0, x0, y1], [x1, y0, x0, y0], [x0, y1, x0, y0], [x0, y0, x1, y0]][zone.wall] ?? [x0, y0, x0, y1]
    const shade = ctx.createLinearGradient(fromX, fromY, toX, toY)
    const tint = invalid.has(zone.id) ? '216, 91, 91' : '120, 132, 150'
    shade.addColorStop(0, `rgba(${tint}, .26)`); shade.addColorStop(1, `rgba(${tint}, .03)`)
    ctx.fillStyle = shade; ctx.fillRect(x0, y0, x1 - x0, y1 - y0)
    // Dashed line where the ceiling reaches full height (inner edge of the sloped area).
    const edge = [[0, area.d_cm, area.w_cm, area.d_cm], [0, 0, 0, area.d_cm], [0, 0, area.w_cm, 0], [area.w_cm, 0, area.w_cm, area.d_cm]][zone.wall]
    if (edge) {
      ctx.save(); ctx.setLineDash([5, 4])
      line(area.x_cm + edge[0], area.y_cm + edge[1], area.x_cm + edge[2], area.y_cm + edge[3], '#8a93a3', 1)
      ctx.restore()
    }
    ctx.save()
    ctx.font = '600 10px system-ui, sans-serif'; ctx.fillStyle = '#5d6673'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'
    const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2
    ctx.translate(cx, cy)
    if (zone.wall % 2 === 1) ctx.rotate(-Math.PI / 2)
    ctx.fillText(`Sloped ceiling · ${zone.low_height_cm} cm at wall`, 0, 0)
    ctx.restore()
  }
  ctx.setLineDash([4, 4])
  for (const zone of room.keep_free_zones) {
    ctx.fillStyle = invalid.has(zone.id) ? '#d85b5b50' : '#f7eddda6'; ctx.strokeStyle = '#bca074'; ctx.lineWidth = .8
    ctx.fillRect(X(zone.x_cm), Y(zone.y_cm), zone.w_cm * s, zone.d_cm * s)
    ctx.strokeRect(X(zone.x_cm), Y(zone.y_cm), zone.w_cm * s, zone.d_cm * s)
    if (!zone.id.endsWith('_clearance')) {
      ctx.save(); ctx.beginPath(); ctx.rect(X(zone.x_cm), Y(zone.y_cm), zone.w_cm * s, zone.d_cm * s); ctx.clip()
      ctx.setLineDash([]); ctx.strokeStyle = '#c6a57588'; ctx.lineWidth = .7
      for (let offset = -zone.d_cm * s; offset < zone.w_cm * s; offset += 7) {
        const x = X(zone.x_cm) + offset, y = Y(zone.y_cm), height = zone.d_cm * s
        ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x + height, y + height); ctx.stroke()
      }
      ctx.restore()
    }
  }
  ctx.setLineDash([])
  line(0, 0, w, 0, '#52555b', 5); line(w, 0, w, d, '#52555b', 5)
  line(w, d, 0, d, '#52555b', 5); line(0, d, 0, 0, '#52555b', 5)
  for (const opening of room.openings) {
    const span = wallRect(room, opening.wall, opening.offset_cm, opening.width_cm, 0)
    line(span.x_cm, span.y_cm, span.x_cm + span.w_cm, span.y_cm + span.d_cm, '#fffefd', 7)
    if (opening.kind === 'window') {
      line(span.x_cm, span.y_cm, span.x_cm + span.w_cm, span.y_cm + span.d_cm, invalid.has(opening.id) || invalid.has(`${opening.id}_clearance`) ? '#d96868' : '#b8deef', 7)
      line(span.x_cm, span.y_cm, span.x_cm + span.w_cm, span.y_cm + span.d_cm, '#6dacca', 1.5)
    } else {
      // Local x follows the wall clockwise; local y points into the room.
      const start = wallRect(room, opening.wall, opening.offset_cm, 0, 0), r = opening.width_cm * s
      ctx.save(); ctx.translate(X(start.x_cm), Y(start.y_cm)); ctx.rotate(opening.wall * Math.PI / 2)
      if (opening.hinge === 'end') { ctx.translate(r, 0); ctx.scale(-1, 1) }
      if (opening.swing === 'outward') ctx.scale(1, -1)
      ctx.beginPath(); ctx.moveTo(0, 0); ctx.arc(0, 0, r, 0, Math.PI / 2); ctx.closePath()
      ctx.fillStyle = invalid.has(opening.id) ? '#d85b5b50' : '#eceef080'; ctx.fill()
      ctx.beginPath(); ctx.arc(0, 0, r, 0, Math.PI / 2)
      ctx.strokeStyle = '#9b9da3'; ctx.lineWidth = 1; ctx.setLineDash([4, 3]); ctx.stroke(); ctx.setLineDash([])
      ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(0, r); ctx.lineWidth = 2; ctx.stroke(); ctx.restore()
    }
  }
  for (const radiator of room.obstacles) {
    ctx.fillStyle = '#f5dcc8'; ctx.strokeStyle = '#cca588'; ctx.lineWidth = 1
    ctx.beginPath(); ctx.roundRect(X(radiator.x_cm), Y(radiator.y_cm), radiator.w_cm * s, radiator.d_cm * s, 2); ctx.fill(); ctx.stroke()
    const horizontal = radiator.w_cm >= radiator.d_cm
    for (let rib = 5; rib < (horizontal ? radiator.w_cm : radiator.d_cm) - 2; rib += 7) {
      const x = radiator.x_cm, y = radiator.y_cm
      if (horizontal) line(x + rib, y + 2, x + rib, y + radiator.d_cm - 2, '#cda78b', .8)
      else line(x + 2, y + rib, x + radiator.w_cm - 2, y + rib, '#cda78b', .8)
    }
  }
  for (const item of ownedRects(room)) {
    const original = room.owned_items.find(owned => owned.id === item.id)!, kind = furnitureKind(`${item.id} ${item.label}`)
    ctx.save(); ctx.translate(X(item.x_cm + item.w_cm / 2), Y(item.y_cm + item.d_cm / 2))
    ctx.rotate((original.placement?.rotation ?? 0) * Math.PI / 180); ctx.scale(s, s)
    ctx.translate(-original.w_cm / 2, -original.d_cm / 2); ctx.lineWidth = 1.2 / s
    drawFurniture(ctx, kind, original.w_cm, original.d_cm, room.piece_shapes?.[item.id]); ctx.restore()
  }
  for (const rect of editableRects(room)) {
    if (room.openings.some(opening => opening.id === rect.id)) continue
    if (!invalid.has(rect.id) && !invalid.has(`${rect.id}_clearance`)) continue
    ctx.fillStyle = '#d85b5b50'; ctx.strokeStyle = '#b43f3f'; ctx.lineWidth = 2
    ctx.beginPath(); ctx.roundRect(X(rect.x_cm), Y(rect.y_cm), Math.max(6, rect.w_cm * s), Math.max(6, rect.d_cm * s), 2)
    ctx.fill(); ctx.stroke()
  }
  for (const y of [-30 / s, d + 30 / s]) {
    line(0, y, w, y)
    for (const x of [0, w]) line(x, y - 5 / s, x, y + 5 / s)
  }
  for (const x of [-30 / s, w + 30 / s]) {
    line(x, 0, x, d)
    for (const y of [0, d]) line(x - 5 / s, y, x + 5 / s, y)
  }
  for (const handle of resizeHandles(room, selected)) {
    ctx.beginPath(); ctx.roundRect(X(handle.x) - 5, Y(handle.y) - 5, 10, 10, 3)
    ctx.fillStyle = '#fff'; ctx.fill(); ctx.strokeStyle = '#9497a1'; ctx.lineWidth = 1.3; ctx.stroke()
  }
}
