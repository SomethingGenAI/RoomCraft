import type { floorLayout } from '../drawing/floor'

/** Convert pointer/drop coordinates to centimetres using the displayed layout. */
export function canvasPoint(clientX: number, clientY: number, bounds: DOMRect, layout: ReturnType<typeof floorLayout>) {
  return {
    x: ((clientX - bounds.left) * layout.width / bounds.width - layout.left) / layout.scale,
    y: ((clientY - bounds.top) * layout.height / bounds.height - layout.top) / layout.scale,
  }
}
