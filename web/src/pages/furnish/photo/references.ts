import { ownedRects, roomSize, wallNames, wallRect } from '../../plan/model/room'
import type { RoomDraft } from '../../plan/model/room'
import type { Vec3 } from './camera'
import { isMockFurniture } from '../mocks'

/**
 * Points a person can find both in a photo and in their plan: room corners, door edges,
 * radiator corners and furniture corners. Ids are stable for a given element, so a mark keeps
 * its meaning when the plan is edited; the 3D position always comes from the current plan.
 */
export type Reference = {
  id: string
  group: string
  label: string
  world: Vec3
  /** On the floor: marks here also tell us where something stands, in cm. */
  floor: boolean
  /** The element this point belongs to, for disagreement hints. */
  element: string
  elementLabel: string
}

/** Footprint corners in plan order: top-left, top-right, bottom-right, bottom-left. */
const CORNERS = ['top-left', 'top-right', 'bottom-right', 'bottom-left']
const cornerAt = (x0: number, y0: number, x1: number, y1: number, corner: number): [number, number] =>
  [[x0, y0], [x1, y0], [x1, y1], [x0, y1]][corner] as [number, number]

export function references(room: RoomDraft): Reference[] {
  const [w, d] = roomSize(room), h = room.ceiling_height_cm
  const out: Reference[] = []
  const wallPair = ['Top wall × left wall', 'Top wall × right wall', 'Bottom wall × right wall', 'Bottom wall × left wall']
  for (let corner = 0; corner < 4; corner++) {
    const [x, y] = cornerAt(0, 0, w, d, corner)
    out.push({ id: `room:floor:${corner}`, group: 'Room corners', label: `Floor corner · ${wallPair[corner]}`, world: [x, y, 0], floor: true, element: 'room', elementLabel: 'room' })
  }
  for (let corner = 0; corner < 4; corner++) {
    const [x, y] = cornerAt(0, 0, w, d, corner)
    out.push({ id: `room:ceiling:${corner}`, group: 'Room corners', label: `Ceiling corner · ${wallPair[corner]}`, world: [x, y, h], floor: false, element: 'room', elementLabel: 'ceiling' })
  }
  for (const opening of room.openings.filter(o => o.kind === 'door')) {
    const wall = wallNames[opening.wall].toLowerCase()
    // Along the clockwise wall: "start" is at offset_cm, "end" at offset_cm + width_cm.
    for (const [end, offset] of [['start', opening.offset_cm], ['end', opening.offset_cm + opening.width_cm]] as const) {
      const p = wallRect(room, opening.wall, offset, 0, 0)
      out.push({ id: `opening:${opening.id}:${end}`, group: 'Doors and radiators', label: `Door opening at the floor · ${end === 'start' ? 'first' : 'second'} edge on the ${wall}`, world: [p.x_cm, p.y_cm, 0], floor: true, element: opening.id, elementLabel: 'door' })
    }
  }
  for (const obstacle of room.obstacles) {
    const name = obstacle.label || 'Radiator'
    for (let corner = 0; corner < 4; corner++) {
      const [x, y] = cornerAt(obstacle.x_cm, obstacle.y_cm, obstacle.x_cm + obstacle.w_cm, obstacle.y_cm + obstacle.d_cm, corner)
      out.push({ id: `obstacle:${obstacle.id}:top:${corner}`, group: 'Doors and radiators', label: `${name} top · ${CORNERS[corner]} corner (plan view)`, world: [x, y, obstacle.height_cm], floor: false, element: obstacle.id, elementLabel: name.toLowerCase() })
    }
  }
  // Mock furniture is not in the photo, so it can never be marked there.
  for (const rect of ownedRects(room).filter(rect => !isMockFurniture(rect.id))) {
    const item = room.owned_items.find(owned => owned.id === rect.id)!
    const name = item.label || 'Furniture'
    for (const level of ['floor', 'top'] as const) {
      for (let corner = 0; corner < 4; corner++) {
        const [x, y] = cornerAt(rect.x_cm, rect.y_cm, rect.x_cm + rect.w_cm, rect.y_cm + rect.d_cm, corner)
        out.push({
          id: `item:${item.id}:${level}:${corner}`, group: name,
          label: `${name} · ${level === 'floor' ? 'at the floor' : `top (${item.height_cm} cm)`} · ${CORNERS[corner]} corner (plan view)`,
          world: [x, y, level === 'floor' ? 0 : item.height_cm], floor: level === 'floor', element: item.id, elementLabel: name.toLowerCase(),
        })
      }
    }
  }
  return out
}
