import { expect, it } from 'vitest'
import { accessMarkers3d } from './accessMarkers3d'
import { createRoom } from '../model/sample'

it('omits the direction arrow for a plant while retaining explicit access sides', () => {
  const room = createRoom(true)
  const item = room.owned_items[0]
  item.id = 'floor_plant'; item.label = 'Floor plant'
  expect(accessMarkers3d(room, item.id)?.children).toHaveLength(0)
  room.owned_item_info = { [item.id]: { access_sides: ['front'] } }
  expect(accessMarkers3d(room, item.id)?.children).toHaveLength(1)
})

it('places the front and selected sides relative to a rotated furniture piece', () => {
  const room = createRoom(true)
  const item = room.owned_items[0]
  item.placement!.rotation = 90
  room.owned_item_info = { [item.id]: { access_sides: ['front', 'left'] } }
  const marks = accessMarkers3d(room, item.id)!
  const [front, left, arrow] = marks.children
  expect(marks.children).toHaveLength(3)
  expect(front.getWorldPosition(front.position.clone()).x).toBeCloseTo(item.placement!.x_cm / 100)
  expect(left.getWorldPosition(left.position.clone()).z).toBeCloseTo(item.placement!.y_cm / 100)
  expect(arrow.getWorldPosition(arrow.position.clone()).x).toBeLessThan(marks.position.x)
  expect(marks.position.y).toBeGreaterThan(item.height_cm / 100)

  room.owned_item_info[item.id].access_sides = ['left']
  expect(accessMarkers3d(room, item.id)?.children).toHaveLength(2)
  expect(accessMarkers3d(room, undefined)).toBeUndefined()
})
