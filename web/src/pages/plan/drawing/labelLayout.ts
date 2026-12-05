import { editableRects, resizeHandles, roomSize, wallNames } from '../model/room'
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

/** Screen-space footprints include selection handles, keeping annotations off the artwork. */
export function elementLabelObstacles(room: RoomDraft, layout: ReturnType<typeof floorLayout>, selected?: string): LabelBox[] {
  const { left, top, scale } = layout
  return [
    ...editableRects(room).map(rect => ({ x: left + (rect.x_cm + rect.w_cm / 2) * scale,
      y: top + (rect.y_cm + rect.d_cm / 2) * scale, width: Math.max(6, rect.w_cm * scale), height: Math.max(6, rect.d_cm * scale) })),
    ...resizeHandles(room, selected).map(handle => ({ x: left + handle.x * scale, y: top + handle.y * scale, width: 10, height: 10 })),
  ]
}

/** Prefer the nearest safe position. Omit an annotation when the viewport has no free space. */
export function placeLabel(label: LabelBox, occupied: LabelBox[], width: number, height: number): LabelBox | null {
  if (label.width > width - 8 || label.height > height - 8) return null
  const clampX = (x: number) => Math.max(label.width / 2 + 4, Math.min(width - label.width / 2 - 4, x))
  const clampY = (y: number) => Math.max(label.height / 2 + 4, Math.min(height - label.height / 2 - 4, y))
  const x = clampX(label.x), y = clampY(label.y)
  const xs = new Set([x, clampX(0), clampX(width)])
  const ys = new Set([y, clampY(0), clampY(height)])
  for (const other of occupied) {
    xs.add(clampX(other.x - (other.width + label.width) / 2 - 4))
    xs.add(clampX(other.x + (other.width + label.width) / 2 + 4))
    ys.add(clampY(other.y - (other.height + label.height) / 2 - 4))
    ys.add(clampY(other.y + (other.height + label.height) / 2 + 4))
  }
  const candidates = [...xs].flatMap(cx => [...ys].map(cy => ({ ...label, x: cx, y: cy })))
  candidates.sort((a, b) => Math.hypot(a.x - x, a.y - y) - Math.hypot(b.x - x, b.y - y) || a.y - b.y)
  return candidates.find(next => occupied.every(other => !labelsOverlap(next, other))) ?? null
}

/** Share label positions between HTML editors and canvas distance annotations. */
export function dimensionTargets(room: RoomDraft, selected: string | undefined, layout: ReturnType<typeof floorLayout>, editing = '') {
  const [width, depth] = roomSize(room)
  const { left, top, scale } = layout
  const right = left + width * scale, bottom = top + depth * scale
  const obstacles = elementLabelObstacles(room, layout, selected)
  const targets: Array<{ id: string; name: string; x: number; y: number; value: number; vertical: boolean; text: string; box: LabelBox }> = []
  const selection = roomElementList(room).find(item => item.id === selected)
  const rect = editableRects(room).find(item => item.id === selected)
  const details = selection ? pieceDetails(room, selection) : null
  // Keep the name attached to its own piece, even in a crowded room.
  const nameBox = rect && details ? {
    x: left + (rect.x_cm + rect.w_cm / 2) * scale, y: top + rect.y_cm * scale - 20,
    width: Math.min(textWidth(details.label) + 12, layout.width - 16), height: 20,
  } : null
  const anchored = nameBox && editing !== selected ? [nameBox] : []
  const walls = [
    { id: 'wall-0', name: wallNames[0], x: (left + right) / 2, y: top - 30, value: width, vertical: false },
    { id: 'wall-1', name: wallNames[1], x: right + 30, y: (top + bottom) / 2, value: depth, vertical: true },
    { id: 'wall-2', name: wallNames[2], x: (left + right) / 2, y: bottom + 30, value: width, vertical: false },
    { id: 'wall-3', name: wallNames[3], x: left - 30, y: (top + bottom) / 2, value: depth, vertical: true },
  ]
  for (const target of walls) {
    const text = `${(target.value / 100).toFixed(2)} m`
    const box = placeLabel({ x: target.x, y: target.y,
      width: editing === target.id ? 140 : target.vertical ? 20 : textWidth(text) + 12,
      height: editing === target.id ? 40 : target.vertical ? textWidth(text) + 12 : 20,
    }, [...obstacles, ...anchored, ...targets.map(target => target.box)], layout.width, layout.height)
    if (box) targets.push({ ...target, x: box.x, y: box.y, text, box })
  }
  if (rect && selection && details && nameBox) {
    const box = editing === selection.id ? placeLabel({ ...nameBox,
      width: selection.kind === 'door' ? 140 : 230, height: 40,
    }, [...obstacles, ...targets.map(target => target.box)], layout.width, layout.height) : nameBox
    if (box) targets.push({ id: selection.id, name: details.label, x: box.x, y: box.y, value: details.width, vertical: false, text: details.label, box })
  }
  return targets
}
