import { newElementId, snapToWall, wallRect } from './room'
import type { PieceKind, RoomDraft } from './room'

export type ElementKind = Exclude<PieceKind, 'furniture'>
export type ElementSelection = { kind: PieceKind; id?: string }
export type RoomElement = ElementSelection & { id: string; label: string }
export const roomElements: Array<{ kind: ElementKind; name: string }> = [
  { kind: 'door', name: 'Door' }, { kind: 'window', name: 'Window' },
  { kind: 'radiator', name: 'Radiator' }, { kind: 'reserved', name: 'Reserved area' },
]

/** Centimetres at creation. Depth includes the swing or window reserve. */
export const elementSizes = {
  door: { width: 80, depth: 80 }, window: { width: 80, depth: 10 },
  radiator: { width: 80, depth: 17 }, reserved: { width: 80, depth: 50 },
}

export function droppedElement(data: DataTransfer): ElementKind | undefined {
  return roomElements.find(element => element.kind === data.getData('application/roomcraft-element'))?.kind
}

/** Clearance zones belong to their window and are not separate editable items. */
export function roomElementList(room: RoomDraft): RoomElement[] {
  return [
    ...room.openings.map(item => ({ kind: item.kind, id: item.id, label: `${item.kind === 'door' ? 'Door' : 'Window'} · ${item.width_cm} cm` })),
    ...room.obstacles.map(item => ({ kind: 'radiator' as const, id: item.id, label: item.label ?? 'Radiator' })),
    ...room.keep_free_zones.filter(item => !item.id.endsWith('_clearance')).map(item => ({ kind: 'reserved' as const, id: item.id, label: item.label ?? 'Reserved area' })),
    ...room.owned_items.map(item => ({ kind: 'furniture' as const, id: item.id, label: item.label })),
  ]
}

/** Remove the selected item together with its associated window clearance. */
export function removeRoomElement(room: RoomDraft, id: string): RoomDraft {
  const next = structuredClone(room)
  delete next.owned_item_info?.[id]
  delete next.piece_shapes?.[id]
  delete next.radiator_walls?.[id]
  delete next.window_clearance_depths?.[id]
  return {
    ...next,
    openings: room.openings.filter(item => item.id !== id),
    obstacles: room.obstacles.filter(item => item.id !== id),
    keep_free_zones: room.keep_free_zones.filter(item => item.id !== id && item.id !== `${id}_clearance`),
    owned_items: room.owned_items.filter(item => item.id !== id),
  }
}

/** Create a wall-snapped element without mutating the current draft. */
export function addRoomElement(room: RoomDraft, kind: ElementKind, point: { x: number; y: number }) {
  const next = structuredClone(room), id = newElementId(kind)
  const { width, depth } = elementSizes[kind]
  const { wall, offset } = snapToWall(room, point, width, 0)
  if (kind === 'door') {
    next.openings.push({ id, kind, wall, offset_cm: offset, width_cm: width, hinge: 'start', swing: 'inward' })
  } else if (kind === 'window') {
    next.openings.push({ id, kind, wall, offset_cm: offset, width_cm: width, sill_height_cm: 90 })
    next.keep_free_zones.push({ ...wallRect(room, wall, offset, width, depth), id: `${id}_clearance`, label: 'Window access' })
  } else if (kind === 'radiator') {
    next.obstacles.push({ ...wallRect(room, wall, offset, width, depth), id, kind, label: 'Radiator', height_cm: 60 })
    next.radiator_walls = { ...next.radiator_walls, [id]: wall }
  } else {
    next.keep_free_zones.push({ id, label: 'Reserved area', x_cm: Math.round(point.x - width/2), y_cm: Math.round(point.y - depth/2), w_cm: width, d_cm: depth })
  }
  return { room: next, id }
}
