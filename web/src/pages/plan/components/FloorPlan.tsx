import { useEffect, useRef, useState } from 'react'
import { editableRects, moveItem, roomSize } from '../model/room'
import { drawFloor, floorLayout } from '../drawing/floor'
import { usePlanPointer } from '../interaction/usePlanPointer'
import type { RoomDraft } from '../model/room'
import { droppedFurniture } from '../model/furniture'
import type { FurniturePreset } from '../model/furniture'
import { droppedElement } from '../model/elements'
import type { ElementKind } from '../model/elements'
import { itemDistances } from '../model/measurements'
import { drawMeasurements } from '../drawing/measurements'
import { PlanIcon } from './PlanIcon'

type Props = { room: RoomDraft; saved: RoomDraft; selected?: string; onSelect: (id: string) => void; onPreview: (room: RoomDraft) => void; onAdd: (preset: FurniturePreset, point: { x: number; y: number }) => void; onAddElement: (kind: ElementKind, point: { x: number; y: number }) => void }

/** Use the display's pixel density without changing room coordinates. */
function paint(canvas: HTMLCanvasElement, room: RoomDraft, selected: string | undefined, measurements: boolean, layout: ReturnType<typeof floorLayout>) {
  const width = Math.max(300, canvas.clientWidth), dpr = window.devicePixelRatio || 1
  const { height } = layout
  canvas.width = width * dpr; canvas.height = height * dpr; canvas.style.height = `${height}px`
  const ctx = canvas.getContext('2d')
  if (ctx) {
    ctx.scale(dpr, dpr); drawFloor(ctx, room, width, selected, layout)
    if (measurements) drawMeasurements(ctx, room, selected, layout)
  }
}

export function FloorPlan({ room, saved, selected, onSelect, onPreview, onAdd, onAddElement }: Props) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const [measurements, setMeasurements] = useState(false)
  const [width, depth] = roomSize(room)
  const active = editableRects(room).find(item => item.id === selected)
  const { layoutFor, ...pointer } = usePlanPointer(room, saved, selected, onSelect, onPreview)

  useEffect(() => {
    const element = canvas.current!
    const draw = () => paint(element, room, selected, measurements, layoutFor(Math.max(300, element.clientWidth)))
    draw()
    const observer = new ResizeObserver(draw)
    observer.observe(element)
    return () => observer.disconnect()
  }, [room, saved, selected, measurements, layoutFor])

  function moveWithKeys(event: React.KeyboardEvent<HTMLCanvasElement>) {
    const delta = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[event.key]
    const item = editableRects(room).find(item => item.id === selected)
    if (!delta || !item) return
    event.preventDefault()
    onPreview(moveItem(room, item.id, item.x_cm + delta[0], item.y_cm + delta[1]))
  }

  function drop(event: React.DragEvent<HTMLCanvasElement>) {
    event.preventDefault()
    const preset = droppedFurniture(event.dataTransfer)
    const element = droppedElement(event.dataTransfer)
    if (!preset && !element) return
    const bounds = event.currentTarget.getBoundingClientRect()
    const layout = layoutFor(Math.max(300, bounds.width))
    const point = { x: ((event.clientX - bounds.left) * layout.width / bounds.width - layout.left) / layout.scale, y: ((event.clientY - bounds.top) * layout.height / bounds.height - layout.top) / layout.scale }
    if (preset) onAdd(preset, point)
    else if (element) onAddElement(element, point)
  }

  return <div className="drawing-column">
    <div className="drawing-status"><button className="measurement-toggle" type="button" aria-pressed={measurements} onClick={() => setMeasurements(!measurements)}><PlanIcon name="measure" />Measurements</button><span className="state">{room !== saved ? 'Unsaved preview · unverified' : 'Unverified draft'}</span></div>
    <div className="surface"><canvas ref={canvas} {...pointer} tabIndex={0} onKeyDown={moveWithKeys} onDrop={drop}
      onDragOver={event => { if (event.dataTransfer.types.some(type => type === 'application/roomcraft-furniture' || type === 'application/roomcraft-element')) { event.preventDefault(); event.dataTransfer.dropEffect = 'copy' } }}
      role="img" aria-label={`Floor plan: ${width} by ${depth} cm, ceiling ${room.ceiling_height_cm} cm, ${room.owned_items.length} owned items. ${active ? `${active.label ?? room.openings.find(opening => opening.id === selected)?.kind ?? 'Element'}: ${active.w_cm} by ${active.d_cm} cm, ` : 'Use the element list to edit.'} Drag or use arrow keys to position the selected piece.`} /></div>
    <p className="plan-help">Drag a piece to move it. Drag handles to resize. Update to save.</p>
    {measurements && <p className="distance-summary" aria-live="polite">{active ? itemDistances(room, selected).map(distance => `${distance.side}: ${distance.cm} cm`).join(' · ') : `Width: ${width} cm · Depth: ${depth} cm. Select an element for its distances.`}</p>}
    <div className="plan-legend"><span><i />Furniture</span><span><i className="legend-window" />Window</span><span><i className="legend-door" />Door swing</span><span><i className="legend-radiator" />Radiator</span><span><i className="legend-blocked" />Reserved</span></div>
  </div>
}
