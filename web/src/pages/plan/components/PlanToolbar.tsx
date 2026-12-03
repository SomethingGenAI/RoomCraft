import { useEffect, useRef } from 'react'
import type { ComponentProps } from 'react'
import { PlanIcon } from './PlanIcon'

export type PlanView = '2d' | '3d'

type Props = {
  view: PlanView; onView: (view: PlanView) => void
  zoom: number; panMode: boolean; grid: boolean; measurements: boolean
  canUndo: boolean; canRedo: boolean
  onZoom: (zoom: number) => void; onPan: (active: boolean) => void
  onUndo: () => void; onRedo: () => void; onFit: () => void
  onGrid: () => void; onMeasurements: () => void
}

function ToolButton({ label, icon, ...props }: ComponentProps<'button'> & { label: string; icon: ComponentProps<typeof PlanIcon>['name'] }) {
  return <button {...props} type="button" title={label} aria-label={label}><PlanIcon name={icon} /></button>
}

/** Apply typed percentages on Enter or blur; gestures keep the value in sync. */
function ZoomInput({ zoom, onChange }: { zoom: number; onChange: (zoom: number) => void }) {
  const input = useRef<HTMLInputElement>(null)
  useEffect(() => {
    if (input.current) input.current.value = `${Math.round(zoom * 100)}%`
  }, [zoom])

  function apply(element: HTMLInputElement) {
    const percent = Number(element.value.trim().replace(/%$/, '').replace(',', '.'))
    const next = Number.isFinite(percent) && percent > 0 ? Math.max(40, Math.min(300, percent)) : zoom * 100
    element.value = `${Math.round(next)}%`
    onChange(next / 100)
  }

  return <input ref={input} className="zoom-input" aria-label="Zoom" inputMode="decimal"
    defaultValue={`${Math.round(zoom * 100)}%`} onBlur={event => apply(event.currentTarget)}
    onKeyDown={event => { if (event.key === 'Enter') event.currentTarget.blur() }} />
}

export function PlanToolbar({ view, onView, zoom, panMode, grid, measurements, canUndo, canRedo, onZoom, onPan, onUndo, onRedo, onFit, onGrid, onMeasurements }: Props) {
  // 2D canvas tools have no meaning in the 3D view; undo and redo still apply to the room.
  const flat = view === '3d'
  return (
    <div className="canvas-toolbar" role="toolbar" aria-label="Floor plan tools">
      <div className="canvas-tools">
        <ToolButton label="Select and move" icon="select" aria-pressed={!panMode} disabled={flat} onClick={() => onPan(false)} />
        <ToolButton label="Pan canvas" icon="hand" aria-pressed={panMode} disabled={flat} onClick={() => onPan(!panMode)} />
        <ToolButton label="Undo" icon="undo" disabled={!canUndo} onClick={onUndo} />
        <ToolButton label="Redo" icon="redo" disabled={!canRedo} onClick={onRedo} />
      </div>
      <div className="view-switch" role="group" aria-label="Plan view">
        <button type="button" aria-pressed={view === '2d'} title="2D plan" onClick={() => onView('2d')}><PlanIcon name="floorplan" />2D</button>
        <button type="button" aria-pressed={view === '3d'} title="3D view" onClick={() => onView('3d')}><PlanIcon name="cube" />3D</button>
      </div>
      <div className="canvas-tools">
        <ToolButton label="Zoom out" disabled={flat} icon="minus" onClick={() => onZoom(zoom - .15)} />
        {!flat && <ZoomInput zoom={zoom} onChange={onZoom} />}
        <ToolButton label="Zoom in" disabled={flat} icon="plus" onClick={() => onZoom(zoom + .15)} />
        <ToolButton label="Fit to view" disabled={flat} icon="fit" onClick={onFit} />
        <ToolButton label="Grid" disabled={flat} icon="grid" aria-pressed={grid} onClick={onGrid} />
        <ToolButton label="Measurements" disabled={flat} icon="measure" aria-pressed={measurements} onClick={onMeasurements} />
      </div>
    </div>
  )
}
