import { newElementId, snapToWall, wallRect } from './room'
import type { PieceKind, RoomDraft } from './room'

export type ElementKind = Exclude<PieceKind, 'furniture'>
export type ElementSelection = { kind: PieceKind; id?: string }
export const roomElements: Array<{ kind: ElementKind; name: string }> = [
  { kind: 'door', name: 'Door' }, { kind: 'window', name: 'Window' },
  { kind: 'radiator', name: 'Radiator' }, { kind: 'reserved', name: 'Reserved area' },
]

export function droppedElement(data: DataTransfer): ElementKind | undefined {
  return roomElements.find(element => element.kind === data.getData('application/roomcraft-element'))?.kind
}

/** Dropping creates an unsaved element. Add still validates the complete room. */
export function addRoomElement(room: RoomDraft, kind: ElementKind, point: { x: number; y: number }) {
  const next = structuredClone(room), id = newElementId(kind)
  const { wall, offset } = snapToWall(room, point, 80, 0)
  if (kind === 'door') {
    next.openings.push({ id, kind, wall, offset_cm: offset, width_cm: 80, hinge: 'start', swing: 'inward' })
  } else if (kind === 'window') {
    next.openings.push({ id, kind, wall, offset_cm: offset, width_cm: 80, sill_height_cm: 90 })
    next.keep_free_zones.push({ ...wallRect(room, wall, offset, 80, 30), id: `${id}_clearance`, label: 'Window access' })
  } else if (kind === 'radiator') {
    next.obstacles.push({ ...wallRect(room, wall, offset, 80, 17), id, kind, label: 'Radiator', height_cm: 60 })
  } else {
    next.keep_free_zones.push({ id, label: 'Reserved area', x_cm: Math.round(point.x - 40), y_cm: Math.round(point.y - 25), w_cm: 80, d_cm: 50 })
  }
  return { room: next, id }
}
