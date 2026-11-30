import { useEffect, useRef, useState } from 'react'
import { wallNames } from '../model/room'
import { pieceDetails, readPiece } from '../model/pieces'
import type { RoomDraft } from '../model/room'
import { PlanIcon } from './PlanIcon'
import type { ElementSelection as Selection } from '../model/elements'

export type PieceFormProps = {
  room: RoomDraft; selection: Selection; isNew?: boolean
  onSave: (room: RoomDraft) => string
  onClose: () => void
  onPreview?: (room: RoomDraft | null) => void
  onRotate?: (direction: -1 | 1) => void
}

function Measurement({ name, label, value, min = 0 }: { name: string; label: string; value: number; min?: number }) {
  return <label className="field">{label} (cm)<input name={name} type="number" min={min} max="850" step="1" defaultValue={value} required /></label>
}

/** The sidebar and creation dialog share the same fields and save behaviour. */
export function PieceForm({ room, selection, onSave, onClose, onPreview, isNew, onRotate }: PieceFormProps) {
  const form = useRef<HTMLFormElement>(null)
  const kind = selection.kind
  const [error, setError] = useState('')
  const { opening, owned, label, wall, width, depth, height } = pieceDetails(room, selection)

  // Keep the measurements in sync when a piece is resized with its handles.
  useEffect(() => {
    for (const [name, value] of Object.entries({ width, depth, height, wall })) {
      const input = form.current?.elements.namedItem(name) as HTMLInputElement | null
      if (input) input.value = String(value)
    }
  }, [width, depth, height, wall])

  /** Preview and submission read exactly the same fields. */
  function readDraft(form: HTMLFormElement) {
    return form.checkValidity() ? readPiece(room, selection, new FormData(form)) : 'Check the measurements.'
  }

  function preview(form: HTMLFormElement) {
    if (!onPreview) return
    const next = readDraft(form)
    if (typeof next !== 'string') onPreview(next)
    setError('')
  }

  function save(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const next = readDraft(event.currentTarget)
    const issue = typeof next === 'string' ? next : onSave(next)
    if (issue) setError(issue)
    else onClose()
  }

  const onWall = kind === 'door' || kind === 'window' || kind === 'radiator'
  return (
      <form ref={form} onSubmit={save} onChange={event => preview(event.currentTarget)}>
        <div className="dialog-head">
          <h2 id="piece-title">{selection.id ? label : `Add ${label.toLowerCase()}`}</h2>
          <button type="button" className="text-button" onClick={onClose} aria-label={selection.id ? 'Close editor' : 'Close dialog'}>Close</button>
        </div>
        <div className="dialog-body">
          {kind !== 'door' && kind !== 'window' && <label className="field">Name<input name="label" maxLength={80} defaultValue={label} required /></label>}
          {owned && onRotate && <div className="rotation-controls"><span>Rotate</span><div role="group" aria-label="Rotation">
            <button type="button" aria-label="Rotate left 90 degrees" onClick={() => onRotate(-1)}><PlanIcon name="rotateLeft" /></button>
            <output aria-label="Current rotation">{owned.placement?.rotation ?? 0}°</output>
            <button type="button" aria-label="Rotate right 90 degrees" onClick={() => onRotate(1)}><PlanIcon name="rotateRight" /></button>
          </div></div>}
          <div className="feature-fields" key={kind}>
            {onWall ? <>
              <label className="field">Wall<select name="wall" defaultValue={wall}>{wallNames.map((name, index) => <option key={name} value={index}>{name}</option>)}</select></label>

            </> : null}
            <Measurement name="width" label="Width" min={1} value={width} />
            {kind !== 'door' && <Measurement name="depth" label={kind === 'window' ? 'Keep-clear depth' : 'Depth'} min={1} value={depth} />}
            {(kind === 'furniture' || kind === 'radiator') && <Measurement name="height" label="Height" min={1} value={height} />}
            {kind === 'window' && <Measurement name="sill" label="Sill height" value={opening?.kind === 'window' ? opening.sill_height_cm : 90} />}
            {kind === 'door' && <>
              <label className="field">Hinge<select name="hinge" defaultValue={opening?.kind === 'door' ? opening.hinge : 'start'}><option value="start">Wall-start side</option><option value="end">Wall-end side</option></select></label>
              <label className="field">Swing<select name="swing" defaultValue={opening?.kind === 'door' ? opening.swing : 'inward'}><option value="inward">Into room</option><option value="outward">Out of room</option></select></label>
            </>}
          </div>
          <p className="measure-help">{onWall ? 'Drag along a wall to position it.' : 'Drag the piece on the plan to position it. Marked areas stay clear.'}</p>
          {error && <p role="alert" className="feedback error">{error}</p>}
        </div>
        <div className="dialog-foot"><button type="button" className="secondary" onClick={onClose}>Cancel</button><button className="primary" type="submit">{isNew || !selection.id ? 'Add' : 'Update'}</button></div>
      </form>
  )
}
