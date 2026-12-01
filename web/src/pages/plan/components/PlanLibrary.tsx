import { roomSize } from '../model/room'
import type { RoomDraft } from '../model/room'
import { roomElements } from '../model/elements'
import type { ElementKind } from '../model/elements'
import { customPiece } from '../model/furniture'
import type { FurniturePreset } from '../model/furniture'
import { FurniturePalette } from './FurniturePalette'
import { PlanIcon } from './PlanIcon'

type Props = {
  room: RoomDraft
  onFurniture: (preset: FurniturePreset) => void
  onElement: (kind: ElementKind, point: { x: number; y: number }) => void
}

export function PlanLibrary({ room, onFurniture, onElement }: Props) {
  const [width, depth] = roomSize(room)

  function dragElement(event: React.DragEvent<HTMLButtonElement>, kind: ElementKind) {
    event.dataTransfer.setData('application/roomcraft-element', kind)
    event.dataTransfer.effectAllowed = 'copy'
  }

  return (
    <aside className="plan-library">
      <div className="panel-head"><h2 id="plan-title">Room elements</h2></div>
      <div className="panel-body">
        <section className="plan-tools">
          <h3>Architecture</h3>
          <div className="plan-tool-group" aria-label="Room elements">
            {roomElements.map(({ kind, name }) => (
              <button key={kind} type="button" aria-label={name} draggable
                onDragStart={event => dragElement(event, kind)}
                onClick={() => onElement(kind, { x: width / 2, y: kind === 'reserved' ? depth / 2 : 0 })}>
                <PlanIcon name={kind} />{kind === 'reserved' ? 'Reserved' : name}
              </button>
            ))}
          </div>
        </section>
        <FurniturePalette onAdd={preset => onFurniture(preset ?? customPiece)} />
      </div>
    </aside>
  )
}
