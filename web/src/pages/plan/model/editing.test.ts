import { expect, test } from 'vitest'
import { addRoomElement } from './elements'
import { createRoom } from './sample'
import { itemDistances } from './measurements'
import { elementAt, moveItem, ownedRects, resizeHandles, resizeWall, resizeRoom, roomSize, rotateItem, wallRect } from './room'
import { roomIssue } from './validation'
import { pieceDetails, readPiece } from './pieces'

test.each(['door', 'window', 'radiator'] as const)('%s drop chooses the nearest wall and centres on the release point', kind => {
  const source = createRoom(false)
  for (const [point, wall, offset] of [
    [{ x: 150, y: 3 }, 0, 110], [{ x: 387, y: 150 }, 1, 110],
    [{ x: 150, y: 322 }, 2, 200], [{ x: 3, y: 150 }, 3, 135],
  ] as const) {
    const { room, id } = addRoomElement(source, kind, point)
    const details = pieceDetails(room, { kind, id })
    expect(details.wall).toBe(wall)
    expect(details.offset).toBe(offset)
  }
})

test('zero window clearance removes its exclusion zone and survives subsequent edits', () => {
  const { room, id } = addRoomElement(createRoom(false), 'window', { x: 100, y: 0 })
  const data = new FormData()
  for (const [name, value] of Object.entries({ width: 80, depth: 0, sill: 90 })) data.set(name, String(value))
  const next = readPiece(room, { kind: 'window', id }, data)
  expect(typeof next).not.toBe('string')
  if (typeof next === 'string') return
  expect(next.keep_free_zones).toEqual([])
  expect(pieceDetails(next, { kind: 'window', id }).depth).toBe(0)
  expect(roomIssue(next)).toBe('')
  data.set('depth', '-1')
  expect(typeof readPiece(next, { kind: 'window', id }, data)).toBe('string')
})

test.each(['door', 'window', 'radiator'] as const)('editing %s dimensions preserves its wall without a Wall field', kind => {
  const { room, id } = addRoomElement(createRoom(false), kind, { x: 390, y: 120 })
  const selection = { kind, id }
  const data = new FormData()
  for (const [name, value] of Object.entries({ label: kind, width: 90, depth: 30, height: 60, sill: 90, hinge: 'start', swing: 'inward' })) {
    data.set(name, String(value))
  }
  const next = readPiece(room, selection, data)
  expect(typeof next).not.toBe('string')
  if (typeof next === 'string') return
  expect(pieceDetails(next, selection).wall).toBe(1)
  expect(pieceDetails(next, selection).width).toBe(90)
  expect(roomIssue(next)).toBe('')
})

test('quarter-turns work in both directions and four turns restore the exact position', () => {
  const room = createRoom(false)
  room.owned_items = [{ id: 'bed', label: 'Bed', w_cm: 100, d_cm: 205, height_cm: 88, mode: 'fixed', placement: { x_cm: 120, y_cm: 50, rotation: 0 } }]
  let next = room
  for (const angle of [90, 180, 270, 0]) {
    next = rotateItem(next, 'bed', 1)
    expect(next.owned_items[0].placement!.rotation).toBe(angle)
    expect(roomIssue(next)).toBe('')
  }
  expect(next).toEqual(room)
  const left = rotateItem(room, 'bed', -1)
  expect(left.owned_items[0].placement!.rotation).toBe(270)
  expect(ownedRects(left)[0]).toMatchObject({ w_cm: 205, d_cm: 100 })
  expect(rotateItem(left, 'bed', 1)).toEqual(room)
})

test('measurement lines find the actual 2 cm gap to the nightstand', () => {
  const room = createRoom(true)
  const distances = itemDistances(room, 'sample_bed')
  expect(distances.map(distance => [distance.side, distance.cm])).toEqual([['Left', 2], ['Right', 0], ['Top', 138], ['Bottom', 0]])
  expect(distances[0].from).toEqual({ x: 194, y: 475 })
  expect(itemDistances(room)).toEqual([])
})

test('window clicks include the outer wall edge while radiator clicks keep their own target', () => {
  const room = createRoom(true)
  expect(elementAt(room, 170, -4, 8)?.id).toBe('sample_window')
  expect(elementAt(room, 252, 8, 8)?.id).toBe('sample_radiator')
  const handle = resizeHandles(room).find(item => item.wall === 0)!
  expect(handle.x < 15 || handle.x > 325).toBe(true)
})

