import { expect, test } from 'vitest'
import { createRoom } from './sample'
import { addSlope, ceilingAtDistance, headroom, removeSlope, slopeArea, updateSlope } from './slopes'
import { roomIssue, roomIssues } from './validation'
import type { RoomDraft } from './room'

/** Empty 390 x 325 cm room, ceiling 250 cm, slope on the top wall: 100 cm at the wall, full height 150 cm in. */
function attic(): RoomDraft {
  const room = createRoom(false)
  room.sloped_zones = [{ id: 'slope_top', wall: 0, low_height_cm: 100, full_height_at_cm: 150 }]
  return room
}

const desk = (x: number, y: number, height: number, rotation: 0 | 90 | 180 | 270 = 0) => ({ id: 'desk', label: 'Desk', w_cm: 120, d_cm: 60, height_cm: height,
  mode: 'fixed' as const, placement: { x_cm: x, y_cm: y, rotation } })

test('the ceiling rises linearly from the knee wall and stops at the room height', () => {
  const room = attic(), zone = room.sloped_zones[0]
  expect(ceilingAtDistance(room, zone, 0)).toBe(100)
  expect(ceilingAtDistance(room, zone, 75)).toBe(175)
  expect(ceilingAtDistance(room, zone, 150)).toBe(250)
  expect(ceilingAtDistance(room, zone, 400)).toBe(250)
})

test('headroom uses the side of a footprint nearest each sloped wall', () => {
  const room = attic()
  expect(headroom(room, { x_cm: 0, y_cm: 30, w_cm: 120, d_cm: 60 })).toEqual({ height_cm: 130, zone: room.sloped_zones[0] })
  // A second slope on the left wall is lower for a piece in the corner.
  room.sloped_zones.push({ id: 'slope_left', wall: 3, low_height_cm: 80, full_height_at_cm: 200 })
  expect(headroom(room, { x_cm: 10, y_cm: 100, w_cm: 50, d_cm: 50 }).zone?.id).toBe('slope_left')
  expect(headroom(room, { x_cm: 200, y_cm: 300, w_cm: 50, d_cm: 50 })).toEqual({ height_cm: 250 })
})

test('furniture taller than the sloped ceiling above it is a draft conflict; the boundary fits', () => {
  const room = attic()
  // 30 cm from the wall the ceiling is 130 cm: a 131 cm piece hits it, a 130 cm piece fits.
  room.owned_items = [desk(0, 30, 131)]
  expect(roomIssues(room)).toEqual([{ ids: ['desk', 'slope_top'],
    message: 'Desk is 131 cm tall, but the sloped ceiling above it is only 130 cm. Move it further from the top wall.' }])
  room.owned_items = [desk(0, 30, 130)]
  expect(roomIssues(room)).toEqual([])
  // A rotated piece uses its rotated footprint: 120 cm deep, nearest side 10 cm from the wall.
  room.owned_items = [desk(0, 10, 120, 90)]
  expect(roomIssue(room)).toMatch(/only 110 cm/)
})

test('radiators and other obstacles must also fit below the slope', () => {
  const room = attic()
  room.obstacles = [{ id: 'radiator', kind: 'radiator', x_cm: 100, y_cm: 0, w_cm: 100, d_cm: 10, height_cm: 101 }]
  expect(roomIssue(room)).toBe('Radiator is 101 cm tall, but the sloped ceiling above it is only 100 cm. Move it further from the top wall.')
})

test('invalid slopes get one clear message each and skip the headroom check', () => {
  const room = attic()
  room.owned_items = [desk(0, 0, 200)]
  room.sloped_zones[0].low_height_cm = 250
  expect(roomIssues(room)).toEqual([{ message: 'The ceiling at the wall must be lower than the room height.', ids: ['slope_top'] }])
  room.sloped_zones = [{ id: 'a', wall: 1, low_height_cm: 100, full_height_at_cm: 100 }, { id: 'b', wall: 1, low_height_cm: 100, full_height_at_cm: 100 }]
  room.owned_items = []
  expect(roomIssue(room)).toBe('The right wall already has a sloped ceiling.')
})

test('add, update and remove keep one slope per wall and draw the sloped area inside the room', () => {
  let room = addSlope(createRoom(false), 2)
  const zone = room.sloped_zones[0]
  expect(zone).toMatchObject({ wall: 2, low_height_cm: 125, full_height_at_cm: 150 })
  expect(zone.id).toMatch(/^slope_[0-9a-f]+$/)
  expect(slopeArea(room, zone)).toEqual({ id: zone.id, x_cm: 0, y_cm: 175, w_cm: 390, d_cm: 150 })
  room = updateSlope(room, zone.id, { full_height_at_cm: 900 })
  expect(slopeArea(room, room.sloped_zones[0])).toMatchObject({ y_cm: 0, d_cm: 325 })
  expect(removeSlope(room, zone.id).sloped_zones).toEqual([])
})
