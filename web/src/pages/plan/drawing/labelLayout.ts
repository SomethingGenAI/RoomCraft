import { editableRects, roomSize, wallNames } from '../model/room'
import type { RoomDraft } from '../model/room'
import { roomElementList } from '../model/elements'
import { pieceDetails } from '../model/pieces'
import type { floorLayout } from './floor'

export type LabelBox = { x: number; y: number; width: number; height: number }
let textContext: CanvasRenderingContext2D | null = null

function textWidth(text: string) {
  textContext ??= document.createElement('canvas').getContext('2d')
  if (!textContext) return text.length * 7
  textContext.font = '500 11px system-ui'
  return textContext.measureText(text).width
}

export function labelsOverlap(a: LabelBox, b: LabelBox) {
  return Math.abs(a.x - b.x) * 2 < a.width + b.width + 8 && Math.abs(a.y - b.y) * 2 < a.height + b.height + 8
}

/** Use the nearest free row, keeping a four-pixel gap and staying on the canvas. */
export function placeLabel(label: LabelBox, occupied: LabelBox[], width: number, height: number): LabelBox {
  const x = Math.max(label.width / 2 + 4, Math.min(width - label.width / 2 - 4, label.x))
  const y = Math.max(label.height / 2 + 4, Math.min(height - label.height / 2 - 4, label.y))
  for (let offset = 0; offset < height; offset += label.height + 4) {
    for (const shift of offset ? [-offset, offset] : [0]) {
      const next = { ...label, x, y: y + shift }
      if (next.y - next.height / 2 < 4 || next.y + next.height / 2 > height - 4) continue
      if (occupied.every(other => !labelsOverlap(next, other))) return next
    }
  }
  return { ...label, x, y }
}

/** Share label positions between HTML editors and canvas distance annotations. */
export function dimensionTargets(room: RoomDraft, selected: string | undefined, layout: ReturnType<typeof floorLayout>) {
  const [width, depth] = roomSize(room)
  const { left, top, scale } = layout
  const right = left + width * scale, bottom = top + depth * scale
  const targets = [
    { id: 'wall-0', name: wallNames[0], x: (left + right) / 2, y: top - 30, value: width, vertical: false },
    { id: 'wall-1', name: wallNames[1], x: right + 30, y: (top + bottom) / 2, value: depth, vertical: true },
    { id: 'wall-2', name: wallNames[2], x: (left + right) / 2, y: bottom + 30, value: width, vertical: false },
    { id: 'wall-3', name: wallNames[3], x: left - 30, y: (top + bottom) / 2, value: depth, vertical: true },
  ].map(target => ({ ...target, text: `${(target.value / 100).toFixed(2)} m`, box: {
    x: target.x, y: target.y, width: target.vertical ? 20 : textWidth(`${(target.value / 100).toFixed(2)} m`) + 12,
    height: target.vertical ? textWidth(`${(target.value / 100).toFixed(2)} m`) + 12 : 20,
  } }))
  const selection = roomElementList(room).find(item => item.id === selected)
  const rect = editableRects(room).find(item => item.id === selected)
  if (rect && selection) {
    const details = pieceDetails(room, selection)
    const text = `${details.label} · ${details.width}${selection.kind === 'door' ? '' : ` × ${details.depth}`} cm`
    const box = placeLabel({ x: left + (rect.x_cm + rect.w_cm / 2) * scale, y: top + rect.y_cm * scale - 14,
      width: Math.min(textWidth(text) + 12, layout.width - 16), height: 20 }, targets.map(target => target.box), layout.width, layout.height)
    targets.push({ id: selection.id, name: details.label, x: box.x, y: box.y, value: details.width, vertical: false, text, box })
  }
  return targets
}
