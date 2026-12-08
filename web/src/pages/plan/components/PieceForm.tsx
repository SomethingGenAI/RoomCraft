import { useEffect, useRef, useState } from 'react'
import { pieceDetails, readPiece } from '../model/pieces'
import type { RoomDraft } from '../model/room'
import { PlanIcon } from './PlanIcon'
import { FurniturePreview } from './FurniturePalette'
import { Measurement } from './Measurement'
import type { ElementSelection as Selection } from '../model/elements'
import { ConfirmDialog } from '../../../components/ConfirmDialog'

type Props = {
  mock?: boolean
  compact?: boolean
  room: RoomDraft; selection: Selection; measurements: boolean
  onSave: (room: RoomDraft) => void; onClose: () => void
  onRotate: (direction: -1 | 1) => void
}

/** Properties update immediately; dragging keeps the same fields in sync. */
export function PieceForm({ mock = false, compact = false, room, selection, measurements, onSave, onClose, onRotate }: Props) {
  const form = useRef<HTMLFormElement>(null)
  const [error, setError] = useState('')
  const [confirmReplace, setConfirmReplace] = useState(false)
  const { opening, owned, label, width, depth, height, x, y, right, bottom } = pieceDetails(room, selection)
  const kind = selection.kind
  const onWall = kind === 'door' || kind === 'window' || kind === 'radiator'
  const shape = room.piece_shapes?.[selection.id ?? '']
  const replacing = owned?.mode === 'replace'

  useEffect(() => {
    for (const [name, value] of Object.entries({ width, depth, height, x, y, right, bottom })) {
      const input = form.current?.elements.namedItem(name) as HTMLInputElement | null
      if (input) input.value = String(value)
    }
  }, [width, depth, height, x, y, right, bottom])

  /** Replacement leaves the piece out of planning, so marking it needs confirmation; keeping it does not. */
  function setMode(mode: 'fixed' | 'replace') {
    if (!owned) return
    onSave({ ...room, owned_items: room.owned_items.map(item => item.id === owned.id ? { ...item, mode } : item) })
    setConfirmReplace(false)
  }

  function applyEdit(event: React.FormEvent<HTMLFormElement>) {
    const target = event.target as HTMLInputElement
    if (owned && (target.name === 'owned_category' || target.name === 'owned_access')) {
      const data = new FormData(form.current!)
      const category = String(data.get('owned_category') ?? '')
      const access_sides = data.getAll('owned_access') as ('front' | 'left' | 'back' | 'right')[]
      onSave({ ...room, owned_item_info: { ...room.owned_item_info, [owned.id]: { category, ...(access_sides.length ? { access_sides: access_sides as [typeof access_sides[number], ...typeof access_sides] } : {}) } } })
      return
    }
    if (!form.current?.checkValidity()) { setError('Check the measurements.'); return }
    const next = readPiece(room, selection, new FormData(form.current), (event.target as HTMLInputElement).name)
    if (typeof next === 'string') setError(next)
    else { onSave(next); setError('') }
  }

  return <form ref={form} onSubmit={event => event.preventDefault()} onChange={applyEdit}>
    {!compact && <div className="selected-head">
      <span className="selected-thumb">{owned ? <FurniturePreview name={label} width={width} depth={depth} height={height} shape={shape} /> : <PlanIcon name={kind} />}</span>
      <div><h3>{label}</h3><small>{mock ? 'Mock furniture · No price' : owned ? `Existing furniture${replacing ? ' · Marked for replacement' : ''}` : 'Room element'}</small></div>
    </div>}
    {!opening && <label className="field">Name<input name="label" maxLength={80} defaultValue={label} required /></label>}
    {owned && !compact && <fieldset className="property-section"><legend>Planning details</legend>
      <label className="field">Owned furniture category<select name="owned_category" defaultValue={room.owned_item_info?.[owned.id]?.category ?? ''}>
        <option value="">Confirm category…</option>
        {['bed', 'desk', 'chair', 'wardrobe', 'shelf', 'dresser', 'sofa', 'nightstand', 'table', 'lamp', 'other'].map(category => <option key={category} value={category}>{category}</option>)}
      </select></label>
      <div className="field"><span>Access sides needed</span>{(['front', 'left', 'back', 'right'] as const).map(side => <label key={side}>
        <input type="checkbox" name="owned_access" value={side} defaultChecked={room.owned_item_info?.[owned.id]?.access_sides?.includes(side) ?? false} />{side}
      </label>)}</div>
      <div className="field"><span>Keep or replace</span>
        <small>{replacing ? 'Marked for replacement: left out of the plan, so its space is free for new furniture.' : 'Kept where it is: the plan works around it.'}</small>
        {replacing
          ? <button type="button" className="room-link" onClick={() => setMode('fixed')}>Keep this piece</button>
          : <button type="button" className="room-link" onClick={() => setConfirmReplace(true)}>Mark for replacement</button>}
      </div>
    </fieldset>}
    {shape && <div className="field"><span>Shape</span><input type="hidden" name="shape" value={shape} /><div className="shape-choices" role="group" aria-label="Shape">
      {(['rectangle', 'rounded', 'oval'] as const).map(value => <button key={value} type="button" aria-pressed={shape === value} onClick={() => onSave({ ...room, piece_shapes: { ...room.piece_shapes, [selection.id!]: value } })}>
        <svg viewBox="0 0 24 18" aria-hidden="true">{value === 'oval' ? <ellipse cx="12" cy="9" rx="10" ry="6" /> : <rect x="2" y="3" width="20" height="12" rx={value === 'rounded' ? 3.5 : .6} />}</svg>{value[0].toUpperCase() + value.slice(1)}
      </button>)}
    </div></div>}
    <fieldset className="property-section"><legend>Dimensions</legend><div className="feature-fields">
      <Measurement name="width" label="Width" min={1} value={width} />
      {kind !== 'door' && <Measurement name="depth" label={kind === 'window' ? 'Keep-clear depth' : 'Depth'} min={1} value={depth} />}
      {(owned || kind === 'radiator') && <Measurement name="height" label="Height" min={1} value={height} />}
      {kind === 'window' && <Measurement name="sill" label="Sill height" value={opening?.kind === 'window' ? opening.sill_height_cm : 90} />}
    </div></fieldset>
    {!onWall && measurements && <fieldset className="property-section"><legend>{compact ? 'Wall distances' : 'Distance to the nearest wall'}</legend>
      <div className="feature-fields">
        <Measurement name="x" label="From left wall" value={x} />
        <Measurement name="y" label="From top wall" value={y} />
        <Measurement name="right" label="From right wall" value={right} min={-850} />
        <Measurement name="bottom" label="From bottom wall" value={bottom} min={-850} />
      </div>
    </fieldset>}
    {owned && !compact && <div className="field"><span>Rotation</span><div className="rotation-controls" role="group" aria-label="Rotation">
        <button type="button" aria-label="Rotate left 90 degrees" onClick={() => onRotate(-1)}><PlanIcon name="rotateLeft" /></button>
        <output aria-label="Current rotation">{owned.placement?.rotation ?? 0}°</output>
        <button type="button" aria-label="Rotate right 90 degrees" onClick={() => onRotate(1)}><PlanIcon name="rotateRight" /></button>
    </div></div>}
    {kind === 'door' && <fieldset className="property-section"><legend>Door swing</legend><div className="feature-fields">
        <label className="field">Hinge<select name="hinge" defaultValue={opening?.kind === 'door' ? opening.hinge : 'start'}><option value="start">Wall-start side</option><option value="end">Wall-end side</option></select></label>
        <label className="field">Swing<select name="swing" defaultValue={opening?.kind === 'door' ? opening.swing : 'inward'}><option value="inward">Into room</option><option value="outward">Out of room</option></select></label>
    </div></fieldset>}
    {!owned && <button className="room-link" type="button" onClick={onClose}>Room measurements<PlanIcon name="right" /></button>}
    <p className="field-error" role={error ? 'alert' : undefined}>{error}</p>
    {owned && confirmReplace && <ConfirmDialog title={`Replace ${label}?`}
      description="It stays in your room list but is left out of the plan, and its space is freed for new furniture. You can keep it again later."
      action="Mark for replacement" onConfirm={() => setMode('replace')} onCancel={() => setConfirmReplace(false)} />}
  </form>
}
