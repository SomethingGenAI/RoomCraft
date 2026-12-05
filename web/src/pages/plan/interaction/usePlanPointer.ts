import { useRef, useState } from 'react'
import { editableRects, elementAt, moveItem, ownedRects, resizeHandles, resizeItem, resizeWall, roomSize } from '../model/room'
import { floorLayout } from '../drawing/floor'
import type { Rect, RoomDraft } from '../model/room'
import { canvasPoint } from './canvasPoint'
import { snapToWalls } from './snapToWalls'

type Point = { x: number; y: number }
type Drag = {
  room: RoomDraft
  layout: ReturnType<typeof floorLayout>
  start: Point
  origin: Point
  handle?: ReturnType<typeof resizeHandles>[number]
  item?: Rect
  next?: RoomDraft
  pan?: Point
}

/** Preview a gesture, then keep it as one undoable edit on release. */
export function usePlanPointer(room: RoomDraft, saved: RoomDraft, selected: string | undefined, onSelect: (id: string) => void, onPreview: (room: RoomDraft) => void, onCommit: (room: RoomDraft) => void, furnitureOnly = false, locked: string[] = [], onTransfer?: (id: string, x: number, y: number) => boolean) {
  const drag = useRef<Drag | null>(null)
  const touches = useRef(new Map<number, Point>())
  const pinch = useRef<{ distance: number; zoom: number } | null>(null)
  const [view, setView] = useState({ zoom: 1, x: 0, y: 0 })
  const [panMode, setPanMode] = useState(false)
  const [camera, setCamera] = useState({ room, x: 0, y: 0 })
  const origin = camera.room === room ? camera : { x: 0, y: 0 }

  function layoutFor(width: number, height?: number) {
    const layout = floorLayout(drag.current?.room ?? saved, width, height)
    const scale = layout.scale * view.zoom
    return {
      ...layout, scale,
      left: width / 2 + (layout.left - width / 2) * view.zoom + origin.x * scale + view.x,
      top: layout.height / 2 + (layout.top - layout.height / 2) * view.zoom + origin.y * scale + view.y,
    }
  }

  function zoomTo(zoom: number) { if (Number.isFinite(zoom)) setView(previous => ({ ...previous, zoom: Math.max(.4, Math.min(3, zoom)) })) }
  function zoomBy(factor: number) { setView(previous => ({ ...previous, zoom: Math.max(.4, Math.min(3, previous.zoom * factor)) })) }
  function touchDistance() {
    const [a, b] = [...touches.current.values()]
    return Math.hypot(a.x - b.x, a.y - b.y)
  }

  function point(event: React.PointerEvent<HTMLCanvasElement>, layout: Drag['layout']): Point {
    return canvasPoint(event.clientX, event.clientY, event.currentTarget.getBoundingClientRect(), layout)
  }

  function start(event: React.PointerEvent<HTMLCanvasElement>) {
    if (event.button !== 0) return
    touches.current.set(event.pointerId, { x: event.clientX, y: event.clientY })
    event.currentTarget.setPointerCapture(event.pointerId)
    if (touches.current.size === 2) {
      cancel()
      pinch.current = { distance: touchDistance(), zoom: view.zoom }
      return
    }
    const layout = layoutFor(Math.max(120, event.currentTarget.clientWidth), event.currentTarget.clientHeight)
    const at = point(event, layout)
    if (panMode) {
      drag.current = { room, layout, start: { x: event.clientX, y: event.clientY }, origin, pan: { x: view.x, y: view.y } }
      return
    }
    const item = elementAt(room, at.x, at.y, 7 / layout.scale)
    const handle = furnitureOnly ? undefined : resizeHandles(room, selected).find(handle =>
      !(item && handle.wall !== undefined) && Math.hypot(at.x - handle.x, at.y - handle.y) < 10 / layout.scale)
    if (furnitureOnly && !room.owned_items.some(owned => owned.id === (handle?.id ?? item?.id))) { onSelect(''); return }
    if (!handle && !item) {
      onSelect('')
      return
    }
    const id = handle ? handle.id ?? '' : item?.id ?? ''
    if (id !== selected) setCamera({ room: saved, x: 0, y: 0 })
    onSelect(id)
    const source = id === selected || (!id && !selected) ? room : saved
    const movable = editableRects(source).some(piece => piece.id === id)
    if (!handle && !movable) return
    drag.current = { room: source, layout, start: at, origin, handle, item }
  }

  function move(event: React.PointerEvent<HTMLCanvasElement>) {
    if (touches.current.has(event.pointerId)) touches.current.set(event.pointerId, { x: event.clientX, y: event.clientY })
    if (pinch.current && touches.current.size === 2) {
      zoomTo(pinch.current.zoom * touchDistance() / Math.max(1, pinch.current.distance))
      return
    }
    const current = drag.current
    if (!current) return
    const pan = current.pan
    if (pan) {
      setView(previous => ({ ...previous, x: pan.x + event.clientX - current.start.x, y: pan.y + event.clientY - current.start.y }))
      return
    }
    const at = point(event, current.layout)
    const dx = Math.round(at.x - current.start.x), dy = Math.round(at.y - current.start.y)
    const { handle, item, room: source } = current
    if (item && locked.includes(item.id)) return
    if (handle?.wall !== undefined) {
      previewWall(current, handle.wall, dx, dy)
    } else if (handle?.id) {
      previewPiece(source, handle.id, handle.corner, dx, dy)
    } else if (item) {
      const snapped = snapToWalls(source, item, item.x_cm + dx, item.y_cm + dy, 8 / current.layout.scale)
      preview(moveItem(source, item.id, snapped.x, snapped.y))
    }
  }

  /** Compensate for the changed origin when dragging the top or left wall. */
  function previewWall(current: Drag, wall: number, dx: number, dy: number) {
    const [oldWidth, oldDepth] = roomSize(current.room)
    const next = resizeWall(current.room, wall, wall % 2 ? dx : dy)
    const [width, depth] = roomSize(next)
    setCamera({
      room: next,
      x: current.origin.x + (wall === 3 ? oldWidth - width : 0),
      y: current.origin.y + (wall === 0 ? oldDepth - depth : 0),
    })
    preview(next)
  }

  /** Keep the opposite corner fixed while resizing a piece. */
  function previewPiece(source: RoomDraft, id: string, corner: number | undefined, dx: number, dy: number) {
    const rect = [...ownedRects(source), ...source.keep_free_zones].find(item => item.id === id)!
    const west = corner === 0 || corner === 3
    const north = corner === 0 || corner === 1
    const width = Math.max(1, rect.w_cm + (west ? -dx : dx))
    const depth = Math.max(1, rect.d_cm + (north ? -dy : dy))
    preview(resizeItem(source, rect.id, {
      ...rect,
      x_cm: west ? rect.x_cm + rect.w_cm - width : rect.x_cm,
      y_cm: north ? rect.y_cm + rect.d_cm - depth : rect.y_cm,
      w_cm: width, d_cm: depth,
    }))
  }

  function preview(next: RoomDraft) {
    if (drag.current) drag.current.next = next
    onPreview(next)
  }
  function end(event: React.PointerEvent<HTMLCanvasElement>) {
    touches.current.delete(event.pointerId)
    pinch.current = null
    const current = drag.current
    if (current?.item && !current.pan && onTransfer?.(current.item.id, event.clientX, event.clientY)) {
      drag.current = null
      return
    }
    if (current?.next) onCommit(current.next)
    drag.current = null
  }
  function cancel() {
    if (drag.current) {
      onPreview(drag.current.room)
      setCamera({ room: drag.current.room, ...drag.current.origin })
    }
    drag.current = null
  }
  function fit() {
    setView({ zoom: 1, x: 0, y: 0 })
    setCamera({ room, x: 0, y: 0 })
  }
  function cancelPointer(event: React.PointerEvent<HTMLCanvasElement>) {
    cancel()
    touches.current.delete(event.pointerId)
    pinch.current = null
  }
  return { layoutFor, zoom: view.zoom, panMode, setPanMode, zoomTo, zoomBy, fit,
    onPointerDown: start, onPointerMove: move, onPointerUp: end, onPointerCancel: cancelPointer }
}
