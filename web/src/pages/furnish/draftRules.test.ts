import { expect, test } from 'vitest'
import { createRoom } from '../plan/model/sample'
import { addFurniture as createFurniture, furniturePresets } from '../plan/model/furniture'
import { furnishIssue } from './draftRules'
import { measuredRoom } from './cataloguePreview'
import { moveItem } from '../plan/model/room'

function addFurniture(...args: Parameters<typeof createFurniture>) {
  const added = createFurniture(...args)
  added.room.owned_items = added.room.owned_items.map(item => ({ ...item, product_id: 'synthetic_product' }))
  return added
}

test('new catalogue pieces cannot occupy reserved space; touching its edge is allowed', () => {
  const room = createRoom(false)
  room.keep_free_zones = [{ id: 'fridge', label: 'Fridge spot', x_cm: 0, y_cm: 0, w_cm: 40, d_cm: 40 }]
  const blocked = addFurniture(room, furniturePresets[5], { x: 23, y: 23 }, 'mock_').room
  expect(furnishIssue(room, blocked, [])).toContain('reserved area')
  blocked.owned_items[0].placement!.x_cm = 40
  expect(furnishIssue(room, blocked, [])).toBe('')
})

test('pins reject changed mock placement but allow a label change', () => {
  const added = addFurniture(createRoom(false), furniturePresets[5], undefined, 'mock_')
  const next = structuredClone(added.room)
  next.owned_items[0].label = 'My mock chair'
  expect(furnishIssue(added.room, next, [added.id])).toBe('')
  next.owned_items[0].placement!.x_cm += 1
  expect(furnishIssue(added.room, next, [added.id])).toContain('Allow moving')
  expect(furnishIssue(added.room, next, [])).toBe('')
})

test('edits that resolve an existing conflict are allowed; edits that add a new one are not', () => {
  // Three mock pieces on top of each other, as when pieces from an earlier room are left over:
  // removing one still leaves a conflict between the other two.
  const first = addFurniture(createRoom(false), furniturePresets[5], { x: 120, y: 120 }, 'mock_')
  const second = addFurniture(first.room, furniturePresets[5], { x: 125, y: 125 }, 'mock_')
  const third = addFurniture(second.room, furniturePresets[5], { x: 130, y: 130 }, 'mock_')
  const stuck = third.room
  const removed = { ...stuck, owned_items: stuck.owned_items.filter(item => item.id !== third.id) }
  expect(furnishIssue(stuck, removed, [])).toBe('')
  // Moving a piece out of the overlap works too, although the other two still overlap.
  const moved = structuredClone(stuck)
  moved.owned_items.find(item => item.id === third.id)!.placement!.x_cm = 300
  expect(furnishIssue(stuck, moved, [])).toBe('')
  // A fourth piece dropped onto them is a new conflict and is still rejected.
  const fourth = addFurniture(stuck, furniturePresets[5], { x: 122, y: 122 }, 'mock_').room
  expect(furnishIssue(stuck, fourth, [])).toMatch(/overlaps/)
})

test('removing the first of three overlapping pieces does not invent a conflict', () => {
  let room = createRoom(false)
  for (let i = 0; i < 3; i++) room = addFurniture(room, furniturePresets[5], { x: 120, y: 120 }, 'mock_').room
  const first = room.owned_items[0].id
  expect(furnishIssue(room, { ...room, owned_items: room.owned_items.slice(1) }, [])).toBe('')
  expect(furnishIssue(room, moveItem(room, first, 300, 200), [])).toBe('')
  const renamed = structuredClone(room)
  renamed.owned_items[0].label = 'Changed name'
  expect(furnishIssue(room, renamed, [])).toBe('')
})

test('a pre-existing reserved overlap cannot authorize a different reserved area', () => {
  const added = addFurniture(createRoom(false), furniturePresets[5], { x: 23, y: 23 }, 'mock_')
  added.room.keep_free_zones = [0, 200].map(x => ({ id: `zone-${x}`, x_cm: x, y_cm: 0, w_cm: 80, d_cm: 80 }))
  expect(furnishIssue(added.room, moveItem(added.room, added.id, 200, 0), [])).toContain('reserved area')
  expect(furnishIssue(added.room, moveItem(added.room, added.id, 100, 100), [])).toBe('')
})


test('editor geometry metadata is excluded from backend room input', () => {
  const room = createRoom(false)
  room.radiator_walls = { radiator: 0 }
  room.origin_offset = { x_cm: -50, y_cm: 0 }
  expect(measuredRoom(room)).not.toHaveProperty('radiator_walls')
  expect(measuredRoom(room)).not.toHaveProperty('origin_offset')
})
