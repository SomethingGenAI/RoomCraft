import { editableRects, ownedRects, resizeHandles, roomSize, wallRect } from '../model/room'
import type { RoomDraft } from '../model/room'
import { drawFurniture, drawRadiator, furnitureKind } from './furniture'
import { drawOakFloor } from './materials'
import { roomIssues } from '../model/validation'
import { clearanceFields, hasClearances } from '../../furnish/cataloguePreview'

export function floorLayout(room: RoomDraft, width: number, availableHeight?: number) {
  const [w, d] = roomSize(room)
  const height = availableHeight ?? Math.max(420, Math.min(640, width * 1.15))
  const scale = Math.min((width - 100) / w, (height - 96) / d)
  return { width, height, scale, left: (width - w * scale) / 2, top: (height - d * scale) / 2 + 8 }
}

/** Draw the draft in centimetres; canvas scaling is presentation only. */
export function drawFloor(ctx: CanvasRenderingContext2D, room: RoomDraft, width: number, selected?: string, layout = floorLayout(room, width), grid = true, furnitureOnly = false) {
  const [w, d] = roomSize(room)
  const invalid = new Set(roomIssues(room).flatMap(issue => issue.ids))
  const { height, scale: s, left, top } = layout
  const X = (x: number) => left + x * s, Y = (y: number) => top + y * s
  function line(x: number, y: number, endX: number, endY: number, color = '#d9dadc', weight = 1) {
    ctx.beginPath(); ctx.moveTo(X(x), Y(y)); ctx.lineTo(X(endX), Y(endY))
    ctx.strokeStyle = color; ctx.lineWidth = weight; ctx.stroke()
  }
  ctx.clearRect(0, 0, width, height)
  ctx.save(); ctx.translate(left, top); ctx.scale(s, s)
  drawOakFloor(ctx, w, d); ctx.restore()
  if (grid) {
    for (let x = 20; x < w; x += 20) line(x, 0, x, d, x % 100 ? '#e5dfd6' : '#d5cdc1', .7)
    for (let y = 20; y < d; y += 20) line(0, y, w, y, y % 100 ? '#e5dfd6' : '#d5cdc1', .7)
  }
  ctx.setLineDash([4, 4])
  for (const zone of room.keep_free_zones) {
    const clearance = zone.id.endsWith('_clearance')
    ctx.fillStyle = invalid.has(zone.id) ? '#d85b5b50' : clearance ? '#f7eddda6' : '#f3c6bdb0'
    ctx.strokeStyle = invalid.has(zone.id) ? '#b43f3f' : clearance ? '#bca074' : '#a34f45'
    ctx.lineWidth = clearance ? .8 : 1.8
    ctx.fillRect(X(zone.x_cm), Y(zone.y_cm), zone.w_cm * s, zone.d_cm * s)
    ctx.strokeRect(X(zone.x_cm), Y(zone.y_cm), zone.w_cm * s, zone.d_cm * s)
    if (!clearance) {
      ctx.save(); ctx.beginPath(); ctx.rect(X(zone.x_cm), Y(zone.y_cm), zone.w_cm * s, zone.d_cm * s); ctx.clip()
      ctx.setLineDash([]); ctx.strokeStyle = invalid.has(zone.id) ? '#b43f3f70' : '#a34f4570'; ctx.lineWidth = 1
      for (let offset = -zone.d_cm * s; offset < zone.w_cm * s; offset += 9) {
        const x = X(zone.x_cm) + offset, y = Y(zone.y_cm), height = zone.d_cm * s
        ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x + height, y + height); ctx.stroke()
      }
      ctx.restore()
    }
  }
  ctx.setLineDash([])
  ctx.save(); ctx.shadowColor = '#30271e35'; ctx.shadowBlur = 8; ctx.shadowOffsetY = 3
  ctx.strokeStyle = '#3b3d40'; ctx.lineWidth = 9; ctx.lineJoin = 'round'
  ctx.strokeRect(X(0), Y(0), w * s, d * s); ctx.restore()
  for (const opening of room.openings) {
    const span = wallRect(room, opening.wall, opening.offset_cm, opening.width_cm, 0)
    line(span.x_cm, span.y_cm, span.x_cm + span.w_cm, span.y_cm + span.d_cm, '#f8f9fc', 11)
    if (opening.kind === 'window') {
      const start = wallRect(room, opening.wall, opening.offset_cm, 0, 0)
      const warning = invalid.has(opening.id) || invalid.has(`${opening.id}_clearance`)
      ctx.save(); ctx.translate(X(start.x_cm), Y(start.y_cm)); ctx.rotate(opening.wall * Math.PI / 2)
      const length = opening.width_cm * s
      // Illustrative frame projects outward so the glass stays visible beside radiators.
      // Its display thickness does not change the measured opening or clearance.
      const frameTop = -19, frameDepth = 24, inset = Math.min(4, length / 8)
      ctx.shadowColor = '#263d5040'; ctx.shadowBlur = 3; ctx.shadowOffsetY = 1
      ctx.fillStyle = '#f9faf7'; ctx.strokeStyle = warning ? '#b43f3f' : '#596d7b'; ctx.lineWidth = 1.8
      ctx.beginPath(); ctx.roundRect(0, frameTop, length, frameDepth, 1.5); ctx.fill(); ctx.stroke()
      ctx.shadowBlur = 0; ctx.shadowOffsetY = 0
      const paneCount = length >= 35 ? 2 : 1
      const paneWidth = Math.max(0, (length - inset * (paneCount + 1)) / paneCount)
      const glass = ctx.createLinearGradient(0, frameTop + 4, 0, 1)
      glass.addColorStop(0, '#7db7d2'); glass.addColorStop(1, '#c2e2ee')
      for (let pane = 0; pane < paneCount; pane++) {
        const x = inset + pane * (paneWidth + inset)
        ctx.fillStyle = glass; ctx.fillRect(x, frameTop + 4, paneWidth, 16)
        ctx.strokeStyle = '#6e9aaf'; ctx.lineWidth = .8; ctx.strokeRect(x, frameTop + 4, paneWidth, 16)
        ctx.save(); ctx.beginPath(); ctx.rect(x, frameTop + 4, paneWidth, 16); ctx.clip()
        ctx.strokeStyle = '#ffffff88'; ctx.lineWidth = 3
        ctx.beginPath(); ctx.moveTo(x + paneWidth * .28, frameTop + 18); ctx.lineTo(x + paneWidth * .28 + 12, frameTop + 6); ctx.stroke()
        ctx.restore()
      }
      ctx.fillStyle = '#d7dee0'; ctx.fillRect(1, 3, Math.max(0, length - 2), 2)
      ctx.restore()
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
      ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(0, r); ctx.lineWidth = 3; ctx.strokeStyle = '#4b4b4b'; ctx.stroke(); ctx.restore()
    }
  }
  for (const radiator of room.obstacles) {
    ctx.save(); ctx.translate(X(radiator.x_cm), Y(radiator.y_cm))
    drawRadiator(ctx, radiator.w_cm * s, radiator.d_cm * s); ctx.restore()
  }
  for (const item of ownedRects(room)) {
    if (item.id !== selected) continue
    const original = room.owned_items.find(owned => owned.id === item.id)!
    if (!hasClearances(original)) continue
    ctx.setLineDash([4, 4]); ctx.fillStyle = '#f7eddda6'; ctx.strokeStyle = '#bca074'; ctx.lineWidth = .8
    // Local front/left/back/right rotate with the footprint. Drawing does not decide fit.
    for (const [side, field] of clearanceFields.entries()) {
      const distance = original[field]!
      if (!distance) continue
      const direction = ((original.placement?.rotation ?? 0) + side * 90) % 360
      const [x, y, width, depth] = {
        0: [item.x_cm, item.y_cm + item.d_cm, item.w_cm, distance],
        90: [item.x_cm - distance, item.y_cm, distance, item.d_cm],
        180: [item.x_cm, item.y_cm - distance, item.w_cm, distance],
        270: [item.x_cm + item.w_cm, item.y_cm, distance, item.d_cm],
      }[direction as 0 | 90 | 180 | 270]
      ctx.fillRect(X(x), Y(y), width * s, depth * s)
      ctx.strokeRect(X(x), Y(y), width * s, depth * s)
    }
    ctx.setLineDash([])
  }
  for (const item of ownedRects(room)) {
    const original = room.owned_items.find(owned => owned.id === item.id)!, kind = furnitureKind(`${item.id} ${item.label}`)
    ctx.save(); ctx.translate(X(item.x_cm + item.w_cm / 2), Y(item.y_cm + item.d_cm / 2))
    ctx.rotate((original.placement?.rotation ?? 0) * Math.PI / 180); ctx.scale(s, s)
    ctx.translate(-original.w_cm / 2, -original.d_cm / 2); ctx.lineWidth = 1.2 / s
    ctx.save(); ctx.shadowColor = '#50391f40'; ctx.shadowBlur = 4; ctx.shadowOffsetY = 2
    drawFurniture(ctx, kind, original.w_cm, original.d_cm, room.piece_shapes?.[item.id]); ctx.restore()
    if (item.id === selected) {
      drawAccessSides(ctx, original.w_cm, original.d_cm, s, room.owned_item_info?.[item.id]?.access_sides ?? [], kind !== 'plant')
    }
    ctx.restore()
  }
  for (const rect of editableRects(room)) {
    if (room.openings.some(opening => opening.id === rect.id)) continue
    if (!invalid.has(rect.id) && !invalid.has(`${rect.id}_clearance`)) continue
    ctx.fillStyle = '#d85b5b50'; ctx.strokeStyle = '#b43f3f'; ctx.lineWidth = 2
    ctx.beginPath(); ctx.roundRect(X(rect.x_cm), Y(rect.y_cm), Math.max(6, rect.w_cm * s), Math.max(6, rect.d_cm * s), 2)
    ctx.fill(); ctx.stroke()
  }
  for (const item of ownedRects(room)) {
    if (item.id === selected) {
      ctx.strokeStyle = '#6946e6'; ctx.lineWidth = 2
      ctx.strokeRect(X(item.x_cm), Y(item.y_cm), item.w_cm * s, item.d_cm * s)
    }
  }
  for (const y of [-30 / s, d + 30 / s]) {
    line(0, y, w, y)
    for (const x of [0, w]) line(x, y - 5 / s, x, y + 5 / s)
  }
  for (const x of [-30 / s, w + 30 / s]) {
    line(x, 0, x, d)
    for (const y of [0, d]) line(x - 5 / s, y, x + 5 / s, y)
  }
  for (const handle of furnitureOnly ? [] : resizeHandles(room, selected)) {
    ctx.beginPath(); ctx.roundRect(X(handle.x) - 5, Y(handle.y) - 5, 10, 10, 3)
    ctx.fillStyle = '#fff'; ctx.fill(); ctx.strokeStyle = '#9497a1'; ctx.lineWidth = 1.3; ctx.stroke()
  }
}


/** Draw feedback in the item's local frame, so the marks rotate with the furniture. */
function drawAccessSides(ctx: CanvasRenderingContext2D, width: number, depth: number, scale: number, sides: readonly string[], showFront: boolean) {
  const edges = {
    front: [width / 4, depth, width * .75, depth],
    left: [0, depth / 4, 0, depth * .75],
    back: [width / 4, 0, width * .75, 0],
    right: [width, depth / 4, width, depth * .75],
  }
  ctx.strokeStyle = ctx.fillStyle = '#075f9e'
  ctx.lineWidth = 3 / scale
  ctx.lineCap = 'round'
  ctx.beginPath()
  for (const [side, [x0, y0, x1, y1]] of Object.entries(edges)) {
    if (!sides.includes(side)) continue
    ctx.moveTo(x0, y0)
    ctx.lineTo(x1, y1)
  }
  ctx.stroke()

  if (!showFront) return
  const size = Math.min(6 / scale, width / 5, depth / 5)
  ctx.beginPath()
  ctx.moveTo(width / 2, depth - size / 2)
  ctx.lineTo(width / 2 - size, depth - size * 2)
  ctx.lineTo(width / 2 + size, depth - size * 2)
  ctx.closePath()
  ctx.fill()
}
