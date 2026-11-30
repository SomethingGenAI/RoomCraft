import { useState } from 'react'
import { Planner } from './Planner.tsx'
import { CustomPieceDialog } from './CustomPieceDialog.tsx'
import type { Selection } from './CustomPieceDialog.tsx'
import { createRoom, roomIssue, roomSize } from './room'
import type { PieceKind, RoomDraft } from './room'
import './room-editor.css'

type Props = { room: RoomDraft; onChange: (room: RoomDraft) => void }

export default function RoomEditor({ room, onChange }: Props) {
  const [selection, setSelection] = useState<Selection | null>(null)
  const [error, setError] = useState('')
  const [width, depth] = roomSize(room)
  const elements: Array<Selection & { id: string; label: string }> = [
    ...room.openings.map(item => ({ kind: item.kind, id: item.id, label: `${item.kind === 'door' ? 'Door' : 'Window'} · ${item.width_cm} cm` })),
    ...room.obstacles.map(item => ({ kind: 'radiator' as const, id: item.id, label: item.label ?? 'Radiator' })),
    ...room.keep_free_zones.filter(item => !item.id.endsWith('_clearance')).map(item => ({ kind: 'reserved' as const, id: item.id, label: item.label ?? 'Reserved area' })),
    ...room.owned_items.map(item => ({ kind: 'furniture' as const, id: item.id, label: item.label })),
  ]

  /** Commit the complete draft only after its measurements and exclusions pass. */
  function save(next: RoomDraft): string {
    const issue = roomIssue(next)
    setError(issue)
    if (!issue) onChange({ ...next, revision: room.revision + 1 })
    return issue
  }

  function resize(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    const w = Number(data.get('width')), d = Number(data.get('depth'))
    save({ ...room, ceiling_height_cm: Number(data.get('height')), outline: [{ x_cm: 0, y_cm: 0 }, { x_cm: w, y_cm: 0 }, { x_cm: w, y_cm: d }, { x_cm: 0, y_cm: d }] })
  }

  function loadSample() {
    if ((room.owned_items.length || room.revision > 1) && !window.confirm('Replace this room and its existing furniture with the example?')) return
    save(createRoom(true))
  }

  function remove(element: Selection & { id: string }) {
    if (element.kind === 'furniture' && !window.confirm('Remove this furniture you own?')) return
    save({ ...room,
      openings: room.openings.filter(item => item.id !== element.id),
      obstacles: room.obstacles.filter(item => item.id !== element.id),
      keep_free_zones: room.keep_free_zones.filter(item => item.id !== element.id && item.id !== `${element.id}_clearance`),
      owned_items: room.owned_items.filter(item => item.id !== element.id),
    })
  }

  return (
    <div className="room-editor">
      <div className="sample-actions"><button type="button" className="secondary" onClick={loadSample}>Open 17 m² example</button><p className="measure-help">{room.name}. Draft only; measure your room before planning.</p></div>
      {room.id === 'sample_room' && <p className="measure-help">Example measurements are estimates. Ceiling height 250 cm, radiator height 60 cm and window reserve 30 cm are demo assumptions; edit them to match your room.</p>}
      {error && <p role="alert" className="feedback error">{error}</p>}
      <section className="card planner" aria-labelledby="plan-title">
        <div className="section-title plan-title"><h2 id="plan-title">Floor plan</h2><span className="state warning">Unverified draft</span></div>
        <div className="plan-toolbar"><div className="plan-tool-group" aria-label="Room elements">
          {([['door', 'Door'], ['window', 'Window'], ['radiator', 'Radiator'], ['reserved', 'Reserved area']] as Array<[PieceKind, string]>).map(([kind, label]) => <button key={kind} type="button" onClick={() => setSelection({ kind })}>{label}</button>)}
        </div></div>
        <div className="canvas-workspace">
          <Planner room={room} onSelect={id => {
            const element = elements.find(item => item.id === id || `${item.id}_clearance` === id)
            if (element) setSelection(element)
          }} />
          <section className="plan-inspector" aria-label="Room measurements">
            <div className="inspector-heading"><span>Room</span><h3>Room size</h3></div>
            <form key={room.revision} onSubmit={resize}>
              <div className="inspector-grid">
                <label className="field">Width (cm)<input name="width" type="number" min="1" max="850" step="1" defaultValue={width} required /></label>
                <label className="field">Depth (cm)<input name="depth" type="number" min="1" max="850" step="1" defaultValue={depth} required /></label>
                <label className="field">Room height (cm)<input name="height" type="number" min="1" max="850" step="1" defaultValue={room.ceiling_height_cm} required /></label>
              </div>
              <div className="inspector-actions"><button type="submit" className="primary">Update room</button></div>
            </form>
            <p className="inspector-hint">Select a piece to edit its measurements. Radiators stay against a wall.</p>
          </section>
        </div>
        <section className="furniture-tray" aria-label="Room elements and owned furniture">
          <header><div><h3>Room elements and furniture</h3><p>Red areas stay clear of furniture.</p></div><button type="button" className="secondary" onClick={() => setSelection({ kind: 'furniture' })}>Make your own piece</button></header>
          <ul className="element-list">{elements.map(element => <li key={element.id}><button type="button" className="text-button" onClick={() => setSelection(element)} aria-label={`Edit ${element.label}`}>{element.label}</button><button type="button" className="text-button" aria-label={`Remove ${element.label}`} onClick={() => remove(element)}>Remove</button></li>)}</ul>
        </section>
      </section>
      {selection && <CustomPieceDialog room={room} selection={selection} onSave={save} onClose={() => setSelection(null)} />}
    </div>
  )
}
