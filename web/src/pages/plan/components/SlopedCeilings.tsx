import { useEffect, useRef } from 'react'
import { wallNames } from '../model/room'
import type { RoomDraft } from '../model/room'
import { addSlope, removeSlope, updateSlope } from '../model/slopes'
import type { SlopedZone } from '../model/slopes'
import { Measurement } from './Measurement'

type Props = { room: RoomDraft; onSave: (room: RoomDraft) => void }

function SlopeFields({ room, zone, onSave }: Props & { zone: SlopedZone }) {
  const form = useRef<HTMLFormElement>(null)
  const wall = wallNames[zone.wall] ?? 'Wall'
  const free = [0, 1, 2, 3].filter(index => index === zone.wall || !room.sloped_zones.some(other => other.wall === index))

  // Undo, redo and other edits update the typed fields, as in Room size.
  useEffect(() => {
    for (const [name, value] of Object.entries({ low: zone.low_height_cm, full: zone.full_height_at_cm })) {
      const input = form.current?.elements.namedItem(name) as HTMLInputElement | null
      if (input && Number(input.value) !== value) input.value = String(value)
    }
  }, [zone.low_height_cm, zone.full_height_at_cm])

  function apply(event: React.FormEvent<HTMLFormElement>) {
    const data = new FormData(event.currentTarget)
    const low = Number(data.get('low')), full = Number(data.get('full'))
    // Half-typed numbers wait; the validation message explains values that are out of range.
    if (![low, full].every(n => Number.isSafeInteger(n) && n > 0)) return
    onSave(updateSlope(room, zone.id, { wall: Number(data.get('wall')), low_height_cm: low, full_height_at_cm: full }))
  }

  return <form ref={form} className="slope-fields" aria-label={`Sloped ceiling on the ${wall.toLowerCase()}`} onChange={apply} onSubmit={event => event.preventDefault()}>
    <label className="field">Wall
      <select name="wall" value={zone.wall} onChange={() => undefined}>
        {free.map(index => <option key={index} value={index}>{wallNames[index]}</option>)}
      </select>
    </label>
    <div className="inspector-grid">
      <Measurement name="low" label="Height at the wall" value={zone.low_height_cm} min={1} />
      <Measurement name="full" label="Full height after" value={zone.full_height_at_cm} min={1} />
    </div>
    <p className="inspector-hint">The ceiling rises from {zone.low_height_cm} cm at the wall to {room.ceiling_height_cm} cm, {zone.full_height_at_cm} cm into the room.</p>
    <button type="button" className="secondary slope-remove" onClick={() => onSave(removeSlope(room, zone.id))}>Remove sloped ceiling</button>
  </form>
}

/** Sloped ceilings for attic rooms; code checks that furniture fits below them. */
export function SlopedCeilings({ room, onSave }: Props) {
  const free = [0, 1, 2, 3].filter(index => !room.sloped_zones.some(zone => zone.wall === index))
  return <section className="sloped-ceilings" aria-labelledby="sloped-ceilings-title">
    <div className="inspector-heading"><h3 id="sloped-ceilings-title">Sloped ceilings</h3></div>
    {!room.sloped_zones.length && <p className="inspector-hint">For attic rooms. Add a slope along a wall; furniture under it must fit below the ceiling.</p>}
    {room.sloped_zones.map(zone => <SlopeFields key={zone.id} room={room} zone={zone} onSave={onSave} />)}
    {free.length > 0 && <button type="button" className="secondary" onClick={() => onSave(addSlope(room, free[0]))}>Add sloped ceiling</button>}
  </section>
}
