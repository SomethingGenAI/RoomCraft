import { useLayoutEffect, useMemo, useState, type RefObject } from 'react'
import { flushSync } from 'react-dom'
import { roomSize, type RoomDraft } from '../pages/plan/model/room'

const printSize = { width: 610, height: 340 }

/** Keep the same scale for the team's floor drawing and the SVG control layer.
 * Only the viewport changes when the panel opens or the browser is resized. */
export function useSheet(viewport: RefObject<HTMLDivElement | null>, room: RoomDraft, zoom: number, measure: boolean) {
  const [screen, setSize] = useState({ width: 640, height: 480 })
  const [printing, setPrinting] = useState(false)
  const size = printing ? printSize : screen
  useLayoutEffect(() => {
    // Print snapshots the canvas immediately. Fit it to paper before that
    // snapshot rather than scaling a possibly zoomed, phone-sized bitmap.
    const start = () => flushSync(() => setPrinting(true))
    const end = () => setPrinting(false)
    window.addEventListener('beforeprint', start)
    window.addEventListener('afterprint', end)
    return () => {
      window.removeEventListener('beforeprint', start)
      window.removeEventListener('afterprint', end)
    }
  }, [])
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
  let swing = 0
  for (const o of room.openings) {
    if (o.kind === 'door' && o.swing === 'outward') swing = Math.max(swing, o.width_cm)
  }
  const labelHeight = measure && compact ? 26 : 0
  // Use the dimension margins for an outside door swing. Reserve equal space
  // on all sides so turning a corner never pans or rescales the room.
  const fit = (available: number, roomSpan: number) => Math.min(
    (available-2*pad)/roomSpan, (available-18)/(roomSpan+2*swing))
  const scale = Math.max(.02, Math.min(fit(size.width,w), fit(size.height-labelHeight,d))) * (printing ? 1 : zoom)
  const margin = Math.max(pad, 9+swing*scale)
  // At fit, fractional pixels must not create a scrollable 1px edge.
  const width = Math.max(size.width, Math.round(w*scale + 2*margin))
  const height = Math.max(size.height, Math.round(d*scale + labelHeight + 2*margin))
  const left = (width-w*scale)/2
  const top = (height+labelHeight-d*scale)/2
  useLayoutEffect(() => {
    const el = viewport.current!
    el.scrollTo?.((width - size.width)/2, (height - size.height)/2)
  }, [height, width, size, viewport])

  // Keep the high-DPI canvas intact while the user is typing in chat.
  return useMemo(() => ({ width, height, left, top, scale, compact }),
    [width, height, left, top, scale, compact])
}
