import { useEffect, useRef, useState } from 'react'
import { MAX_ROOM_SIDE_CM, resizeRoom, roomSize } from '../model/room'
import type { RoomDraft } from '../model/room'
import { Measurement } from './Measurement'

type Props = { room: RoomDraft; onSave: (room: RoomDraft) => void; onValidityChange?: (valid: boolean) => void }

export function RoomMeasurements({ room, onSave, onValidityChange }: Props) {
  const [invalidRevision, setInvalidRevision] = useState<number | null>(null)
  const invalid = invalidRevision === room.revision
  const form = useRef<HTMLFormElement>(null)
  const [width, depth] = roomSize(room)

  // Pointer resizing and typed measurements use the same fields.
  useEffect(() => {
    for (const [name, value] of Object.entries({ top: width, bottom: width, left: depth, right: depth, height: room.ceiling_height_cm })) {
      const input = form.current?.elements.namedItem(name) as HTMLInputElement | null
      if (input) input.value = String(value)
    }
    onValidityChange?.(true)
  }, [width, depth, room.ceiling_height_cm, room.revision, onValidityChange])

  function applyMeasurements(event: React.FormEvent<HTMLFormElement>) {
    const data = new FormData(event.currentTarget)
    const changed = (event.target as HTMLInputElement).name
    const w = Number(data.get(changed === 'bottom' ? 'bottom' : 'top'))
    const d = Number(data.get(changed === 'right' ? 'right' : 'left'))
    const height = Number(data.get('height'))
    const valid = Array.from(event.currentTarget.querySelectorAll('input')).every(input => input.checkValidity()) &&
      [w, d].every(n => Number.isSafeInteger(n) && n > 0 && n <= MAX_ROOM_SIDE_CM) &&
      Number.isSafeInteger(height) && height > 0 && height <= 850
    setInvalidRevision(valid ? null : room.revision); onValidityChange?.(valid)
    if (!valid) return
    onSave({ ...resizeRoom(room, w, d), ceiling_height_cm: height })
  }

  return <>
    <div className="inspector-heading"><h3>Room size</h3></div>
    <form ref={form} onChange={applyMeasurements} onSubmit={event => event.preventDefault()}>
      <div className="inspector-grid">{([['top', 'Top wall', width], ['bottom', 'Bottom wall', width], ['left', 'Left wall', depth], ['right', 'Right wall', depth], ['height', 'Room height', room.ceiling_height_cm]] as const).map(([name, label, value]) =>
        <Measurement key={name} name={name} label={label} value={value} min={1} max={name === 'height' ? 850 : MAX_ROOM_SIDE_CM} />)}
      </div>
    </form>
    {invalid && <p role="alert" className="field-error">Use whole centimetres: room sides 1 to 3,000; room height 1 to 850.</p>}
    <p className="inspector-hint">Room sides: 1 to 3,000 cm (30 m). Opposite walls stay equal. Drag the wall handles to resize your room.</p>
  </>
}
