import { useEffect, useRef, useState } from 'react'
import { MAX_ROOM_SIDE_CM } from '../model/room'
import { pieceDetails, readPiece } from '../model/pieces'
import type { RoomDraft } from '../model/room'
import { PlanIcon } from './PlanIcon'
import { furnitureIcon } from '../drawing/furniture'
import { FurniturePreview } from './FurniturePalette'
import { Measurement } from './Measurement'
import { InlineChoice, WallChoice } from './InlineChoice'
import type { ElementSelection as Selection } from '../model/elements'

type Props = {
  wallControls?: boolean
  mock?: boolean
  compact?: boolean
  room: RoomDraft; selection: Selection; measurements: boolean
  onSave: (room: RoomDraft) => void; onClose: () => void
  onRotate: (direction: -1 | 1) => void
}

const accessSides = ['front','left','right','back'] as const

/** Properties update immediately; dragging keeps the same fields in sync. */
export function PieceForm({ wallControls = false, mock = false, compact = false, room, selection, measurements, onSave, onClose, onRotate }: Props) {
  const form = useRef<HTMLFormElement>(null)
  const [error, setError] = useState('')
  const { opening, owned, label, offset, wall, width, depth, height, x, y, right, bottom } = pieceDetails(room, selection)
  const kind = selection.kind
  const info = owned && room.owned_item_info?.[owned.id]
  const onWall = kind === 'door' || kind === 'window' || kind === 'radiator'
  const icon = wallControls && owned ? furnitureIcon(room.owned_item_info?.[owned.id]?.category ?? label) : undefined
  const shape = room.piece_shapes?.[selection.id ?? '']

  useEffect(() => {
    for (const [name, value] of Object.entries({ width, depth, height, x, y, right, bottom, offset })) {
      const input = form.current?.elements.namedItem(name) as HTMLInputElement | null
      if (input) input.value = String(value)
    }
  }, [width, depth, height, x, y, right, bottom, offset])

  function applyEdit(event: React.FormEvent<HTMLFormElement>) {
    const target = event.target as HTMLInputElement
    if (owned && info && target.name === 'access') {
      const side = accessSides.find(value => value === target.value)
      if (side) onSave({...room, owned_item_info: {...room.owned_item_info,
        [owned.id]: {...info, access_sides: [side]}}})
      return
    }
    if (owned && target.name === 'owned_placement') {
      const mode = target.value === 'place_anywhere' ? 'place_anywhere' : 'fixed'
      onSave({ ...room, owned_items: room.owned_items.map(item => item.id === owned.id ? { ...item, mode } : item) })
      return
    }
    if (!form.current) return
    const changed = target.name
    const fields = Array.from(form.current.elements).filter((item): item is HTMLInputElement => item instanceof HTMLInputElement)
    if (!fields.every(field => (changed === 'right' && field.name === 'x') || (changed === 'bottom' && field.name === 'y') || field.checkValidity())) { setError('Check the measurements.'); return }
    const next = readPiece(room, selection, new FormData(form.current), (event.target as HTMLInputElement).name)
    if (typeof next === 'string') setError(next)
    else { onSave(next); setError('') }
  }

  return <form ref={form} noValidate={wallControls} onSubmit={event => event.preventDefault()} onChange={applyEdit}>
    {!compact && <div className="selected-head">
      <span className="selected-thumb">{icon ? <img src={icon} alt=""/> : owned ? <FurniturePreview name={label} width={width} depth={depth} height={height} shape={shape} /> : <PlanIcon name={kind} />}</span>
      <div><h3>{label}</h3><small>{mock ? 'Mock furniture · No price' : owned ? 'Existing furniture' : 'Room element'}</small></div>
    </div>}
    {!opening && <label className="field">Name<input name="label" maxLength={80} defaultValue={label} required /></label>}
    {owned && !compact && owned.mode !== 'replace' && owned.placement && (wallControls
      ? <InlineChoice label="When planning" name="owned_placement" value={owned.mode}
          options={[[ 'fixed', 'Keep in place' ], [ 'place_anywhere', 'Allow moving' ]]}/>
      : <label className="field">Placement in Furnish
      <select name="owned_placement" defaultValue={owned.mode} key={owned.mode}>
        <option value="fixed">Keep in place</option>
        <option value="place_anywhere">Allow moving</option>
      </select>
    </label>)}

    {shape && <div className="field"><span>Shape</span><input type="hidden" name="shape" value={shape} /><div className="shape-choices" role="group" aria-label="Shape">
      {(['rectangle', 'rounded', 'oval'] as const).map(value => <button key={value} type="button" aria-pressed={shape === value} onClick={() => onSave({ ...room, piece_shapes: { ...room.piece_shapes, [selection.id!]: value } })}>
        <svg viewBox="0 0 24 18" aria-hidden="true">{value === 'oval' ? <ellipse cx="12" cy="9" rx="10" ry="6" /> : <rect x="2" y="3" width="20" height="12" rx={value === 'rounded' ? 3.5 : .6} />}</svg>{value[0].toUpperCase() + value.slice(1)}
      </button>)}
    </div></div>}
    {wallControls && onWall && <>
      <WallChoice wall={wall}/>
      <Measurement max={MAX_ROOM_SIDE_CM} name="offset" label={['From left', 'From top', 'From right', 'From bottom'][wall]} value={offset} />
    </>}
    <fieldset className="property-section"><legend>Dimensions</legend><div className="feature-fields">
      <Measurement name="width" label="Width" min={1} value={width} />
      {kind !== 'door' && <Measurement name="depth" label={kind === 'window' ? 'Keep-clear depth' : 'Depth'} min={kind === 'window' ? 0 : 1} value={depth} />}
      {(owned || kind === 'radiator') && <Measurement name="height" label="Height" min={1} value={height} />}
      {kind === 'window' && <Measurement name="sill" label="Sill height" value={opening?.kind === 'window' ? opening.sill_height_cm : 90} />}
    </div></fieldset>
    {kind === 'window' && !wallControls && <p className="plan-help">Draft preview: furniture up to the sill height may stand below this window. A keep-clear depth of 0 cm removes this preview area. Final planning checks may require more space.</p>}
    {!onWall && measurements && <fieldset className="property-section"><legend>{compact ? 'Wall distances' : 'Distance to the nearest wall'}</legend>
      <div className="feature-fields">
        <Measurement max={MAX_ROOM_SIDE_CM} name="x" label="From left wall" value={x} />
        <Measurement max={MAX_ROOM_SIDE_CM} name="y" label="From top wall" value={y} />
        <Measurement max={MAX_ROOM_SIDE_CM} name="right" label="From right wall" value={right} min={-850} />
        <Measurement max={MAX_ROOM_SIDE_CM} name="bottom" label="From bottom wall" value={bottom} min={-850} />
      </div>
    </fieldset>}
    {owned && !compact && <div className="field"><span>Rotation</span><div className="rotation-controls" role="group" aria-label="Rotation">
        <button type="button" aria-label="Rotate left 90 degrees" onClick={() => onRotate(-1)}><PlanIcon name="rotateLeft" /></button>
        <output aria-label="Current rotation">{owned.placement?.rotation ?? 0}°</output>
        <button type="button" aria-label="Rotate right 90 degrees" onClick={() => onRotate(1)}><PlanIcon name="rotateRight" /></button>
    </div></div>}
    {info && !compact && (wallControls
      ? <InlineChoice label="Side used for access" name="access" value={info.access_sides?.[0] ?? 'front'}
          options={accessSides.map(side => [side, side])}/>
      : <label className="field">Side used for access
          <select name="access" key={info.access_sides?.[0]} defaultValue={info.access_sides?.[0]}>
            {accessSides.map(side => <option key={side} value={side}>{side}</option>)}
          </select>
        </label>)}
    {opening?.kind === 'door' && wallControls ? <>
      <InlineChoice label="Hinge" name="hinge" value={opening.hinge}
        options={[[ 'start', ['Left','Top','Right','Bottom'][wall] ], [ 'end', ['Right','Bottom','Left','Top'][wall] ]]}/>
      <InlineChoice label="Door swing" name="swing" value={opening.swing}
        options={[[ 'inward', 'Into room' ], [ 'outward', 'Out of room' ]]}/>
    </> : kind === 'door' && <fieldset className="property-section"><legend>Door swing</legend><div className="feature-fields">
        <label className="field">Hinge<select name="hinge" defaultValue={opening?.kind === 'door' ? opening.hinge : 'start'}><option value="start">Wall-start side</option><option value="end">Wall-end side</option></select></label>
        <label className="field">Swing<select name="swing" defaultValue={opening?.kind === 'door' ? opening.swing : 'inward'}><option value="inward">Into room</option><option value="outward">Out of room</option></select></label>
    </div></fieldset>}
    {!owned && <button className="room-link" type="button" onClick={onClose}>Room measurements<PlanIcon name="right" /></button>}
    <p className="field-error" role={error ? 'alert' : undefined}>{error}</p>
  </form>
}
