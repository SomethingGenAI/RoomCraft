import { useLayoutEffect, useMemo, useState, type RefObject } from 'react'
import { roomSize, type RoomDraft } from '../pages/plan/model/room'

/** Keep the same scale for the team's floor drawing and the SVG control layer.
 * Only the viewport changes when the panel opens or the browser is resized. */
export function useSheet(viewport: RefObject<HTMLDivElement | null>, room: RoomDraft, zoom: number, measure: boolean) {
  const [size, setSize] = useState({ width: 640, height: 480 })
  useLayoutEffect(() => {
    const host = viewport.current!
    const resize = () => {
      const { clientWidth: width, clientHeight: height } = host
      if (width && height) setSize(old => old.width === width && old.height === height ? old : { width, height })
    }
    resize()
    if (!window.ResizeObserver) return
    const observer = new ResizeObserver(resize)
    observer.observe(host)
    return () => observer.disconnect()
  }, [viewport])

  const [w, d] = roomSize(room)
  const compact = size.height < 340 || size.width < 450
  const pad = measure && !compact ? 43 : compact ? 9 : 14
  const overhang = [0, 0, 0, 0]
  for (const o of room.openings) {
    if (o.kind === 'door' && o.swing === 'outward') overhang[o.wall] = o.width_cm
  }
  const [north, east, south, west] = overhang
  const labelHeight = measure && compact ? 26 : 0
  const span = w + east + west, depth = d + north + south
  const scale = Math.max(.02, Math.min((size.width - 2*pad)/span, (size.height - labelHeight - 2*pad)/depth)) * zoom
  const width = Math.max(size.width, Math.ceil(span*scale + 2*pad))
  const height = Math.max(size.height, Math.ceil(depth*scale + labelHeight + 2*pad))
  const left = (width - span*scale)/2 + west*scale
  const top = (height + labelHeight - depth*scale)/2 + north*scale
  useLayoutEffect(() => {
    const el = viewport.current!
    el.scrollTo?.((width - size.width)/2, (height - size.height)/2)
  }, [height, width, size, viewport])

  // Keep the high-DPI canvas intact while the user is typing in chat.
  return useMemo(() => ({ width, height, left, top, scale, compact }),
    [width, height, left, top, scale, compact])
}
