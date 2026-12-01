import { useState } from 'react'
import { editableRects, resizeRoom, roomSize, wallNames } from '../model/room'
import type { RoomDraft } from '../model/room'
import { roomElementList } from '../model/elements'
import { pieceDetails, readPiece } from '../model/pieces'
import type { floorLayout } from '../drawing/floor'

type Props = { room: RoomDraft; selected?: string; layout: ReturnType<typeof floorLayout>; onSave: (room: RoomDraft) => void }

/** Native controls sit over the drawing, so dimensions also work with a keyboard. */
export function DimensionLabels({ room, selected, layout, onSave }: Props) {
  const [editing, setEditing] = useState('')
  const [width, depth] = roomSize(room)
  const { left, top, scale } = layout
  const right = left + width * scale, bottom = top + depth * scale
  const targets = [
    { id: 'wall-0', name: wallNames[0], x: (left + right) / 2, y: top - 30, value: width, vertical: false },
    { id: 'wall-1', name: wallNames[1], x: right + 30, y: (top + bottom) / 2, value: depth, vertical: true },
    { id: 'wall-2', name: wallNames[2], x: (left + right) / 2, y: bottom + 30, value: width, vertical: false },
    { id: 'wall-3', name: wallNames[3], x: left - 30, y: (top + bottom) / 2, value: depth, vertical: true },
  ]
  const selection = roomElementList(room).find(item => item.id === selected)
  const rect = editableRects(room).find(item => item.id === selected)
  const details = selection ? pieceDetails(room, selection) : null
  if (rect && selection && details) targets.push({ id: selection.id, name: details.label,
    x: left + (rect.x_cm + rect.w_cm / 2) * scale, y: top + rect.y_cm * scale - 14,
    value: details.width, vertical: false })

  function save(form: HTMLFormElement, id: string) {
    if (!form.checkValidity()) return
    const data = new FormData(form), value = Number(data.get('width'))
    if (id.startsWith('wall-')) {
      const horizontal = Number(id.slice(-1)) % 2 === 0
      onSave(resizeRoom(room, horizontal ? value : width, horizontal ? depth : value))
    } else if (selection && details) {
      const values = { label: details.label, height: details.height, depth: details.depth,
        sill: details.opening?.kind === 'window' ? details.opening.sill_height_cm : 90,
        hinge: details.opening?.kind === 'door' ? details.opening.hinge : 'start',
        swing: details.opening?.kind === 'door' ? details.opening.swing : 'inward' }
      for (const [name, value] of Object.entries(values)) if (!data.has(name)) data.set(name, String(value))
      const next = readPiece(room, selection, data)
      if (typeof next !== 'string') onSave(next)
    }
  }

  return targets.map(target => {
    const piece = !target.id.startsWith('wall-')
    const second = piece && selection?.kind !== 'door' ? details?.depth : undefined
    const text = piece ? `${target.name} · ${target.value}${second === undefined ? '' : ` × ${second}`} cm` : `${(target.value / 100).toFixed(2)} m`
    const style = { left: target.x, top: target.y, transform: `translate(-50%,-50%)${target.vertical && editing !== target.id ? ' rotate(-90deg)' : ''}` }
    return editing === target.id ? <form key={target.id} className="dimension-editor" style={style}
      onChange={event => save(event.currentTarget, target.id)}
      onSubmit={event => { event.preventDefault(); setEditing('') }}
      onBlur={event => { if (!event.currentTarget.contains(event.relatedTarget)) setEditing('') }}
      onKeyDown={event => { if (event.key === 'Escape') setEditing('') }}>
      <input autoFocus aria-label={`${target.name} ${piece ? 'width' : 'length'} (cm)`} name="width" type="number" min="1" max="850" step="1" required defaultValue={target.value} />
      {second !== undefined && <><span>×</span><input aria-label={`${target.name} depth (cm)`} name="depth" type="number" min="1" max="850" step="1" required defaultValue={second} /></>}
      <span>cm</span><button type="submit" aria-label="Done editing dimensions">✓</button>
    </form> : <button key={target.id} type="button" className={`dimension-label${piece ? ' piece-label' : ''}`} style={style}
      aria-label={`Edit ${target.name} ${piece ? 'dimensions' : 'length'}`} title="Click to edit in centimetres" onClick={() => setEditing(target.id)}>{text}</button>
  })
}
