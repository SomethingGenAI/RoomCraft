import { useState } from 'react'
import { FloorPlan } from './components/FloorPlan'
import { PieceDialog } from './components/PieceDialog'
import { PieceForm } from './components/PieceForm'
import { FurniturePalette } from './components/FurniturePalette'
import { ElementList } from './components/ElementList'
import { RoomMeasurements } from './components/RoomMeasurements'
import { PlanIcon } from './components/PlanIcon'
import { ConfirmDialog } from '../../components/ConfirmDialog'
import type { ElementSelection as Selection } from './model/elements'
import type { FurniturePreset } from './model/furniture'
import type { RoomElement } from './components/ElementList'
import { addRoomElement, roomElements } from './model/elements'
import type { ElementKind } from './model/elements'
import { createRoom } from './model/sample'
import { roomIssue } from './model/validation'
import { freePosition, newElementId, rotateItem } from './model/room'
import type { RoomDraft } from './model/room'
import './plan.css'

type Props = { room: RoomDraft; onChange: (room: RoomDraft) => void }

export default function PlanPage({ room, onChange }: Props) {
  const [selection, setSelection] = useState<Selection | null>(null)
  const [preview, setPreview] = useState<RoomDraft | null>(null)
  const [error, setError] = useState('')
  const [confirmation, setConfirmation] = useState<RoomElement | 'sample' | null>(null)
  const view = preview ?? room
  const isNew = !!selection?.id && ![...room.owned_items, ...room.openings, ...room.obstacles, ...room.keep_free_zones].some(item => item.id === selection.id)
  const elements: Array<Selection & { id: string; label: string }> = [
    ...view.openings.map(item => ({ kind: item.kind, id: item.id, label: `${item.kind === 'door' ? 'Door' : 'Window'} · ${item.width_cm} cm` })),
    ...view.obstacles.map(item => ({ kind: 'radiator' as const, id: item.id, label: item.label ?? 'Radiator' })),
    ...view.keep_free_zones.filter(item => !item.id.endsWith('_clearance')).map(item => ({ kind: 'reserved' as const, id: item.id, label: item.label ?? 'Reserved area' })),
    ...view.owned_items.map(item => ({ kind: 'furniture' as const, id: item.id, label: item.label })),
  ]

  function selectElement(id: string) {
    const element = elements.find(item => item.id === id || `${item.id}_clearance` === id)
    if (element && element.id !== selection?.id) select(element)
  }

  function select(next: Selection | null) {
    setPreview(null)
    setError('')
    setSelection(next)
  }

  function previewRoom(next: RoomDraft | null) {
    setError('')
    setPreview(next)
  }

  /** Commit the complete draft only after its measurements and exclusions pass. */
  function save(next: RoomDraft): string {
    const issue = roomIssue(next)
    setError(issue)
    if (!issue) { onChange({ ...next, revision: room.revision + 1 }); setPreview(null) }
    return issue
  }

  function loadSample() {
    if (room.owned_items.length || room.revision > 1) { setConfirmation('sample'); return }
    select(null)
    save(createRoom(true))
  }

  function remove(element: Selection & { id: string }) {
    const issue = save({ ...room,
      openings: room.openings.filter(item => item.id !== element.id),
      obstacles: room.obstacles.filter(item => item.id !== element.id),
      keep_free_zones: room.keep_free_zones.filter(item => item.id !== element.id && item.id !== `${element.id}_clearance`),
      owned_items: room.owned_items.filter(item => item.id !== element.id),
    })
    if (!issue && selection?.id === element.id) select(null)
  }

  function confirm() {
    if (confirmation === 'sample') { select(null); save(createRoom(true)) }
    else if (confirmation) remove(confirmation)
    setConfirmation(null)
  }

  /** Palette clicks and drops share the same unsaved draft creation. */
  function addFurniture(preset: FurniturePreset, point?: { x: number; y: number }) {
    const position = point ? { x_cm: Math.round(point.x - preset.width / 2), y_cm: Math.round(point.y - preset.depth / 2) } : freePosition(room, preset.width, preset.depth) ?? { x_cm: 0, y_cm: 0 }
    const id = newElementId(preset.name.toLowerCase().replaceAll(' ', '_'))
    const item = { id, label: preset.name, w_cm: preset.width, d_cm: preset.depth, height_cm: preset.height, mode: 'fixed' as const, placement: { ...position, rotation: 0 as const } }
    select({ kind: 'furniture', id })
    setPreview({ ...room, owned_items: [...room.owned_items, item] })
  }

  function addElement(kind: ElementKind, point: { x: number; y: number }) {
    const added = addRoomElement(room, kind, point)
    select({ kind, id: added.id })
    setPreview(added.room)
  }

  return (
    <div className="room-editor">
      <div className="sample-actions"><button type="button" className="secondary" onClick={loadSample}>Open 17 m² example</button><span className="measure-help">{room.name}</span>
        {room.id === 'sample_room' && <details className="sample-notes"><summary>About the example</summary><p>Example measurements are estimates. Ceiling height 250 cm, radiator height 60 cm and window reserve 30 cm are demo assumptions. Measure your room before planning.</p></details>}
      </div>
      {error && <p role="alert" className="feedback error">{error}</p>}
      <section className="card planner" aria-labelledby="plan-title">
        <div className="canvas-workspace">
          <aside className="plan-library"><section className="plan-tools"><h2 id="plan-title">Floor plan</h2><p>Room elements</p><div className="plan-tool-group" aria-label="Room elements">
            {roomElements.map(({ kind, name }) => <button key={kind} type="button" draggable onDragStart={event => { event.dataTransfer.setData('application/roomcraft-element', kind); event.dataTransfer.effectAllowed = 'copy' }} onClick={() => select({ kind })}><PlanIcon name={kind} />{name}</button>)}
          </div></section>
            <FurniturePalette onAdd={preset => preset ? addFurniture(preset) : select({ kind: 'furniture' })} />
          </aside>
          <FloorPlan room={view} saved={room} selected={selection?.id} onSelect={id => id ? selectElement(id) : select(null)} onPreview={previewRoom} onAdd={addFurniture} onAddElement={addElement} />
          <section className="plan-inspector" aria-label="Room measurements">
            {selection?.id && <div className="inspector-heading"><h3>Edit measurements</h3></div>}
            {selection?.id ? <PieceForm key={selection.id} room={view} selection={selection} isNew={isNew} onSave={save} onClose={() => select(null)} onPreview={previewRoom} onRotate={direction => previewRoom(rotateItem(view, selection.id!, direction))} /> :
              <RoomMeasurements room={preview ?? room} onPreview={previewRoom} onSave={save} onCancel={() => select(null)} />}
            {selection?.id && <button className="text-button inspector-back" type="button" onClick={() => select(null)}><PlanIcon name="back" />Room measurements</button>}
          </section>
        </div>
        <ElementList elements={elements} selected={selection?.id} onSelect={selectElement} onRemove={setConfirmation} />
      </section>
      {selection && !selection.id && <PieceDialog room={room} selection={selection} onSave={save} onClose={() => select(null)} />}
      {confirmation && <ConfirmDialog title={confirmation === 'sample' ? 'Replace this room?' : `Remove ${confirmation.label}?`} description={confirmation === 'sample' ? 'Your current room and its furniture will be replaced by the example.' : 'This removes the element from your room. You can add it again later.'} action={confirmation === 'sample' ? 'Replace room' : 'Remove'} onConfirm={confirm} onCancel={() => setConfirmation(null)} />}
    </div>
  )
}
