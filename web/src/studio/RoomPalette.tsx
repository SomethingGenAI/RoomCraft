import { useCallback, useEffect, useRef, useState, type PointerEvent, type RefObject } from 'react'
import { createPortal } from 'react-dom'
import { PlanIcon } from '../pages/plan/components/PlanIcon'
import { furnitureIcon } from '../pages/plan/drawing/furniture'
import { elementSizes, roomElements } from '../pages/plan/model/elements'
import { customPiece, furniturePresets } from '../pages/plan/model/furniture'
import { roomSize, type RoomDraft } from '../pages/plan/model/room'
import { addToRoom, type Addition } from './roomEditing'

export type Drop = { room: RoomDraft; id: string }

export type PaletteInput = {
  floor: RefObject<SVGSVGElement | null>
  preview: (drop?: Drop) => void
  add: (drop: Drop) => void
}

type Props = PaletteInput & {
  room: RoomDraft
  scene: RoomDraft
  slopes: React.ReactNode
}

type Carry = { tool: Addition; x: number; y: number; scale: number; wall: number }
const dragThreshold = 5 // CSS pixels, independent of plan zoom

/** The inspector scrolls and clips its children. While outside the floor,
 * draw the object in viewport coordinates with no hit target of its own. */
function DragPreview({tool, x, y, scale, wall}: Carry) {
  const {width,depth} = typeof tool === 'string' ? elementSizes[tool] : tool
  const image = typeof tool !== 'string' ? furnitureIcon(tool.name) :
    tool === 'radiator' ? '/furniture/radiator.svg' : undefined
  // Keep the illustration legible in a large room and bounded at high zoom.
  const span = Math.max(width, depth)
  const factor = Math.min(230/span, Math.max(50/span, scale))
  const turn = typeof tool === 'string' && tool !== 'reserved' ? wall * 90 : 0
  const height = tool === 'window' ? 12 : Math.max(13, depth*factor)
  return createPortal(<svg aria-hidden="true" className="rc-drag-preview" viewBox={`0 0 ${width} ${depth}`}
    preserveAspectRatio="none" style={{width:width*factor, height,
      transform:`translate(${x}px, ${y}px) translate(-50%, -50%) rotate(${turn}deg)`}}>
    {image ? <image href={image} width={width} height={depth} preserveAspectRatio="none"/> :
      tool === 'door' ? <>
        <path d={`M0 0H${width}A${width} ${depth} 0 0 1 0 ${depth}Z`} fill="#eee7da" stroke="#67594c" strokeDasharray="4 3" vectorEffect="non-scaling-stroke"/>
        <path d={`M0 ${depth}V0H${width}`} fill="none" stroke="#3b3d40" strokeWidth="3" vectorEffect="non-scaling-stroke"/>
      </> : tool === 'window' ? <>
        <rect width={width} height={depth} rx="1" fill="#fff" stroke="#455d6d" vectorEffect="non-scaling-stroke"/>
        <rect x="2%" y="20%" width="47%" height="60%" fill="#89c4dc"/>
        <rect x="51%" y="20%" width="47%" height="60%" fill="#89c4dc"/>
      </> : tool === 'reserved' ? <>
        <defs><pattern id="rc-reserve" width="8" height="8" patternUnits="userSpaceOnUse">
          <rect width="8" height="8" fill="#f3c6bd"/><path d="M0 0L8 8" stroke="#ac6459"/>
        </pattern></defs>
        <rect width={width} height={depth} fill="url(#rc-reserve)" stroke="#a34f45" strokeDasharray="4 4"/>
      </> : <rect width={width} height={depth} rx="1" fill="#dfccb4" stroke="#998775"/>}
  </svg>, document.body)
}

/** Use the SVG's actual, scrolled screen transform. Browser drag images are
 * unreliable at non-default zoom and shouldn't carry data to other tabs. */
