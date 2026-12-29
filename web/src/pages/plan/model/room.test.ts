import { expect, test } from 'vitest'
import { blockedAreas, moveItem, resizeItem, resizeRoom, wallRect } from './room'
import { addFurniture, customPiece, furniturePresets } from './furniture'
import { createRoom } from './sample'
import { roomIssue } from './validation'

test('the prototype sample is a structurally valid draft', () => {
  expect(roomIssue(createRoom(true))).toBe('')
  expect(blockedAreas(createRoom(true))).toHaveLength(3)
})

test('the example and each owned preset carry their category and editable access side into planning', () => {
  const example = createRoom(true)
  expect(example.owned_items.map(piece => example.owned_item_info?.[piece.id]?.category))
    .toEqual(['bed', 'side_table', 'wardrobe', 'chest_of_drawers', 'desk', 'chair'])
  for (const piece of example.owned_items) expect(example.owned_item_info?.[piece.id]?.access_sides).toHaveLength(1)
  for (const preset of [...furniturePresets, customPiece]) {
    const {room, id} = addFurniture(createRoom(false), preset)
    expect(room.owned_item_info?.[id]).toEqual({ category: preset.category, access_sides: ['front'] })
  }
  const preview = addFurniture(createRoom(false), {name: 'Bed', width: 30, depth: 40, height: 50})
  expect(preview.room.owned_item_info).toBeUndefined()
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

test.each([0, 1, 2, 3].flatMap(wall => (['start', 'end'] as const).map(hinge => ({ wall, hinge }))))(
  'door arc on wall $wall with $hinge hinge allows its outer corner but rejects the swept area',
  ({ wall, hinge }) => {
    const room = resizeRoom(createRoom(false), 400, 400)
    room.openings = [{ id: 'door', kind: 'door', wall, offset_cm: 100, width_cm: 100, hinge, swing: 'inward' }]

    // Independent fixtures: rotate a 10 cm square from the hinge's local quadrant.
    function placeChair(x: number, y: number) {
      const corners = [[x, y], [x + 10, y], [x, y + 10], [x + 10, y + 10]].map(([u, v]) => {
        const along = hinge === 'end' ? 100 - u : u
        return [[100 + along, v], [400 - v, 100 + along], [300 - along, 400 - v], [v, 300 - along]][wall]
      })
      room.owned_items = [{ id: 'chair', label: 'Chair', w_cm: 10, d_cm: 10, height_cm: 80, mode: 'fixed',
        placement: { x_cm: Math.min(...corners.map(([x]) => x)), y_cm: Math.min(...corners.map(([, y]) => y)), rotation: 0 } }]
    }

    placeChair(80, 80)
    expect(roomIssue(room)).toBe('')
    placeChair(60, 80) // Exactly tangent: 60² + 80² = 100².
    expect(roomIssue(room)).toBe('')
    placeChair(59, 80)
    expect(roomIssue(room)).toBe('Chair overlaps Door swing.')
    placeChair(0, 0)
    expect(roomIssue(room)).toBe('Chair overlaps Door swing.')
    room.openings[0] = { ...room.openings[0], kind: 'door', hinge, swing: 'outward' }
    expect(roomIssue(room)).toBe('')
  },
)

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

test('reserved space allows edge contact and furniture marked for replacement', () => {
  const room = createRoom(false)
  room.keep_free_zones = [{ id: 'reserved', x_cm: 0, y_cm: 0, w_cm: 80, d_cm: 50 }]
  room.owned_items = [{ id: 'chair', label: 'Chair', w_cm: 40, d_cm: 40, height_cm: 80, mode: 'fixed', placement: { x_cm: 80, y_cm: 0, rotation: 0 } }]
  expect(roomIssue(room)).toBe('')
  room.owned_items[0].placement!.x_cm = 79
  expect(roomIssue(room)).toContain('Chair overlaps a reserved area')
  room.owned_items[0].placement!.x_cm = 0
  expect(roomIssue(room)).toContain('Chair overlaps a reserved area')
  room.owned_items[0].mode = 'replace'
  expect(roomIssue(room)).toBe('')
  room.owned_items[0].mode = 'fixed'
  expect(blockedAreas(room)).toContainEqual(room.keep_free_zones[0])
  room.owned_items[0].placement!.x_cm = 80
  room.owned_items.push({ ...room.owned_items[0], id: 'chair_2', placement: { x_cm: 120, y_cm: 0, rotation: 0 } })
  expect(roomIssue(room)).toBe('')
  room.owned_items[1].placement!.x_cm = 119
  expect(roomIssue(room)).toContain('another piece')
})

test('window clearance allows low furniture and rejects tall furniture; touching its edge is allowed', () => {
  const room = createRoom(false)
  room.openings = [{ id: 'window', kind: 'window', wall: 0, offset_cm: 0, width_cm: 150, sill_height_cm: 88 }]
  room.keep_free_zones = [{ id: 'window_clearance', label: 'Window access', x_cm: 0, y_cm: 0, w_cm: 150, d_cm: 10 }]
  room.owned_items = [{ id: 'desk', label: 'Desk', w_cm: 100, d_cm: 55, height_cm: 75, mode: 'fixed', placement: { x_cm: 0, y_cm: 10, rotation: 0 } }]
  expect(roomIssue(room)).toBe('')
  room.owned_items[0].placement!.y_cm = 9
  expect(roomIssue(room)).toBe('')
  room.owned_items[0].height_cm = 89
  expect(roomIssue(room)).toContain('Window access')
  room.owned_items[0].placement!.y_cm = 10
  room.obstacles = [{ id: 'radiator', label: 'Radiator', kind: 'radiator', x_cm: 0, y_cm: 0, w_cm: 80, d_cm: 17, height_cm: 60 }]
  expect(roomIssue(room)).toContain('Radiator')
})

test('radiator pointer edits snap to each wall without mutating saved geometry', () => {
  const room = createRoom(true)
  for (const [x, y, expected] of [[100, -5, { y_cm: 0, w_cm: 133, d_cm: 17 }], [330, 200, { x_cm: 323, w_cm: 17, d_cm: 133 }], [100, 490, { y_cm: 483, w_cm: 133, d_cm: 17 }], [-60, 200, { x_cm: 0, w_cm: 17, d_cm: 133 }]] as const) {
    expect(moveItem(room, 'sample_radiator', x, y).obstacles[0]).toMatchObject(expected)
  }
  expect(room.obstacles[0]).toMatchObject({ x_cm: 186, y_cm: 0, w_cm: 133, d_cm: 17 })
})

test('resizing preserves rotation and rejects a room that cuts through existing furniture', () => {
  const room = createRoom(true)
  const bed = room.owned_items[0]
  bed.placement!.rotation = 90
  const next = resizeItem(room, bed.id, { id: bed.id, x_cm: 20, y_cm: 100, w_cm: 200, d_cm: 140 })
  expect(next.owned_items[0]).toMatchObject({ w_cm: 140, d_cm: 200, placement: { x_cm: 20, y_cm: 100, rotation: 90 } })
  expect(bed.w_cm).toBe(144)
  expect(roomIssue(resizeRoom(createRoom(true), 330, 500))).toContain('inside the room')
})

test('wall resizing preserves opening positions and keeps mounted heaters attached', () => {
  const room = createRoom(true)
  const next = resizeRoom(room, 390, 550)
  const door = next.openings.find(opening => opening.kind === 'door')!
  expect(wallRect(next, door.wall, door.offset_cm, door.width_cm, 0).x_cm).toBe(66)
  expect(roomIssue(next)).toBe('')
  const mounted = moveItem(room, 'sample_radiator', 330, 200)
  expect(resizeRoom(mounted, 390, 550).obstacles[0].x_cm).toBe(373)
  expect(room.outline[2]).toEqual({ x_cm: 340, y_cm: 500 })
})

test('international catalogue titles still produce unique shared-schema item IDs', async () => {
  const { newElementId } = await import('./room')
  for (const kind of ['catalogue_torald_schreibtisch_-_weiß_65x40_cm', 'catalogue_' + 'ä/'.repeat(80), '123', '']) {
    const first = newElementId(kind)
    expect(first).toMatch(/^[a-z][a-z0-9_-]{0,63}$/)
    expect(newElementId(kind)).not.toBe(first)
  }
})

test('room sides accept 30 metres and reject larger or fractional lengths', () => {
  const room = createRoom(false)
  expect(roomIssue(resizeRoom(room, 3000, 3000))).toBe('')
  for (const value of [0, -1, 3001, 3000.1, NaN, Infinity]) {
    expect(roomIssue(resizeRoom(room, value, 400))).not.toBe('')
    expect(roomIssue(resizeRoom(room, 400, value))).not.toBe('')
  }
})
