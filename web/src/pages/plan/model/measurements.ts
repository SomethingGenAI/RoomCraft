import { editableRects, ownedRects, roomSize, wallRect } from './room'
import type { RoomDraft } from './room'

type Point = { x: number; y: number }
export type Distance = { side: string; from: Point; to: Point; cm: number }

/** Measure clear gaps to the closest wall, furniture, radiator or reserved area. */
export function itemDistances(room: RoomDraft, id?: string): Distance[] {
  const opening = room.openings.find(item => item.id === id)
  const item = opening ? { ...wallRect(room, opening.wall, opening.offset_cm, opening.width_cm, 0), id: opening.id } : editableRects(room).find(item => item.id === id)
  if (!item) return []
  const [w, d] = roomSize(room), x = item.x_cm, y = item.y_cm, right = x + item.w_cm, bottom = y + item.d_cm
  const others = [...ownedRects(room), ...room.obstacles, ...room.keep_free_zones.filter(zone => !zone.id.endsWith('_clearance'))].filter(other => other.id !== id)
  const acrossY = others.filter(other => other.y_cm < bottom && y < other.y_cm + other.d_cm)
  const acrossX = others.filter(other => other.x_cm < right && x < other.x_cm + other.w_cm)
  const cx = x + item.w_cm / 2, cy = y + item.d_cm / 2
  const leftItem = acrossY.filter(other => other.x_cm + other.w_cm <= x).sort((a, b) => b.x_cm + b.w_cm - a.x_cm - a.w_cm)[0]
  const rightItem = acrossY.filter(other => other.x_cm >= right).sort((a, b) => a.x_cm - b.x_cm)[0]
  const topItem = acrossX.filter(other => other.y_cm + other.d_cm <= y).sort((a, b) => b.y_cm + b.d_cm - a.y_cm - a.d_cm)[0]
  const bottomItem = acrossX.filter(other => other.y_cm >= bottom).sort((a, b) => a.y_cm - b.y_cm)[0]
  const leftEdge = leftItem ? leftItem.x_cm + leftItem.w_cm : 0, rightEdge = rightItem?.x_cm ?? w
  const topEdge = topItem ? topItem.y_cm + topItem.d_cm : 0, bottomEdge = bottomItem?.y_cm ?? d
  const acrossHeight = (other?: typeof item) => other ? (Math.max(y, other.y_cm) + Math.min(bottom, other.y_cm + other.d_cm)) / 2 : cy
  const acrossWidth = (other?: typeof item) => other ? (Math.max(x, other.x_cm) + Math.min(right, other.x_cm + other.w_cm)) / 2 : cx
  const ly = acrossHeight(leftItem), ry = acrossHeight(rightItem), tx = acrossWidth(topItem), bx = acrossWidth(bottomItem)
  return [
    { side: 'Left', from: { x: leftEdge, y: ly }, to: { x, y: ly }, cm: x - leftEdge },
    { side: 'Right', from: { x: right, y: ry }, to: { x: rightEdge, y: ry }, cm: rightEdge - right },
    { side: 'Top', from: { x: tx, y: topEdge }, to: { x: tx, y }, cm: y - topEdge },
    { side: 'Bottom', from: { x: bx, y: bottom }, to: { x: bx, y: bottomEdge }, cm: bottomEdge - bottom },
  ]
}
