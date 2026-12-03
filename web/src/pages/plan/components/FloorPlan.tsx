import { lazy, Suspense, useEffect, useRef, useState } from 'react'
import { editableRects, moveItem, roomSize } from '../model/room'
import { drawFloor, floorLayout } from '../drawing/floor'
import { usePlanPointer } from '../interaction/usePlanPointer'
import type { RoomDraft } from '../model/room'
import { droppedFurniture } from '../model/furniture'
import type { FurniturePreset } from '../model/furniture'
import { droppedElement } from '../model/elements'
import type { ElementKind } from '../model/elements'
import { loadFurniture } from '../drawing/furniture'
import { drawMeasurements } from '../drawing/measurements'
import { PlanToolbar } from './PlanToolbar'
import type { PlanView } from './PlanToolbar'
import { useCanvasZoom } from '../interaction/useCanvasZoom'
import { canvasPoint } from '../interaction/canvasPoint'
import { DimensionLabels } from './DimensionLabels'

// three.js only loads once someone opens the 3D view.
const RoomView3D = lazy(() => import('./RoomView3D'))

type Props = {
  room: RoomDraft; saved: RoomDraft; selected?: string; error: string
  measurements: boolean; onMeasurements: () => void
  onSelect: (id: string) => void; onPreview: (room: RoomDraft) => void; onCommit: (room: RoomDraft) => void
  onAdd: (preset: FurniturePreset, point: { x: number; y: number }) => void
  onAddElement: (kind: ElementKind, point: { x: number; y: number }) => void
  onUndo: () => void; onRedo: () => void; canUndo: boolean; canRedo: boolean
  onRemove: () => void
}

/** Use the display's pixel density without changing room coordinates. */
function paint(canvas: HTMLCanvasElement, room: RoomDraft, selected: string | undefined, measurements: boolean, grid: boolean, layout: ReturnType<typeof floorLayout>) {
  const width = Math.max(300, canvas.clientWidth)
  const dpr = window.devicePixelRatio || 1
  const { height } = layout
  canvas.width = width * dpr
  canvas.height = height * dpr
  canvas.style.height = `${height}px`
  const ctx = canvas.getContext('2d')
  if (ctx) {
    ctx.scale(dpr, dpr)
    drawFloor(ctx, room, width, selected, layout, grid)
    if (measurements) drawMeasurements(ctx, room, selected, layout)
  }
}

export function FloorPlan({ room, saved, selected, error, measurements, onMeasurements, onSelect, onPreview, onCommit, onAdd, onAddElement, onUndo, onRedo, canUndo, canRedo, onRemove }: Props) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const [grid, setGrid] = useState(true)
  const [view, setView] = useState<PlanView>('2d')
  const [layout, setLayout] = useState<ReturnType<typeof floorLayout> | null>(null)
  const [width, depth] = roomSize(room)
  const active = editableRects(room).find(item => item.id === selected)
  const { layoutFor, zoom, panMode, setPanMode, zoomTo, zoomBy, fit, ...pointer } = usePlanPointer(room, saved, selected, onSelect, onPreview, onCommit)

  useEffect(() => {
    const element = canvas.current!
    const draw = () => {
      const next = layoutFor(Math.max(300, element.clientWidth), element.parentElement!.clientHeight || 420)
      setLayout(previous => previous && Object.keys(next).every(key => previous[key as keyof typeof next] === next[key as keyof typeof next]) ? previous : next)
      paint(element, room, selected, measurements, grid, next)
    }
    draw()
    let active = true
    void loadFurniture().then(() => { if (active) draw() })
    const observer = new ResizeObserver(draw)
    observer.observe(element.parentElement!)
    return () => { active = false; observer.disconnect() }
  }, [room, saved, selected, measurements, grid, layoutFor])

  useCanvasZoom(canvas, zoom, zoomTo, zoomBy)

  function moveWithKeys(event: React.KeyboardEvent<HTMLElement>) {
    if ((event.key === 'Delete' || event.key === 'Backspace') && selected) {
      event.preventDefault()
      onRemove()
      return
    }
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'z') {
      event.preventDefault()
      if (event.shiftKey) onRedo()
      else onUndo()
      return
    }
    const delta = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[event.key]
    const item = editableRects(room).find(item => item.id === selected)
    if (!delta || !item) return
    event.preventDefault()
    onCommit(moveItem(room, item.id, item.x_cm + delta[0], item.y_cm + delta[1]))
  }

  /** Library data both views accept. */
  function canDrop(data: DataTransfer) {
    return data.types.some(type => type === 'application/roomcraft-furniture' || type === 'application/roomcraft-element')
  }

  /** Add a dropped piece centred on the pointer, through the same functions in 2D and 3D. */
  function dropAt(data: DataTransfer, point: { x: number; y: number }) {
    const preset = droppedFurniture(data)
    const element = droppedElement(data)
    if (preset) onAdd(preset, point)
    else if (element) onAddElement(element, point)
  }

  function drop(event: React.DragEvent<HTMLCanvasElement>) {
    event.preventDefault()
    const bounds = event.currentTarget.getBoundingClientRect()
    const layout = layoutFor(Math.max(300, bounds.width), bounds.height)
    dropAt(event.dataTransfer, canvasPoint(event.clientX, event.clientY, bounds, layout))
  }

  function allowDrop(event: React.DragEvent<HTMLCanvasElement>) {
    if (!canDrop(event.dataTransfer)) return
    event.preventDefault()
    event.dataTransfer.dropEffect = 'copy'
  }

  return <div className="drawing-column">
    <PlanToolbar view={view} onView={setView} zoom={zoom} panMode={panMode} grid={grid} measurements={measurements}
      canUndo={canUndo} canRedo={canRedo} onUndo={onUndo} onRedo={onRedo}
      onZoom={zoomTo} onPan={setPanMode} onFit={fit}
      onGrid={() => setGrid(!grid)} onMeasurements={onMeasurements} />
    <div className="surface"><canvas ref={canvas} {...pointer} hidden={view === '3d'} style={{ cursor: panMode ? 'grab' : 'default' }} tabIndex={0} onKeyDown={moveWithKeys} onDrop={drop}
      onDragOver={allowDrop}
      role="img" aria-label={`Floor plan: ${width} by ${depth} cm, ceiling ${room.ceiling_height_cm} cm, ${room.owned_items.length} owned items. ${active ? `${active.label ?? room.openings.find(opening => opening.id === selected)?.kind ?? 'Element'}: ${active.w_cm} by ${active.d_cm} cm, ` : 'Select a piece to edit.'} Drag or use arrow keys to move; Delete to remove.`} />
      {view === '3d' && <Suspense fallback={<p className="view-3d-fallback" role="status">Loading the 3D view…</p>}>
        <RoomView3D room={room} saved={saved} selected={selected} onSelect={onSelect} onPreview={onPreview} onCommit={onCommit}
          onKeyDown={moveWithKeys} canDrop={canDrop} onDropAt={dropAt} />
      </Suspense>}
      {view === '2d' && layout && <DimensionLabels room={room} selected={selected} layout={layout} onSave={onCommit} />}
      {error && <p role="alert" className="canvas-error">{error}</p>}</div>
    <div className="drawing-status"><p className="plan-help">{view === '3d' ? 'Drag a piece to move it, or drop one from the library. Arrow keys move and Delete removes the selected piece. Drag empty space to orbit, scroll to zoom.' : panMode ? 'Drag the canvas to pan.' : 'Drag to move. Drag handles to resize.'}</p><span className="state">Unverified draft</span></div>
  </div>
}
