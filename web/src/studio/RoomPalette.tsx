import { useRef, type PointerEvent, type RefObject } from 'react'
import { PlanIcon } from '../pages/plan/components/PlanIcon'
import { furnitureIcon } from '../pages/plan/drawing/furniture'
import { roomElements } from '../pages/plan/model/elements'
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

/** Use the SVG's actual, scrolled screen transform. Browser drag images are
 * unreliable at non-default zoom and shouldn't carry data to other tabs. */
export function RoomPalette({ room, scene, floor, preview, add, slopes }: Props) {
  const start = useRef<{ pointer: number; x: number; y: number; moving: boolean } | null>(null)
  const suppressClick = useRef(false)
  const [w,d] = roomSize(room)

  function at(e: PointerEvent<HTMLButtonElement>, tool: Addition) {
    const svg = floor.current
    const transform = svg?.getScreenCTM()
    const viewport = svg?.closest('.rc-scroll')?.getBoundingClientRect()
    if (!transform || !viewport || e.clientX < viewport.left || e.clientX > viewport.right ||
      e.clientY < viewport.top || e.clientY > viewport.bottom) return
    const point = new DOMPoint(e.clientX, e.clientY).matrixTransform(transform.inverse())
    const tolerance = 10 / transform.a
    if (point.x < -tolerance || point.y < -tolerance || point.x > w+tolerance || point.y > d+tolerance) return
    return addToRoom(room, scene, tool, point)
  }

  function cancel() {
    start.current = null
    preview()
  }

  function handlers(tool: Addition) {
    return {
      className: 'rc-add',
      onClick(e: React.MouseEvent) {
        if (!suppressClick.current || !e.detail) add(addToRoom(room, scene, tool))
        suppressClick.current = false
      },
      onPointerDown(e: PointerEvent<HTMLButtonElement>) {
        suppressClick.current = false
        if (!e.isPrimary || e.button !== 0) return
        // On touch screens leave the label free to scroll the inspector.
        // Dragging by the icon cannot be confused with that vertical scroll.
        if (e.pointerType === 'touch' && !(e.target as Element).closest('.rc-grip')) return
        start.current = {pointer:e.pointerId, x:e.clientX, y:e.clientY, moving:false}
        e.currentTarget.setPointerCapture(e.pointerId)
      },
      onPointerMove(e: PointerEvent<HTMLButtonElement>) {
        const drag = start.current
        if (!drag || drag.pointer !== e.pointerId) return
        if (!drag.moving && Math.hypot(e.clientX-drag.x, e.clientY-drag.y) < 5) return
        drag.moving = true
        suppressClick.current = true
        preview(at(e, tool))
      },
      onPointerUp(e: PointerEvent<HTMLButtonElement>) {
        const drag = start.current
        if (!drag || drag.pointer !== e.pointerId) return
        const dropped = drag.moving && at(e, tool)
        cancel()
        if (dropped) add(dropped)
      },
      onKeyDown(e: React.KeyboardEvent) { if (e.key === 'Escape') cancel() },
      onPointerCancel: cancel,
      onLostPointerCapture: cancel,
    }
  }

  return <>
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
