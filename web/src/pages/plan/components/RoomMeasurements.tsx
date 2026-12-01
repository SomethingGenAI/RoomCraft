import { useEffect, useRef } from 'react'
import { resizeRoom, roomSize } from '../model/room'
import type { RoomDraft } from '../model/room'
import { Measurement } from './Measurement'

type Props = { room: RoomDraft; onSave: (room: RoomDraft) => void }

export function RoomMeasurements({ room, onSave }: Props) {
  const form = useRef<HTMLFormElement>(null)
  const [width, depth] = roomSize(room)

  // Pointer resizing and typed measurements use the same fields.
  useEffect(() => {
    for (const [name, value] of Object.entries({ width, depth, height: room.ceiling_height_cm })) {
      const input = form.current?.elements.namedItem(name) as HTMLInputElement | null
      if (input) input.value = String(value)
    }
  }, [width, depth, room.ceiling_height_cm])

  function applyMeasurements(event: React.FormEvent<HTMLFormElement>) {
    const data = new FormData(event.currentTarget)
    const w = Number(data.get('width')), d = Number(data.get('depth')), height = Number(data.get('height'))
    if (![w, d, height].every(n => Number.isSafeInteger(n) && n > 0 && n <= 850)) return
    onSave({ ...resizeRoom(room, w, d), ceiling_height_cm: height })
  }

  return <>
    <div className="inspector-heading"><h3>Room size</h3></div>
    <form ref={form} onChange={applyMeasurements} onSubmit={event => event.preventDefault()}>
      <div className="inspector-grid">{([['width', 'Width', width], ['depth', 'Depth', depth], ['height', 'Room height', room.ceiling_height_cm]] as const).map(([name, label, value]) =>
        <Measurement key={name} name={name} label={label} value={value} min={1} />)}
      </div>
    </form>
    <p className="inspector-hint">Drag the wall handles to resize your room. Measure before planning.</p>
  </>
}