export function RoomPalette({ room, scene, floor, preview, add, slopes }: Props) {
  const start = useRef<{ pointer: number; x: number; y: number; moving: boolean } | null>(null)
  const suppressClick = useRef(false)
  const [carry, setCarry] = useState<Carry>()
  const [w,d] = roomSize(room)

  function at(e: PointerEvent<HTMLButtonElement>) {
    const svg = floor.current
    const transform = svg?.getScreenCTM()
    const viewport = svg?.closest('.rc-scroll')?.getBoundingClientRect()
    if (!transform || !viewport) return
    const point = new DOMPoint(e.clientX, e.clientY).matrixTransform(transform.inverse())
    const tolerance = 10 / transform.a
    if (e.clientX >= viewport.left && e.clientX <= viewport.right &&
        e.clientY >= viewport.top && e.clientY <= viewport.bottom &&
        point.x >= -tolerance && point.y >= -tolerance && point.x <= w+tolerance && point.y <= d+tolerance)
      return {point}
    // Orient wall fixtures toward the room even before they snap to a wall.
    const outside = [-point.y, point.x-w, point.y-d, -point.x]
    return {scale:transform.a, wall:outside.indexOf(Math.max(...outside))}
  }

  const cancel = useCallback(() => {
    if (!start.current) return
    start.current = null
    // A captured button can still receive a click after Escape or focus loss.
    suppressClick.current = true
    setCarry(undefined)
    preview()
  }, [preview])

  useEffect(() => {
    const escape = (e: KeyboardEvent) => { if (e.key === 'Escape') cancel() }
    window.addEventListener('keydown', escape)
    window.addEventListener('blur', cancel)
    document.addEventListener('visibilitychange', cancel)
    return () => {
      window.removeEventListener('keydown', escape)
      window.removeEventListener('blur', cancel)
      document.removeEventListener('visibilitychange', cancel)
      cancel()
    }
  }, [cancel])

  function handlers(tool: Addition) {
    return {
      className: 'rc-add',
      onClick(e: React.MouseEvent) {
        if (!suppressClick.current || !e.detail) add(addToRoom(room, scene, tool))
        suppressClick.current = false
      },
      onPointerDown(e: PointerEvent<HTMLButtonElement>) {
        if (start.current || !e.isPrimary || e.button !== 0) return
        suppressClick.current = false
        // On touch screens leave the label free to scroll the inspector.
        // Dragging by the icon cannot be confused with that vertical scroll.
        if (e.pointerType === 'touch' && !(e.target as Element).closest('.rc-grip')) return
        start.current = {pointer:e.pointerId, x:e.clientX, y:e.clientY, moving:false}
        e.currentTarget.setPointerCapture(e.pointerId)
      },
      onPointerMove(e: PointerEvent<HTMLButtonElement>) {
        const drag = start.current
        if (!drag || drag.pointer !== e.pointerId) return
        if (!drag.moving && Math.hypot(e.clientX-drag.x, e.clientY-drag.y) < dragThreshold) return
        drag.moving = true
        const target = at(e)
        setCarry(target?.point ? undefined : {
          tool, x:e.clientX, y:e.clientY - (e.pointerType === 'touch' ? 36 : 0),
          scale:target?.scale ?? 1, wall:target?.wall ?? 0,
        })
        preview(target?.point ? addToRoom(room, scene, tool, target.point) : undefined)
      },
      onPointerUp(e: PointerEvent<HTMLButtonElement>) {
        const drag = start.current
        if (!drag || drag.pointer !== e.pointerId) return
        const moved = drag.moving || Math.hypot(e.clientX-drag.x, e.clientY-drag.y) >= dragThreshold
        const point = moved && at(e)?.point
        cancel()
        suppressClick.current = moved
        if (point) add(addToRoom(room, scene, tool, point))
      },
      onPointerCancel(e: PointerEvent) { if (e.pointerId === start.current?.pointer) cancel() },
      onLostPointerCapture(e: PointerEvent) { if (e.pointerId === start.current?.pointer) cancel() },
    }
  }

  return <>
    {carry && <DragPreview {...carry}/>}
    <h3>Walls and obstacles</h3>
    <p className="rc-drag-help">Select to add or drag the icon onto the plan.</p>
    <div className="rc-pairs">{roomElements.map(({kind,name}) =>
      <button key={kind} {...handlers(kind)} disabled={kind === 'door' && room.openings.some(o => o.kind === 'door')}>
        <span className="rc-grip"><PlanIcon name={kind}/></span>{name}
      </button>)}</div>
    {slopes}
    <h3>Furniture I own</h3>
    <div className="rc-pairs">{[...furniturePresets, customPiece].map(preset =>
      <button key={preset.name} {...handlers(preset)}>
        <span className="rc-grip">{preset === customPiece ? <PlanIcon name="plus"/> :
          <img className="rc-piece-icon" src={furnitureIcon(preset.name)} draggable={false} alt=""/>}</span>
        {preset.name}
      </button>)}</div>
    <p>Resize with the corner handles or enter exact measurements. Owned pieces cost nothing in your list.</p>
  </>
}