test('a nearer reserved area takes precedence over the wall in distance measurements', () => {
  const room = createRoom(false)
  room.owned_items = [{ id: 'chair', label: 'Chair', w_cm: 45, d_cm: 45, height_cm: 85, mode: 'fixed', placement: { x_cm: 100, y_cm: 100, rotation: 0 } }]
  room.keep_free_zones = [{ id: 'reserved', label: 'Exercise space', x_cm: 20, y_cm: 100, w_cm: 60, d_cm: 60 }]
  const left = itemDistances(room, 'chair').find(distance => distance.side === 'Left')!
  expect(left.cm).toBe(20)
  expect(left.from.x).toBe(80)
  expect(left.to.x).toBe(100)
})

test('door-only overlap errors do not claim a window exists', () => {
  let room = createRoom(false)
  room = addRoomElement(room, 'door', { x: 100, y: 0 }).room
  room = addRoomElement(room, 'door', { x: 100, y: 0 }).room
  expect(room.openings.every(opening => opening.kind === 'door')).toBe(true)
  expect(roomIssue(room)).toContain('another door')
  expect(roomIssue(room)).not.toContain('window')
})

test.each(['door', 'window', 'radiator', 'reserved'] as const)('drops a %s without changing the saved room', kind => {
  const room = createRoom(false)
  const added = addRoomElement(room, kind, { x: 195, y: kind === 'reserved' ? 160 : 0 })
  expect(roomIssue(added.room)).toBe('')
  expect([...room.openings, ...room.obstacles, ...room.keep_free_zones]).toHaveLength(0)
})

test('window dragging changes walls and moves its own access strip with it', () => {
  const { room, id } = addRoomElement(createRoom(false), 'window', { x: 150, y: 0 })
  const next = moveItem(room, id, 382, 100)
  expect(next.openings[0].wall).toBe(1)
  expect(next.keep_free_zones[0]).toMatchObject({ id: `${id}_clearance`, x_cm: 380, w_cm: 10, d_cm: 80 })
  expect(roomIssue(next)).toBe('')
  expect(room.openings[0].wall).toBe(0)
})


test.each([0, 1, 2, 3])('wall %s resizes independently while contents keep their physical positions', wall => {
  const room = createRoom(true)
  const delta = wall === 0 || wall === 3 ? -20 : 20
  const next = resizeWall(room, wall, delta)
  const [w, d] = roomSize(room), [width, depth] = roomSize(next)
  const x = wall === 3 ? -20 : 0, y = wall === 0 ? -20 : 0
  expect([width, depth]).toEqual(wall % 2 ? [w + 20, d] : [w, d + 20])
  expect(resizeHandles(room).map(handle => handle.wall)).toEqual([0, 1, 2, 3])
  next.owned_items.forEach((item, index) => {
    expect(item.placement!.x_cm + x).toBe(room.owned_items[index].placement!.x_cm)
    expect(item.placement!.y_cm + y).toBe(room.owned_items[index].placement!.y_cm)
  })
  const door = next.openings[0], original = room.openings[0]
  const rect = wallRect(next, door.wall, door.offset_cm, door.width_cm, 0)
  const before = wallRect(room, original.wall, original.offset_cm, original.width_cm, 0)
  expect(rect.x_cm + x).toBe(before.x_cm)
  expect(roomIssue(next)).toBe('')
  expect(roomSize(room)).toEqual([340, 500])
})

test.each(['door', 'window', 'radiator', 'reserved'] as const)('measurements include a selected %s', kind => {
  const { room, id } = addRoomElement(createRoom(false), kind, { x: 150, y: kind === 'reserved' ? 100 : 0 })
  const distances = itemDistances(room, id)
  expect(distances).toHaveLength(4)
  expect(distances.every(distance => distance.cm >= 0)).toBe(true)
  expect(distances.some(distance => distance.cm > 0)).toBe(true)
})

test.each(['width', 'depth', 'height'])('furniture %s accepts 150 million km and rejects values above it', field => {
  const room = { ...resizeRoom(createRoom(false), 15_000_000_000_000, 15_000_000_000_000), ceiling_height_cm: 15_000_000_000_000 }
  const data = new FormData()
  for (const [name, value] of Object.entries({ label: 'Large furniture', width: 100, depth: 100, height: 100, x: 0, y: 0 })) data.set(name, String(value))
  data.set(field, '15000000000000')
  const next = readPiece(room, { kind: 'furniture', id: 'large' }, data)
  expect(typeof next).not.toBe('string')
  if (typeof next !== 'string') expect(roomIssue(next)).toBe('')
  data.set(field, '15000000000001')
  expect(readPiece(room, { kind: 'furniture', id: 'large' }, data)).toBe('Use whole centimetres between 1 and 15000000000000.')
})
