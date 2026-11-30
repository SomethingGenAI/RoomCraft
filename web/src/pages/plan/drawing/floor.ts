import { ownedRects, resizeHandles, roomSize, wallRect } from '../model/room'
import type { RoomDraft } from '../model/room'
import { drawFurniture, furnitureKind } from './furniture'

export function floorLayout(room: RoomDraft, width: number) {
  const [w, d] = roomSize(room)
  const height = Math.max(420, Math.min(640, width * 1.15))
  const scale = Math.min((width - 100) / w, (height - 110) / d)
  return { width, height, scale, left: (width - w * scale) / 2, top: (height - d * scale) / 2 + 8 }
}

/** Draw the draft in centimetres; canvas scaling is presentation only. */
export function drawFloor(ctx: CanvasRenderingContext2D, room: RoomDraft, width: number, selected?: string, layout = floorLayout(room, width)) {
  const [w, d] = roomSize(room)
  const { height, scale: s, left, top } = layout
  const X = (x: number) => left + x * s, Y = (y: number) => top + y * s
  function line(x: number, y: number, endX: number, endY: number, color = '#d9dadc', weight = 1) {
    ctx.beginPath(); ctx.moveTo(X(x), Y(y)); ctx.lineTo(X(endX), Y(endY))
    ctx.strokeStyle = color; ctx.lineWidth = weight; ctx.stroke()
  }
  function label(text: string, x: number, y: number, fill = '#55575c', background = '#f9f9fa') {
    ctx.font = '600 12px system-ui'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'
    const textWidth = ctx.measureText(text).width + 12
    ctx.fillStyle = background; ctx.beginPath(); ctx.roundRect(x - textWidth / 2, y - 10, textWidth, 20, 3); ctx.fill()
    ctx.fillStyle = fill; ctx.fillText(text, x, y)
  }
  ctx.clearRect(0, 0, width, height)
  ctx.fillStyle = '#fffefd'; ctx.fillRect(X(0), Y(0), w * s, d * s)
  for (let x = 20; x < w; x += 20) line(x, 0, x, d, x % 100 ? '#f0f0f1' : '#e5e6e8', .7)
  for (let y = 20; y < d; y += 20) line(0, y, w, y, y % 100 ? '#f0f0f1' : '#e5e6e8', .7)
  ctx.setLineDash([4, 4])
  for (const zone of room.keep_free_zones) {
    ctx.fillStyle = '#c9aa7920'; ctx.strokeStyle = '#baa17d'; ctx.lineWidth = 1
    ctx.fillRect(X(zone.x_cm), Y(zone.y_cm), zone.w_cm * s, zone.d_cm * s)
    ctx.strokeRect(X(zone.x_cm), Y(zone.y_cm), zone.w_cm * s, zone.d_cm * s)
  }
  ctx.setLineDash([])
  line(0, 0, w, 0, '#52555b', 5); line(w, 0, w, d, '#52555b', 5)
  line(w, d, 0, d, '#52555b', 5); line(0, d, 0, 0, '#52555b', 5)
  for (const opening of room.openings) {
    const span = wallRect(room, opening.wall, opening.offset_cm, opening.width_cm, 0)
    line(span.x_cm, span.y_cm, span.x_cm + span.w_cm, span.y_cm + span.d_cm, '#fffefd', 7)
    if (opening.kind === 'window') {
      line(span.x_cm, span.y_cm, span.x_cm + span.w_cm, span.y_cm + span.d_cm, '#b8deef', 7)
      line(span.x_cm, span.y_cm, span.x_cm + span.w_cm, span.y_cm + span.d_cm, '#6dacca', 1.5)
    } else {
      // Local x follows the wall clockwise; local y points into the room.
      const start = wallRect(room, opening.wall, opening.offset_cm, 0, 0), r = opening.width_cm * s
      ctx.save(); ctx.translate(X(start.x_cm), Y(start.y_cm)); ctx.rotate(opening.wall * Math.PI / 2)
      if (opening.hinge === 'end') { ctx.translate(r, 0); ctx.scale(-1, 1) }
      if (opening.swing === 'outward') ctx.scale(1, -1)
      ctx.beginPath(); ctx.moveTo(0, 0); ctx.arc(0, 0, r, 0, Math.PI / 2); ctx.closePath()
      ctx.fillStyle = '#eceef080'; ctx.fill()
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
    drawFurniture(ctx, kind, original.w_cm, original.d_cm); ctx.restore()
    if (selected === item.id) {
      ctx.strokeStyle = '#936c3d'; ctx.lineWidth = 2
      ctx.strokeRect(X(item.x_cm) - 2, Y(item.y_cm) - 2, item.w_cm * s + 4, item.d_cm * s + 4)
      label(`${original.w_cm} × ${original.d_cm} cm`, X(item.x_cm + item.w_cm / 2), Y(item.y_cm) - 15, '#fff', '#815b32')
    }
    if ((kind === 'bed' || kind === 'cabinet') && item.w_cm * s > 55 && item.d_cm * s > 40) {
      const name = kind === 'cabinet' ? item.label ?? 'Custom piece' : kind[0].toUpperCase() + kind.slice(1)
      const maxLetters = Math.max(4, Math.floor((item.w_cm * s - 16) / 7))
      label(name.length > maxLetters ? name.slice(0, maxLetters - 1) + '…' : name, X(item.x_cm + item.w_cm / 2), Y(item.y_cm + item.d_cm * .65))
    }
  }
  line(0, -30 / s, w, -30 / s); line(-30 / s, 0, -30 / s, d)
  for (const x of [0, w]) line(x, -35 / s, x, -25 / s)
  for (const y of [0, d]) line(-35 / s, y, -25 / s, y)
  label(`${(w / 100).toFixed(2)} m`, X(w / 2), top - 30)
  ctx.save(); ctx.translate(left - 30, Y(d / 2)); ctx.rotate(-Math.PI / 2)
  label(`${(d / 100).toFixed(2)} m`, 0, 0); ctx.restore()
  for (const handle of resizeHandles(room, selected)) {
    ctx.beginPath(); ctx.roundRect(X(handle.x) - 5, Y(handle.y) - 5, 10, 10, 3)
    ctx.fillStyle = '#fff'; ctx.fill(); ctx.strokeStyle = '#9497a1'; ctx.lineWidth = 1.3; ctx.stroke()
  }
}
