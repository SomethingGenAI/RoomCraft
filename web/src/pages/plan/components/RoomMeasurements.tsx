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
    for (const [name, value] of Object.entries({ top: width, bottom: width, left: depth, right: depth, height: room.ceiling_height_cm })) {
      const input = form.current?.elements.namedItem(name) as HTMLInputElement | null
      if (input) input.value = String(value)
    }
  }, [width, depth, room.ceiling_height_cm])

  function applyMeasurements(event: React.FormEvent<HTMLFormElement>) {
    const data = new FormData(event.currentTarget)
    const changed = (event.target as HTMLInputElement).name
    const w = Number(data.get(changed === 'bottom' ? 'bottom' : 'top'))
    const d = Number(data.get(changed === 'right' ? 'right' : 'left'))
    const height = Number(data.get('height'))
    if (![w, d, height].every(n => Number.isSafeInteger(n) && n > 0 && n <= 850)) return
    onSave({ ...resizeRoom(room, w, d), ceiling_height_cm: height })
  }

  // Typed sizes take a lot of space in the panel, so they sit in a collapsed section.
  // Dragging the wall handles on the plan still resizes the room.
  return <>
    <div className="inspector-heading"><h3>Room size</h3></div>
    <details className="advanced-preferences">
      <summary>Advanced preferences</summary>
      <form ref={form} onChange={applyMeasurements} onSubmit={event => event.preventDefault()}>
        <div className="inspector-grid">{([['top', 'Top wall', width], ['bottom', 'Bottom wall', width], ['left', 'Left wall', depth], ['right', 'Right wall', depth], ['height', 'Room height', room.ceiling_height_cm]] as const).map(([name, label, value]) =>
          <Measurement key={name} name={name} label={label} value={value} min={1} />)}
        </div>
      </form>
      <p className="inspector-hint">Opposite walls stay equal. Drag the wall handles to resize your room.</p>
    </details>
  </>
}
