import { useLayoutEffect, useRef } from 'react'
import { paint } from '../pages/plan/drawing/paint'
import { dimensionTargets } from '../pages/plan/drawing/labelLayout'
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
  useLayoutEffect(() => {
    paint(canvas.current!, room, selected, measure && layout.scale >= .55, grid, layout, true,
      { dimensions: measure && !layout.compact })
  }, [room, selected, measure, grid, layout])
  return <>
    <canvas aria-hidden ref={canvas}/>
    {measure && !layout.compact && dimensionTargets(room, selected, layout).filter(t => t.id.startsWith('wall-')).map(t =>
      <span className="rc-dimension" key={t.id} style={{ left: t.x, top: t.y,
        transform: `translate(-50%, -50%) rotate(${t.vertical ? -90 : 0}deg)` }}>{t.text}</span>
    )}
  </>
}
