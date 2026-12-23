import { expect, test } from 'vitest'
import { createRoom } from './sample'
import { addFurniture } from './furniture'
import { addRoomElement } from './elements'
import { elementAt, moveItem, resizeRoom, resizeWall, roomSize } from './room'
import { pieceDetails, readPiece } from './pieces'
import { roomIssue, roomIssues } from './validation'

test('automatic placement finds a one-centimetre-aligned gap and tries rotation', () => {
  let room = resizeRoom(createRoom(false), 100, 205)
  room.keep_free_zones = [{ id: 'reserved', x_cm: 0, y_cm: 0, w_cm: 5, d_cm: 205 }]
  const bed = { name: 'Test bed', width: 94, depth: 205, height: 55 }
  const fitted = addFurniture(room, bed).room
  expect(fitted.owned_items[0].placement).toMatchObject({ x_cm: 5, y_cm: 0 })
  expect(roomIssue(fitted)).toBe('')
  room = resizeRoom(createRoom(false), 205, 100)
  expect(addFurniture(room, bed).room.owned_items[0].placement).toEqual({ x_cm: 0, y_cm: 0, rotation: 90 })
})

test.each([[10, 30], [80, 17], [17, 80]])('radiator %i by %i keeps wall-relative dimensions through moves and corner edits', (width, depth) => {
  const added = addRoomElement(createRoom(false), 'radiator', { x: 195, y: 0 })
  let room = added.room
  Object.assign(room.obstacles[0], { w_cm: width, d_cm: depth })
  room = moveItem(room, added.id, 150, 0)
  expect(pieceDetails(room, { kind: 'radiator', id: added.id })).toMatchObject({ width, depth, wall: 0 })
  room = moveItem(room, added.id, -width / 2, 325 - width / 2 - depth / 2)
  const details = pieceDetails(room, { kind: 'radiator', id: added.id })
  expect(details).toMatchObject({ width, depth, wall: 3 })
  const data = new FormData()
  for (const [key, value] of Object.entries({ label: 'Radiator', width, depth, height: 61 })) data.set(key, String(value))
  const edited = readPiece(room, { kind: 'radiator', id: added.id }, data)
  expect(typeof edited).not.toBe('string')
  if (typeof edited !== 'string') expect(roomIssue(edited)).toBe('')
})

test('the last drawn smaller piece is selected inside an overlap', () => {
  let room = addFurniture(createRoom(false), { name: 'Large', width: 150, depth: 100, height: 80 }, { x: 175, y: 150 }).room
  const small = addFurniture(room, { name: 'Small', width: 40, depth: 40, height: 80 }, { x: 140, y: 140 })
  room = small.room
  expect(elementAt(room, 140, 140, 0)?.id).toBe(small.id)
})

test('door swing blocks a radiator, with tangent contact allowed', () => {
  let room = addRoomElement(createRoom(false), 'door', { x: 195, y: 0 }).room
  const radiator = addRoomElement(room, 'radiator', { x: 195, y: 0 })
  room = radiator.room
  expect(roomIssue(room)).toContain('overlaps')
  room = moveItem(room, radiator.id, 235, 0)
  expect(roomIssue(room)).toBe('')
})

test('wall origin metadata records the translation to apply to separately held furnishings', () => {
  const room = resizeWall(createRoom(false), 3, -50)
  expect(roomSize(room)).toEqual([440, 325])
  expect(room.origin_offset).toEqual({ x_cm: -50, y_cm: 0 })
})


test('radiators added in the same millisecond have distinct IDs and report overlap', () => {
  const first = addRoomElement(createRoom(false), 'radiator', { x: 195, y: 0 })
  const second = addRoomElement(first.room, 'radiator', { x: 195, y: 0 })
  expect(second.id).not.toBe(first.id)
  expect(roomIssues(second.room)).toContainEqual({ code: 'obstacle-overlap', message: 'Radiator overlaps Radiator.', ids: [first.id, second.id] })
  expect(roomIssue(moveItem(second.room, second.id, 235, 0))).toBe('')
  expect(roomIssue(moveItem(second.room, second.id, 234, 0))).toContain('overlaps')
})
