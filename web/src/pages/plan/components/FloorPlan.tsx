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
import { useCanvasZoom } from '../interaction/useCanvasZoom'
import { canvasPoint } from '../interaction/canvasPoint'
import { DimensionLabels } from './DimensionLabels'
import { RoomPhotos } from '../../furnish/RoomPhotos'
import type { CatalogueProductView } from '../../../../../schema/ts/roomcraft'
import { productDragType, readProductDrop, type ProductChoice } from '../../furnish/products'
import { clearanceFields, hasClearances, type CataloguePreviewItem } from '../../furnish/cataloguePreview'

// three.js only loads once someone opens the 3D view.
const RoomView3D = lazy(() => import('./RoomView3D'))

type Props = {
  products?: CatalogueProductView[]
  catalogueItemIds?: string[]
  verificationStatus?: string
  furnitureOnly?: boolean
  locked?: string[]
  photos?: File[]
  onDiscuss?: (id: string) => void
  onProductDrop?: (choice: ProductChoice, point: { x: number; y: number }) => void
  room: RoomDraft; saved: RoomDraft; selected?: string; error: string
  measurements: boolean; onMeasurements: () => void
  onSelect: (id: string) => void; onPreview: (room: RoomDraft) => void; onCommit: (room: RoomDraft) => void
  onAdd: (preset: FurniturePreset, point: { x: number; y: number }) => void
  onAddElement: (kind: ElementKind, point: { x: number; y: number }) => void
  onUndo: () => void; onRedo: () => void; canUndo: boolean; canRedo: boolean
  onRemove: () => void
}

/** Use the display's pixel density without changing room coordinates. */
function paint(canvas: HTMLCanvasElement, room: RoomDraft, selected: string | undefined, measurements: boolean, grid: boolean, layout: ReturnType<typeof floorLayout>, furnitureOnly: boolean) {
  const width = Math.max(120, canvas.clientWidth)
  const dpr = window.devicePixelRatio || 1
  const { height } = layout
  canvas.width = width * dpr
  canvas.height = height * dpr
  canvas.style.height = `${height}px`
  const ctx = canvas.getContext('2d')
  if (ctx) {
    ctx.scale(dpr, dpr)
    drawFloor(ctx, room, width, selected, layout, grid, furnitureOnly)
    if (measurements) drawMeasurements(ctx, room, selected, layout)
  }
}

