import { useState } from 'react'
import { FloorPlan } from './components/FloorPlan'
import { PieceForm } from './components/PieceForm'
import { PlanLibrary } from './components/PlanLibrary'
import { RoomMeasurements } from './components/RoomMeasurements'
import { SlopedCeilings } from './components/SlopedCeilings'
import { PlanIcon } from './components/PlanIcon'
import { ConfirmDialog } from '../../components/ConfirmDialog'
import { useRoomHistory } from './interaction/useRoomHistory'
import type { ElementSelection as Selection, RoomElement } from './model/elements'
import { addFurniture as createFurniture } from './model/furniture'
import type { FurniturePreset } from './model/furniture'
import { addRoomElement, removeRoomElement, roomElementList } from './model/elements'
import type { ElementKind } from './model/elements'
import { createRoom } from './model/sample'
import { roomIssue } from './model/validation'
import { rotateItem } from './model/room'
import type { RoomDraft } from './model/room'
import './plan.css'

type Props = { room: RoomDraft; onChange: (room: RoomDraft) => void }

export default function PlanPage({ room, onChange }: Props) {
  const [selection, setSelection] = useState<Selection | null>(null)
  const [preview, setPreview] = useState<RoomDraft | null>(null)
  const [measurements, setMeasurements] = useState(false)
  const history = useRoomHistory(room, onChange, () => select(null))
  const [confirmation, setConfirmation] = useState<RoomElement | 'sample' | null>(null)
  const view = preview ?? room
  const error = roomIssue(view)
  const elements = roomElementList(view)
  const selectedElement = elements.find(item => item.id === selection?.id)

  function selectElement(id: string) {
    const element = elements.find(item => item.id === id || `${item.id}_clearance` === id)
    if (element && element.id !== selection?.id) select(element)
  }

  function select(next: Selection | null) {
    setPreview(null)
    setSelection(next)
  }

  /** Keep edits immediately. Conflicts stay visible until the user fixes them. */
  function save(next: RoomDraft) {
    history.save(next)
    setPreview(null)
  }

  function loadSample() {
    if (room.owned_items.length || room.revision > 1) {
      setConfirmation('sample')
      return
    }
    replaceWithSample()
  }

  function replaceWithSample() {
    select(null)
    save(createRoom(true))
  }

  function remove(element: Selection & { id: string }) {
    save(removeRoomElement(room, element.id))
    if (selection?.id === element.id) select(null)
  }

  function confirm() {
    if (confirmation === 'sample') replaceWithSample()
    else if (confirmation) remove(confirmation)
    setConfirmation(null)
  }

  function requestRemove() {
    if (selectedElement) setConfirmation(selectedElement)
  }

  function rotateSelection(direction: -1 | 1) {
    if (selection?.id) save(rotateItem(view, selection.id, direction))
  }

  /** Palette clicks and drops create the same editable piece. */
  function addFurniture(preset: FurniturePreset, point?: { x: number; y: number }) {
    const added = createFurniture(room, preset, point)
    select({ kind: 'furniture', id: added.id })
    save(added.room)
  }

  function addElement(kind: ElementKind, point: { x: number; y: number }) {
    const added = addRoomElement(room, kind, point)
    select({ kind, id: added.id })
    save(added.room)
  }

  return (
    <div className="room-editor">
      <div className="sample-actions">
        <button type="button" className="secondary" onClick={loadSample}>Open 17 m² example</button>
      </div>
      <section className="card planner" aria-labelledby="plan-title">
        <div className="canvas-workspace">
          <PlanLibrary room={room} onFurniture={addFurniture} onElement={addElement} />
          <FloorPlan room={view} saved={room} selected={selection?.id} error={error}
            measurements={measurements} onMeasurements={() => setMeasurements(!measurements)}
            onSelect={id => id ? selectElement(id) : select(null)} onPreview={setPreview} onCommit={save}
            onAdd={addFurniture} onAddElement={addElement} onRemove={requestRemove}
            onUndo={() => history.restore('undo')} onRedo={() => history.restore('redo')}
            canUndo={history.canUndo} canRedo={history.canRedo} />
          <section className="plan-inspector" aria-label="Properties">
            <div className="panel-head"><h2>Properties</h2></div>
            <div className="panel-body">
              {selection?.id ? (
                <PieceForm key={selection.id} room={view} selection={selection} measurements={measurements} onSave={save}
                  onClose={() => select(null)} onRotate={rotateSelection} />
              ) : <><RoomMeasurements room={view} onSave={save} /><SlopedCeilings room={view} onSave={save} /></>}
            </div>
            {selection?.id && (
              <div className="property-actions">
                <button type="button" className="delete-piece" aria-label={`Remove ${selectedElement?.label}`} onClick={requestRemove}>
                  <PlanIcon name="trash" />Delete
                </button>
              </div>
            )}
          </section>
        </div>
        <div className="sr-only" aria-label="Keyboard element selection">
          {elements.map(element => (
            <button key={element.id} type="button" aria-label={`Edit ${element.label}`}
              onFocus={() => selectElement(element.id)} onClick={() => selectElement(element.id)}>
              {element.label}
            </button>
          ))}
        </div>
      </section>
      {history.pending && (
        <ConfirmDialog title="Remove owned furniture?" description="This history change removes furniture from your room."
          action="Continue" onConfirm={history.confirm} onCancel={history.cancel} />
      )}
      {confirmation && (
        <ConfirmDialog title={confirmation === 'sample' ? 'Replace this room?' : `Remove ${confirmation.label}?`}
          description={confirmation === 'sample' ? 'Your current room and its furniture will be replaced by the example.' : 'This removes the element from your room. You can add it again later.'}
          action={confirmation === 'sample' ? 'Replace room' : 'Remove'} onConfirm={confirm} onCancel={() => setConfirmation(null)} />
      )}
    </div>
  )
}
