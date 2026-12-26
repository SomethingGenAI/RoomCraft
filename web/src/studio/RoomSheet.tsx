import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { loadFurniture } from '../pages/plan/drawing/furniture'
import { paint } from '../pages/plan/drawing/paint'
import type { useSheet } from './useSheet'
import type { RoomDraft } from '../pages/plan/model/room'

type Props = {
  room: RoomDraft
  selected?: string
  measure: boolean
  grid: boolean
  layout: ReturnType<typeof useSheet>
}

/** Reuse the original walls, openings, grid and measurement engine. */
export function RoomSheet({ room, selected, measure, grid, layout }: Props) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const [loaded, setLoaded] = useState(false)
  useEffect(() => {
    let active = true
    void loadFurniture().then(() => { if (active) setLoaded(true) })
    return () => { active = false }
  }, [])
  useLayoutEffect(() => {
    paint(canvas.current!, room, selected, measure && layout.scale >= .55, grid, layout, true,
      { dimensions: measure && !layout.compact })
  }, [room, selected, measure, grid, layout, loaded])
  return <canvas aria-hidden ref={canvas}/>
}
