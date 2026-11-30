import { expect, test } from 'vitest'
import { blockedAreas, createRoom, roomIssue, wallRect } from './room'

test('the prototype sample is a structurally valid draft', () => {
  expect(roomIssue(createRoom(true))).toBe('')
  expect(blockedAreas(createRoom(true))).toHaveLength(3)
})

test('rejects fractional and invalid heights; accepts whole centimetres at the limit', () => {
  const room = createRoom(false)
  for (const height of [0, -1, 850.1, NaN, Infinity]) {
    expect(roomIssue({ ...room, ceiling_height_cm: height })).not.toBe('')
  }
  expect(roomIssue({ ...room, ceiling_height_cm: 850 })).toBe('')
})

test('wall offsets follow all four clockwise wall directions', () => {
  const room = createRoom(true)
  expect(wallRect(room, 0, 10, 80, 20)).toMatchObject({ x_cm: 10, y_cm: 0, w_cm: 80, d_cm: 20 })
  expect(wallRect(room, 1, 10, 80, 20)).toMatchObject({ x_cm: 320, y_cm: 10, w_cm: 20, d_cm: 80 })
  expect(wallRect(room, 2, 10, 80, 20)).toMatchObject({ x_cm: 250, y_cm: 480, w_cm: 80, d_cm: 20 })
  expect(wallRect(room, 3, 10, 80, 20)).toMatchObject({ x_cm: 0, y_cm: 410, w_cm: 20, d_cm: 80 })
})

test('openings may touch but must not overlap or extend past their wall', () => {
  const room = createRoom(false)
  room.openings = [
    { id: 'door', kind: 'door', wall: 0, offset_cm: 0, width_cm: 80, hinge: 'start', swing: 'inward' },
    { id: 'window', kind: 'window', wall: 0, offset_cm: 80, width_cm: 310, sill_height_cm: 90 },
  ]
  expect(roomIssue(room)).toBe('')
  room.openings[1].offset_cm = 79
  expect(roomIssue(room)).toContain('overlap')
  room.openings[1].offset_cm = 81
  expect(roomIssue(room)).toContain('fit on its wall')
})

test('door swing must fit inside the room; outward doors reserve no floor area', () => {
  const room = createRoom(false)
  const door = { id: 'door', kind: 'door' as const, wall: 0, offset_cm: 0, width_cm: 325, hinge: 'start' as const, swing: 'inward' as const }
  room.openings = [door]
  expect(roomIssue(room)).toBe('')
  door.width_cm = 326
  expect(roomIssue(room)).toContain('inside the room')
  room.openings = [{ ...door, swing: 'outward' }]
  expect(blockedAreas(room)).toHaveLength(0)
})

test('window sill and item height respect the ceiling boundary', () => {
  const room = createRoom(false)
  const window = { id: 'window', kind: 'window' as const, wall: 0, offset_cm: 0, width_cm: 80, sill_height_cm: 249 }
  room.openings = [window]
  room.obstacles = [{ id: 'heater', kind: 'radiator', x_cm: 0, y_cm: 0, w_cm: 20, d_cm: 20, height_cm: 250 }]
  expect(roomIssue(room)).toBe('')
  window.sill_height_cm = 250
  expect(roomIssue(room)).toContain('below the ceiling')
  window.sill_height_cm = 249
  room.obstacles[0].height_cm = 251
  expect(roomIssue(room)).toContain('height')
})

test('radiators stay wall-mounted and reserved rectangles stay inside the room', () => {
  const room = createRoom(false)
  const radiator = { id: 'heater', kind: 'radiator' as const, x_cm: 0, y_cm: 1, w_cm: 20, d_cm: 20, height_cm: 60 }
  room.obstacles = [radiator]
  room.keep_free_zones = [{ id: 'reserve', x_cm: 370, y_cm: 305, w_cm: 20, d_cm: 20 }]
  expect(roomIssue(room)).toBe('')
  radiator.x_cm = 1
  expect(roomIssue(room)).toContain('against a wall')
  radiator.x_cm = 0
  room.keep_free_zones[0].x_cm = 371
  expect(roomIssue(room)).toContain('inside the room')
})

test('owned furniture may touch a blocked area but cannot overlap it', () => {
  const room = createRoom(false)
  room.keep_free_zones = [{ id: 'reserved', x_cm: 0, y_cm: 0, w_cm: 80, d_cm: 50 }]
  room.owned_items = [{ id: 'chair', label: 'Chair', w_cm: 40, d_cm: 40, height_cm: 80, mode: 'fixed', placement: { x_cm: 80, y_cm: 0, rotation: 0 } }]
  expect(roomIssue(room)).toBe('')
  room.owned_items[0].placement!.x_cm = 79
  expect(roomIssue(room)).toContain('overlaps a blocked area')
  room.owned_items[0].placement!.x_cm = 80
  room.owned_items.push({ ...room.owned_items[0], id: 'chair_2', placement: { x_cm: 120, y_cm: 0, rotation: 0 } })
  expect(roomIssue(room)).toBe('')
  room.owned_items[1].placement!.x_cm = 119
  expect(roomIssue(room)).toContain('another piece')
})
