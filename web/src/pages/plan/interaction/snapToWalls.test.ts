import { expect, test } from 'vitest'
import { createRoom } from '../model/sample'
import { ownedRects } from '../model/room'
import { snapToWalls } from './snapToWalls'

test('five centimetres snaps, six does not', () => {
  const room = createRoom(false)
  room.owned_items = [{ id: 'desk', label: 'Desk', w_cm: 50, d_cm: 50, height_cm: 75,
    mode: 'fixed', placement: { x_cm: 50, y_cm: 100, rotation: 0 } }]
  expect(snapToWalls(room, ownedRects(room)[0], 5, 100, 5).x).toBe(0)
  expect(snapToWalls(room, ownedRects(room)[0], 6, 100, 5).x).toBe(6)
})

test.each([0, 90, 180, 270] as const)('snaps the rotated footprint to every wall at %s degrees', rotation => {
  const room = createRoom(false)
  room.owned_items = [{ id: 'desk', label: 'Desk', w_cm: 100, d_cm: 50, height_cm: 75,
    mode: 'fixed', placement: { x_cm: 100, y_cm: 100, rotation } }]
  const item = ownedRects(room)[0]
  const right = 390 - item.w_cm, bottom = 325 - item.d_cm
  expect(snapToWalls(room, item, 8, 100, 8)).toEqual({ x: 0, y: 100 })
  expect(snapToWalls(room, item, -8, 100, 8)).toEqual({ x: 0, y: 100 })
  expect(snapToWalls(room, item, right - 8, bottom + 8, 8)).toEqual({ x: right, y: bottom })
  expect(snapToWalls(room, item, 100, 8, 8)).toEqual({ x: 100, y: 0 })
  expect(snapToWalls(room, item, 9, 100, 8)).toEqual({ x: 9, y: 100 })
  expect(snapToWalls(room, item, 8, 100, 4)).toEqual({ x: 8, y: 100 })
})

test('does not clamp oversized furniture or alter exact typed positions', () => {
  const room = createRoom(false)
  room.owned_items = [{ id: 'bed', label: 'Bed', w_cm: 400, d_cm: 50, height_cm: 75,
    mode: 'fixed', placement: { x_cm: 3, y_cm: 100, rotation: 0 } }]
  expect(snapToWalls(room, ownedRects(room)[0], 3, 100, 8)).toEqual({ x: 3, y: 100 })
  expect(room.owned_items[0].placement!.x_cm).toBe(3)
})
