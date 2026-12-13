import { expect, test } from 'vitest'
import { createRoom } from '../plan/model/sample'
import { addFurniture, furniturePresets } from '../plan/model/furniture'
import { furnishIssue } from './mocks'

test('new mock pieces cannot occupy reserved space; touching its edge is allowed', () => {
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
