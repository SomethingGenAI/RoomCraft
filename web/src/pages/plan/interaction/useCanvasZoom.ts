import { useEffect, useRef } from 'react'
import type { RefObject } from 'react'

/** Handle touchpad wheel and Safari pinch events without scrolling the page. */
export function useCanvasZoom(canvas: RefObject<HTMLCanvasElement | null>, zoom: number, zoomTo: (zoom: number) => void, zoomBy: (factor: number) => void) {
  const gestureZoom = useRef(1)

  useEffect(() => {
    const surface = canvas.current!.parentElement!

    function wheel(event: WheelEvent) {
      event.preventDefault()
      const units = event.deltaMode === 1 ? 16 : event.deltaMode === 2 ? surface.clientHeight : 1
      const sensitivity = event.ctrlKey ? .01 : .003
      zoomBy(Math.exp(-(event.deltaY || event.deltaX) * units * sensitivity))
    }

    function gesture(event: Event) {
      event.preventDefault()
      if (event.type === 'gesturestart') {
        gestureZoom.current = zoom
        return
      }
      const scale = (event as Event & { scale: number }).scale
      if (Number.isFinite(scale)) zoomTo(gestureZoom.current * scale)
    }

    surface.addEventListener('wheel', wheel, { passive: false, capture: true })
    surface.addEventListener('gesturestart', gesture, { passive: false })
    surface.addEventListener('gesturechange', gesture, { passive: false })
    return () => {
      surface.removeEventListener('wheel', wheel, true)
      surface.removeEventListener('gesturestart', gesture)
      surface.removeEventListener('gesturechange', gesture)
    }
  }, [canvas, zoom, zoomTo, zoomBy])
}
