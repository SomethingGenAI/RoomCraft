import { useRef, useState } from 'react'
import { editableRects, moveItem, ownedRects, resizeHandles, resizeItem, resizeWall, roomSize } from '../model/room'
import { floorLayout } from '../drawing/floor'
import type { Rect, RoomDraft } from '../model/room'

type Point = { x: number; y: number }
type Drag = { room: RoomDraft; layout: ReturnType<typeof floorLayout>; start: Point; origin: Point; handle?: ReturnType<typeof resizeHandles>[number]; item?: Rect }

/** Pointer gestures create previews; the page owns validation and Update. */
export function usePlanPointer(room: RoomDraft, saved: RoomDraft, selected: string | undefined, onSelect: (id: string) => void, onPreview: (room: RoomDraft) => void) {
  const drag = useRef<Drag | null>(null)
  const [camera, setCamera] = useState({ room, x: 0, y: 0 })
  const origin = camera.room === room ? camera : { x: 0, y: 0 }
  function layoutFor(width: number) {
    const layout = floorLayout(saved, width)
    return { ...layout, left: layout.left + origin.x * layout.scale, top: layout.top + origin.y * layout.scale }
  }

  function point(event: React.PointerEvent<HTMLCanvasElement>, layout: Drag['layout']): Point {
    const bounds = event.currentTarget.getBoundingClientRect()
    return { x: ((event.clientX - bounds.left) * layout.width / bounds.width - layout.left) / layout.scale, y: ((event.clientY - bounds.top) * layout.height / bounds.height - layout.top) / layout.scale }
  }

  function start(event: React.PointerEvent<HTMLCanvasElement>) {
    const layout = layoutFor(Math.max(300, event.currentTarget.clientWidth)), at = point(event, layout)
    const handle = resizeHandles(room, selected).find(handle => Math.hypot(at.x - handle.x, at.y - handle.y) < 10 / layout.scale)
    const item = editableRects(room).find(item => at.x >= item.x_cm && at.x <= item.x_cm + item.w_cm && at.y >= item.y_cm && at.y <= item.y_cm + item.d_cm)
    if (!handle && !item) return
    const id = handle ? handle.id ?? '' : item?.id ?? ''
    if (id !== selected) setCamera({ room: saved, x: 0, y: 0 })
    onSelect(id)
    const source = id === selected || (!id && !selected) ? room : saved
    const movable = editableRects(source).some(piece => piece.id === id)
    if (!handle && !movable) return
    drag.current = { room: source, layout, start: at, origin, handle, item }
    event.currentTarget.setPointerCapture(event.pointerId)
  }

  function move(event: React.PointerEvent<HTMLCanvasElement>) {
    const current = drag.current
    if (!current) return
    const at = point(event, current.layout)
    const dx = Math.round(at.x - current.start.x), dy = Math.round(at.y - current.start.y)
    const { handle, item, room: source } = current
    if (handle?.wall !== undefined) {
      const [w, d] = roomSize(source), wall = handle.wall
      const next = resizeWall(source, wall, wall % 2 ? dx : dy)
      const [width, depth] = roomSize(next)
      setCamera({ room: next, x: current.origin.x + (wall === 3 ? w - width : 0), y: current.origin.y + (wall === 0 ? d - depth : 0) })
      onPreview(next)
    } else if (handle?.id) {
      const rect = [...ownedRects(source), ...source.keep_free_zones].find(item => item.id === handle.id)!
      const west = handle.corner === 0 || handle.corner === 3, north = handle.corner === 0 || handle.corner === 1
      const width = Math.max(1, rect.w_cm + (west ? -dx : dx)), depth = Math.max(1, rect.d_cm + (north ? -dy : dy))
      onPreview(resizeItem(source, rect.id, { ...rect, x_cm: west ? rect.x_cm + rect.w_cm - width : rect.x_cm, y_cm: north ? rect.y_cm + rect.d_cm - depth : rect.y_cm, w_cm: width, d_cm: depth }))
    } else if (item) onPreview(moveItem(source, item.id, item.x_cm + dx, item.y_cm + dy))
  }

  function end() { drag.current = null }
  function cancel() { if (drag.current) { onPreview(drag.current.room); setCamera({ room: drag.current.room, ...drag.current.origin }) }; end() }
  return { layoutFor, onPointerDown: start, onPointerMove: move, onPointerUp: end, onPointerCancel: cancel }
}