export function FloorPlan({ products = [], catalogueItemIds = [], verificationStatus, furnitureOnly = false, locked = [], photos = [], onDiscuss, onProductDrop, room, saved, selected, error, measurements, onMeasurements, onSelect, onPreview, onCommit, onAdd, onAddElement, onUndo, onRedo, canUndo, canRedo, onRemove }: Props) {
  const [viewMode, setViewMode] = useState('plan')
  const showingPhotos = (viewMode === 'photo' || viewMode === 'split') && photos.length > 0
  const [photoZoom, setPhotoZoom] = useState(1)
  const [photoReset, setPhotoReset] = useState(0)
  const zoomPhoto = (value: number) => { if (Number.isFinite(value)) setPhotoZoom(Math.max(.4, Math.min(3, value))) }
  const photoOnly = viewMode === 'photo' && showingPhotos
  const [zoomTarget, setZoomTarget] = useState<'plan' | 'photo'>('plan')
  const controllingPhoto = photoOnly || (viewMode === 'split' && zoomTarget === 'photo')
  const canvas = useRef<HTMLCanvasElement>(null)
  const [grid, setGrid] = useState(false)
  const [layout, setLayout] = useState<ReturnType<typeof floorLayout> | null>(null)
  const [width, depth] = roomSize(room)
  const active = editableRects(room).find(item => item.id === selected)
  const activeFurniture = room.owned_items.find(item => item.id === selected) as CataloguePreviewItem | undefined
  const clearanceHelp = activeFurniture ? !hasClearances(activeFurniture) ? 'Access and use space unavailable.' :
    `${clearanceFields.some(field => activeFurniture[field]! > 0) ? 'Shaded: access and use space' : 'No extra access space recorded'}${activeFurniture.clearance_source === 'catalogue_policy' ? ' (catalogue allowance)' : activeFurniture.clearance_source === 'plan_snapshot' ? ' (plan allowance)' : ''}.` : ''
  const { layoutFor, zoom, panMode, setPanMode, zoomTo, zoomBy, fit, ...pointer } = usePlanPointer(room, saved, selected, onSelect, onPreview, onCommit, furnitureOnly, locked, onDiscuss ? (id, x, y) => {
    if (!document.elementsFromPoint(x, y).some(element => element.closest('[data-furniture-chat]'))) return false
    onDiscuss(id)
    return true
  } : undefined)

  useEffect(() => {
    const element = canvas.current!
    const draw = () => {
      const next = layoutFor(Math.max(120, element.clientWidth), element.parentElement!.clientHeight || 420)
      setLayout(previous => previous && Object.keys(next).every(key => previous[key as keyof typeof next] === next[key as keyof typeof next]) ? previous : next)
      paint(element, room, selected, measurements, grid, next, furnitureOnly)
    }
    draw()
    let active = true
    void loadFurniture().then(() => { if (active) draw() })
    const observer = new ResizeObserver(draw)
    observer.observe(element.parentElement!)
    return () => { active = false; observer.disconnect() }
  }, [room, saved, selected, measurements, grid, layoutFor, furnitureOnly])

  useCanvasZoom(canvas, zoom, zoomTo, zoomBy)

  useEffect(() => {
    const element = canvas.current!
    function dropFurniture(event: Event) {
      const { preset, clientX, clientY } = (event as CustomEvent<{ preset: FurniturePreset; clientX: number; clientY: number }>).detail
      if (furnitureOnly) return
      const bounds = element.getBoundingClientRect()
      const displayed = layoutFor(element.clientWidth, element.clientHeight)
      onAdd(preset, canvasPoint(clientX, clientY, bounds, displayed))
    }
    element.addEventListener('roomcraft:furniture-drop', dropFurniture)
    return () => element.removeEventListener('roomcraft:furniture-drop', dropFurniture)
  }, [furnitureOnly, layoutFor, onAdd])

  function moveWithKeys(event: React.KeyboardEvent<HTMLElement>) {
    if ((event.key === 'Delete' || event.key === 'Backspace' || (furnitureOnly && event.key === '-')) && selected) {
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

  /** Library and product data this view accepts, in 2D and 3D alike. */
  function canDrop(data: DataTransfer) {
    if (onProductDrop && data.types.includes(productDragType)) return true
    if (furnitureOnly) return false
    return data.types.some(type => type === 'application/roomcraft-furniture' || type === 'application/roomcraft-element')
  }

  /** Add a dropped piece at a floor point (cm), through the same functions in 2D and 3D. */
  function dropAt(data: DataTransfer, point: { x: number; y: number }) {
    const product = readProductDrop(data, products)
    const preset = droppedFurniture(data)
    if (furnitureOnly && !product) return
    const element = droppedElement(data)
    if (product && onProductDrop) onProductDrop(product, point)
    else if (preset) onAdd(preset, point)
    else if (element) onAddElement(element, point)
  }

  function drop(event: React.DragEvent<HTMLCanvasElement>) {
    event.preventDefault()
    if (!canDrop(event.dataTransfer)) return
    const bounds = event.currentTarget.getBoundingClientRect()
    const layout = layoutFor(Math.max(120, bounds.width), bounds.height)
    dropAt(event.dataTransfer, canvasPoint(event.clientX, event.clientY, bounds, layout))
  }

  function allowDrop(event: React.DragEvent<HTMLCanvasElement>) {
    if (!canDrop(event.dataTransfer)) return
    event.preventDefault()
    event.dataTransfer.dropEffect = 'copy'
  }


  return <div className="drawing-column">
    <PlanToolbar zoom={controllingPhoto ? photoZoom : zoom} panMode={panMode} grid={grid} measurements={measurements}
      threeD={viewMode === '3d'} onThreeD={() => setViewMode('3d')} onPlanView={() => { setViewMode('plan'); setZoomTarget('plan') }} photoView={photoOnly} onPhotoView={photos.length ? active => { setViewMode(active ? 'photo' : 'plan'); setZoomTarget(active ? 'photo' : 'plan') } : undefined}
      splitView={showingPhotos && viewMode === 'split'} onSplitView={photos.length ? () => setViewMode('split') : undefined}
      canUndo={canUndo} canRedo={canRedo} onUndo={onUndo} onRedo={onRedo}
      onZoom={controllingPhoto ? zoomPhoto : zoomTo} onPan={setPanMode} onFit={() => { if (controllingPhoto) { setPhotoZoom(1); setPhotoReset(value => value + 1) } else fit() }}
      onGrid={() => setGrid(!grid)} onMeasurements={onMeasurements} />
    <div className={`floor-media${showingPhotos && viewMode === 'split' ? ' split-view' : ''}`}>
    <div className="surface" hidden={photoOnly} onPointerDownCapture={() => setZoomTarget('plan')} onWheelCapture={() => setZoomTarget('plan')} onFocusCapture={() => setZoomTarget('plan')}><canvas ref={canvas} data-floor-scale={layout?.scale} data-floor-left={layout?.left} data-floor-top={layout?.top} {...pointer} hidden={viewMode === '3d'} style={{ cursor: panMode ? 'grab' : 'default' }} tabIndex={0} onKeyDown={moveWithKeys} onDrop={drop}
      onDragOver={allowDrop} onDragStart={event => event.preventDefault()}
      role="img" aria-label={`Floor plan: ${width} by ${depth} cm, ceiling ${room.ceiling_height_cm} cm, ${room.owned_items.filter(item => !catalogueItemIds.includes(item.id)).length} owned items. ${room.owned_items.filter(item => catalogueItemIds.includes(item.id)).length} catalogue items. ${active ? `${active.label ?? room.openings.find(opening => opening.id === selected)?.kind ?? 'Element'}: ${active.w_cm} by ${active.d_cm} cm, ` : 'Select a piece to edit.'} ${clearanceHelp ? clearanceHelp + ' Fit requires verification.' : ''} Drag or use arrow keys to move; Delete to remove.`} />
      {viewMode === '3d' && <Suspense fallback={<p className="view-3d-fallback" role="status">Loading the 3D view…</p>}>
        <RoomView3D room={room} saved={saved} selected={selected} onSelect={onSelect} onPreview={onPreview} onCommit={onCommit}
          onKeyDown={moveWithKeys} canDrop={canDrop} onDropAt={dropAt}
          canSelect={furnitureOnly ? id => room.owned_items.some(item => item.id === id) : undefined}
          canMove={id => !locked.includes(id)} showAccessSides />
      </Suspense>}
      {viewMode !== '3d' && layout && <DimensionLabels furnitureOnly={furnitureOnly} room={room} selected={selected} layout={layout} onSave={onCommit} />}
      {error && <p role="alert" className="canvas-error">{error}</p>}</div>
    {showingPhotos && <RoomPhotos files={photos} zoom={photoZoom} onZoom={zoomPhoto} panMode={panMode} resetKey={photoReset} onActivate={() => setZoomTarget('photo')} />}
    </div>
    <div className="drawing-status">{furnitureOnly ? <><p className="plan-help">Drag to move.</p><span className="state" role="status">{verificationStatus ?? 'Unverified draft'}</span></> : <><p className="plan-help">{viewMode === '3d' ? 'Drag a piece to move it, or drop one from the library. Click a selected door to open or close it; its swing area always stays free. Arrow keys move and Delete removes the selected piece. Drag empty space to orbit, scroll to zoom.' : panMode ? 'Drag the canvas to pan.' : 'Drag to move. Drag handles to resize.'}</p><span className="state" role="status">{verificationStatus ?? 'Unverified draft'}</span></>}</div>
  </div>
}
