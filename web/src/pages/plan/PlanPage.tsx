import { useState } from 'react'
import { FloorPlan } from './components/FloorPlan'
import { PieceForm } from './components/PieceForm'
import { PlanLibrary } from './components/PlanLibrary'
import { RoomMeasurements } from './components/RoomMeasurements'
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
import { FurnishPanels } from '../furnish/FurnishPanels'
import type { Pick } from '../picks/picks'
import { furnishDraftIssue, furnishIssue, isMockFurniture } from '../furnish/mocks'
import { studioProducts, type ProductChoice } from '../furnish/products'
import { StudioAssistant, type ChatAttachment } from '../furnish/StudioAssistant'

type Props = {
  room: RoomDraft; onChange: (room: RoomDraft) => void; picks?: Pick[]; photos?: File[]; pins?: string[]; onPin?: (id: string) => void
  /** Called after the room is replaced by the 17 m² example, so state kept outside the room (Furnish pieces) can be cleared. */
  onReplaceRoom?: () => void
  onValidityChange?: (valid: boolean) => void
}

export default function PlanPage({ room, onChange, picks, photos, pins = [], onPin, onReplaceRoom, onValidityChange }: Props) {
  const furnishing = picks !== undefined
  const [rejection, setRejection] = useState({ message: '', version: 0, revision: room.revision })
  const rejectionMessage = rejection.revision === room.revision ? rejection.message : ''
  const [discuss, setDiscuss] = useState<ChatAttachment | null>(null)
  const [selection, setSelection] = useState<Selection | null>(null)
  const [furnitureTab, setFurnitureTab] = useState<'suggestions' | 'plan'>('suggestions')
  const [preview, setPreview] = useState<RoomDraft | null>(null)
  const [measurements, setMeasurements] = useState(false)
  const history = useRoomHistory(room, onChange, () => select(null), accept)
  const [confirmation, setConfirmation] = useState<RoomElement | 'sample' | null>(null)
  const view = preview ?? room
  const error = furnishing ? furnishDraftIssue(view) : roomIssue(view)
  const elements = roomElementList(view).filter(item => !furnishing || item.kind === 'furniture')
  const selectedElement = elements.find(item => item.id === selection?.id)

  function selectElement(id: string) {
    const element = elements.find(item => item.id === id || `${item.id}_clearance` === id)
    if (element) {
      if (furnishing && isMockFurniture(element.id)) setFurnitureTab('plan')
      if (element.id !== selection?.id) select(element)
    }
  }

  function select(next: Selection | null) {
    onValidityChange?.(true)
    setPreview(null)
    setSelection(next)
  }

  /** Plan keeps editable conflicts; Furnish rejects them without moving the piece. */
  function accept(next: RoomDraft) {
    const issue = furnishing ? furnishIssue(room, next, pins) : ''
    setRejection(previous => ({ message: issue, version: previous.version + (issue ? 1 : 0), revision: room.revision }))
    return !issue
  }

  function save(next: RoomDraft) {
    setPreview(null)
    if (!accept(next)) return false
    history.save(next)
    return true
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
    onReplaceRoom?.()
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
    if (selectedElement) {
      setConfirmation(selectedElement)
    }
  }

  function rotateSelection(direction: -1 | 1) {
    if (selection?.id) save(rotateItem(view, selection.id, direction))
  }

  /** Palette clicks and drops create the same editable piece. */
  function addFurniture(preset: FurniturePreset, point?: { x: number; y: number }) {
    const added = createFurniture(room, preset, point, furnishing ? 'mock_' : '')
    if (save(added.room)) select({ kind: 'furniture', id: added.id })
  }

  function addElement(kind: ElementKind, point: { x: number; y: number }) {
    const added = addRoomElement(room, kind, point)
    select({ kind, id: added.id })
    save(added.room)
  }

  /** One code-checked history entry, whether chosen by click, drop or the demo button. */
  function addProducts(choices: ProductChoice[], point?: { x: number; y: number }) {
    let next = room, last = '', count = 0
    for (const choice of choices) {
      const added = createFurniture(next, choice.product.preset, point, 'mock_')
      added.room.owned_items = added.room.owned_items.map(item => item.id === added.id ? {
        ...item, label: choice.product.name, product_id: choice.product.id, finish: choice.finish,
      } : item)
      if (furnishIssue(next, added.room, pins)) {
        if (choices.length === 1) save(added.room)
        continue
      }
      next = added.room; last = added.id; count++
    }
    if (count && save(next)) {
      select({ kind: 'furniture', id: last })
      setFurnitureTab('plan')
    }
    return count
  }

  const floor = <FloorPlan furnitureOnly={furnishing} locked={pins} photos={photos} room={view} saved={room} selected={selection?.id} error={furnishing ? '' : error}
    onDiscuss={furnishing ? id => {
      const item = room.owned_items.find(item => item.id === id)
      if (!item) return
      const product = studioProducts.find(product => product.id === (item as { product_id?: string }).product_id)
      select(null)
      setDiscuss({ product: product ?? { name: item.label ?? 'Furniture' } })
    } : undefined} onProductDrop={furnishing ? (choice, point) => { addProducts([choice], point) } : undefined}
    measurements={measurements} onMeasurements={() => setMeasurements(!measurements)}
    onSelect={id => id ? selectElement(id) : select(null)} onPreview={setPreview} onCommit={save}
    onAdd={addFurniture} onAddElement={addElement} onRemove={requestRemove}
    onUndo={() => history.restore('undo')} onRedo={() => history.restore('redo')}
    canUndo={history.canUndo} canRedo={history.canRedo} />
  const pieceForm = selection?.id && <PieceForm key={`${selection.id}-${rejection.version}`} compact={furnishing} mock={isMockFurniture(selection.id)} room={view} selection={selection} measurements={measurements} onSave={save}
    onClose={() => select(null)} onRotate={rotateSelection} />

  return (
    <div className={`room-editor${furnishing ? ' furnish-editor' : ''}`} onKeyDown={event => {
      if (!furnishing || event.defaultPrevented || confirmation || history.pending || !['Delete', 'Backspace'].includes(event.key)) return
      if ((event.target as HTMLElement).closest('input, textarea, select, [contenteditable="true"]')) return
      if (selectedElement) { event.preventDefault(); requestRemove() }
    }}>
      {!furnishing && <div className="sample-actions">
        <button type="button" className="secondary" onClick={loadSample}>Open 17 m² example</button>
      </div>}
      <section className="card planner" aria-labelledby={furnishing ? undefined : 'plan-title'} aria-label={furnishing ? 'Furnishing workspace' : undefined}>
        <div className="canvas-workspace">
          {furnishing ? <StudioAssistant attachment={discuss} onAttach={setDiscuss} onChoose={() => addProducts(studioProducts.filter(product => ['micke', 'felia'].includes(product.id)).map(product => ({ product, finish: 'oak' })))} /> : <PlanLibrary room={room} onFurniture={addFurniture} onElement={addElement} />}
          {furnishing ? <div className="studio-center">{floor}
            {(rejectionMessage || error) && <p role="alert" className="furnish-error">{rejectionMessage ? `${rejectionMessage} Your last edit was not applied.` : error}</p>}
          </div> : floor}
          {furnishing ? <FurnishPanels selected={selection?.id} onSelect={selectElement} tab={furnitureTab} onTab={setFurnitureTab} items={room.owned_items} pins={pins} onPin={onPin} onRotate={(id, direction) => save(rotateItem(room, id, direction))} onAdd={choice => addProducts([choice])} onAsk={setDiscuss}
            onFinish={(id, finish) => save({ ...room, owned_items: room.owned_items.map(item => item.id === id ? { ...item, finish } : item) })}
            onRemove={id => { const element = elements.find(item => item.id === id); if (element && isMockFurniture(id)) setConfirmation(element) }} /> : <section className="plan-inspector" aria-label="Properties">
            <div className="panel-head"><h2>{furnishing ? 'Furniture in your room' : 'Properties'}</h2></div>
            <div className="panel-body">
              {pieceForm || <RoomMeasurements room={view} onSave={save} onValidityChange={onValidityChange} />}
            </div>
            {selection?.id && (
              <div className="property-actions">
                <button type="button" className="delete-piece" aria-label={`Remove ${selectedElement?.label}`} onClick={requestRemove}>
                  <PlanIcon name="trash" />Delete
                </button>
              </div>
            )}
          </section>}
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
