import { useState } from 'react'
import { MAX_ROOM_SIDE_CM, resizeRoom, roomSize } from '../model/room'
import type { RoomDraft } from '../model/room'
import { roomElementList } from '../model/elements'
import { pieceDetails, readPiece } from '../model/pieces'
import type { floorLayout } from '../drawing/floor'
import { dimensionTargets } from '../drawing/labelLayout'
import { capMeasurement } from './measurementInput'

type Props = { room: RoomDraft; selected?: string; layout: ReturnType<typeof floorLayout>; onSave: (room: RoomDraft) => void; furnitureOnly?: boolean }

/** Native controls sit over the drawing, so dimensions also work with a keyboard. */
export function DimensionLabels({ room, selected, layout, onSave, furnitureOnly = false }: Props) {
  const [editing, setEditing] = useState('')
  const [width, depth] = roomSize(room)
  const targets = dimensionTargets(room, selected, layout, editing)
  const selection = roomElementList(room).find(item => item.id === selected)
  const details = selection ? pieceDetails(room, selection) : null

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
    const style = { left: target.x, top: target.y, transform: `translate(-50%,-50%)${target.vertical && editing !== target.id ? ' rotate(-90deg)' : ''}` }
    if (furnitureOnly) return <span key={target.id} className="dimension-label" style={style}>{target.text}</span>
    return editing === target.id ? <form key={target.id} className="dimension-editor" style={style}
      onChange={event => save(event.currentTarget, target.id)}
      onSubmit={event => { event.preventDefault(); setEditing('') }}
      onBlur={event => { if (!event.currentTarget.contains(event.relatedTarget)) setEditing('') }}
      onKeyDown={event => { if (event.key === 'Escape') setEditing('') }}>
      <input onChange={event => capMeasurement(event.currentTarget)} autoFocus aria-label={`${target.name} ${piece ? 'width' : 'length'} (cm)`} name="width" type="number" min="1" max={piece ? 850 : MAX_ROOM_SIDE_CM} step="1" required defaultValue={target.value} />
      {second !== undefined && <><span>×</span><input onChange={event => capMeasurement(event.currentTarget)} aria-label={`${target.name} depth (cm)`} name="depth" type="number" min="1" max="850" step="1" required defaultValue={second} /></>}
      <span>cm</span><button type="submit" aria-label="Done editing dimensions">✓</button>
    </form> : <button key={target.id} type="button" className={`dimension-label${piece ? ' piece-label' : ''}`} style={style}
      aria-label={`Edit ${target.name} ${piece ? 'dimensions' : 'length'}`} title="Click to edit in centimetres" onClick={() => setEditing(target.id)}>{target.text}</button>
  })
}
