import { useEffect, useRef, useState } from 'react'
import { roomSize, wallNames, wallRect } from './room'
import type { PieceKind, RoomDraft } from './room'

export type Selection = { kind: PieceKind; id?: string }
type Props = { room: RoomDraft; selection: Selection; onSave: (room: RoomDraft) => string; onClose: () => void }

function Measurement({ name, label, value, min = 0 }: { name: string; label: string; value: number; min?: number }) {
  return <label className="field">{label} (cm)<input name={name} type="number" min={min} max="850" step="1" defaultValue={value} required /></label>
}

export function CustomPieceDialog({ room, selection, onSave, onClose }: Props) {
  const dialog = useRef<HTMLDialogElement>(null)
  const [kind, setKind] = useState(selection.kind)
  const [error, setError] = useState('')
  const opening = room.openings.find(item => item.id === selection.id)
  const obstacle = room.obstacles.find(item => item.id === selection.id)
  const owned = room.owned_items.find(item => item.id === selection.id)
  const reserved = room.keep_free_zones.find(item => item.id === selection.id)
  const [w, d] = roomSize(room)
  const wall = opening?.wall ?? (obstacle ? (obstacle.y_cm === 0 ? 0 : obstacle.x_cm + obstacle.w_cm === w ? 1 : obstacle.y_cm + obstacle.d_cm === d ? 2 : 3) : 0)
  const reserve = room.keep_free_zones.find(item => item.id === `${selection.id}_clearance`)
  const offset = opening?.offset_cm ?? (obstacle ? [obstacle.x_cm, obstacle.y_cm, w - obstacle.x_cm - obstacle.w_cm, d - obstacle.y_cm - obstacle.d_cm][wall] : 0)
  const width = opening?.width_cm ?? owned?.w_cm ?? reserved?.w_cm ?? (obstacle ? (wall % 2 === 0 ? obstacle.w_cm : obstacle.d_cm) : 80)
  const defaultDepth = { door: 0, window: 30, radiator: 17, reserved: 50, furniture: 50 }[kind]
  const depth = reserve ? (wall % 2 === 0 ? reserve.d_cm : reserve.w_cm) : owned?.d_cm ?? reserved?.d_cm ?? (obstacle ? (wall % 2 === 0 ? obstacle.d_cm : obstacle.w_cm) : defaultDepth)

  useEffect(() => {
    const trigger = document.activeElement as HTMLElement | null
    const element = dialog.current
    element?.showModal()
    return () => { element?.close?.(); trigger?.focus() }
  }, [])

  /** HTML validates numeric fields; the parent validates the complete candidate room. */
  function save(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    const number = (name: string) => Number(data.get(name))
    const next = structuredClone(room)
    const id = selection.id ?? `${kind}_${crypto.randomUUID().replaceAll('-', '')}`
    const label = kind === 'door' || kind === 'window' ? kind : String(data.get('label') ?? '').trim()
    if (!label) { setError('Enter a name.'); return }
    const rect = { id, label, x_cm: number('x'), y_cm: number('y'), w_cm: number('width'), d_cm: number('depth') }
    const selectedWall = number('wall')
    next.openings = next.openings.filter(item => item.id !== id)
    next.obstacles = next.obstacles.filter(item => item.id !== id)
    next.keep_free_zones = next.keep_free_zones.filter(item => item.id !== id && item.id !== `${id}_clearance`)
    next.owned_items = next.owned_items.filter(item => item.id !== id)
    if (kind === 'door') {
      next.openings.push({ id, kind, wall: selectedWall, offset_cm: number('offset'), width_cm: number('width'), hinge: data.get('hinge') as 'start' | 'end', swing: data.get('swing') as 'inward' | 'outward' })
    } else if (kind === 'window') {
      next.openings.push({ id, kind, wall: selectedWall, offset_cm: number('offset'), width_cm: number('width'), sill_height_cm: number('sill') })
      next.keep_free_zones.push({ ...wallRect(room, selectedWall, number('offset'), number('width'), number('depth')), id: `${id}_clearance`, label: 'Window access' })
    } else if (kind === 'radiator') {
      next.obstacles.push({ ...wallRect(room, selectedWall, number('offset'), number('width'), number('depth')), id, label, kind, height_cm: number('height') })
    } else if (kind === 'reserved') {
      next.keep_free_zones.push(rect)
    } else {
      next.owned_items.push({ id, label, w_cm: rect.w_cm, d_cm: rect.d_cm, height_cm: number('height'), mode: 'fixed', front_clearance_cm: owned?.front_clearance_cm ?? 0, placement: { x_cm: rect.x_cm, y_cm: rect.y_cm, rotation: owned?.placement?.rotation ?? 0 } })
    }
    const issue = onSave(next)
    if (issue) setError(issue)
    else onClose()
  }

  const onWall = kind === 'door' || kind === 'window' || kind === 'radiator'
  return (
    <dialog ref={dialog} className="piece-dialog" aria-labelledby="piece-title" onCancel={onClose}
      onKeyDown={event => { if (event.key === 'Escape') onClose() }}>
      <form onSubmit={save}>
        <div className="dialog-head">
          <h2 id="piece-title">{selection.id ? 'Edit room element' : 'Make your own piece'}</h2>
          <button type="button" className="text-button" onClick={onClose} aria-label="Close dialog">Close</button>
        </div>
        <div className="dialog-body">
          <label className="field">Type<select value={kind} disabled={!!selection.id} onChange={event => setKind(event.target.value as PieceKind)}>
            <option value="furniture">Furniture I own</option><option value="door">Door</option><option value="window">Window</option><option value="radiator">Wall radiator</option><option value="reserved">Reserved area</option>
          </select></label>
          {kind !== 'door' && kind !== 'window' && <label className="field">Name<input name="label" maxLength={80} defaultValue={owned?.label ?? obstacle?.label ?? reserved?.label ?? 'Custom piece'} required /></label>}
          <div className="feature-fields" key={kind}>
            {onWall ? <>
              <label className="field">Wall<select name="wall" defaultValue={wall}>{wallNames.map((name, index) => <option key={name} value={index}>{name}</option>)}</select></label>
              <Measurement name="offset" label="From wall start" value={offset} />
            </> : <>
              <Measurement name="x" label="From left wall" value={owned?.placement?.x_cm ?? reserved?.x_cm ?? 0} />
              <Measurement name="y" label="From top wall" value={owned?.placement?.y_cm ?? reserved?.y_cm ?? 0} />
            </>}
            <Measurement name="width" label="Width" min={1} value={width} />
            {kind !== 'door' && <Measurement name="depth" label={kind === 'window' ? 'Keep-clear depth' : 'Depth'} min={1} value={depth} />}
            {(kind === 'furniture' || kind === 'radiator') && <Measurement name="height" label="Height" min={1} value={owned?.height_cm ?? obstacle?.height_cm ?? 75} />}
            {kind === 'window' && <Measurement name="sill" label="Sill height" value={opening?.kind === 'window' ? opening.sill_height_cm : 90} />}
            {kind === 'door' && <>
              <label className="field">Hinge<select name="hinge" defaultValue={opening?.kind === 'door' ? opening.hinge : 'start'}><option value="start">Wall-start side</option><option value="end">Wall-end side</option></select></label>
              <label className="field">Swing<select name="swing" defaultValue={opening?.kind === 'door' ? opening.swing : 'inward'}><option value="inward">Into room</option><option value="outward">Out of room</option></select></label>
            </>}
          </div>
          <p className="measure-help">Wall offsets follow the outline clockwise. Radiators stay against the selected wall. Red areas reserve floor space.</p>
          {error && <p role="alert" className="feedback error">{error}</p>}
        </div>
        <div className="dialog-foot"><button type="button" className="secondary" onClick={onClose}>Cancel</button><button className="primary" type="submit">{selection.id ? 'Update' : 'Add to the room'}</button></div>
      </form>
    </dialog>
  )
}
