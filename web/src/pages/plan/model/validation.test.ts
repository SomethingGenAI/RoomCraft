import { expect, test } from 'vitest'
import { createRoom } from './sample'
import { roomIssue, roomIssues } from './validation'

test('identifies both overlapping pieces and clears their IDs after correction', () => {
  const room = createRoom(false)
  room.owned_items = [50, 80, 250].map((x, i) => ({ id: `chair-${i}`, label: 'Chair', w_cm: 60,
    d_cm: 60, height_cm: 80, mode: 'fixed', placement: { x_cm: x, y_cm: 100, rotation: 0 } }))
  expect(new Set(roomIssues(room).flatMap(issue => issue.ids))).toEqual(new Set(['chair-0', 'chair-1']))
  expect(roomIssue(room)).toBe('Chair overlaps another piece of furniture.')
  room.owned_items[1].placement!.x_cm = 110
  expect(roomIssues(room)).toEqual([])
})

test('keeps IDs for each invalid item and its window clearance', () => {
  const room = createRoom(false)
  room.openings = [{ id: 'window', kind: 'window', wall: 0, offset_cm: 50, width_cm: 80, sill_height_cm: 90 }]
  room.keep_free_zones = [{ id: 'window_clearance', x_cm: 50, y_cm: 0, w_cm: 80, d_cm: 10 }]
  room.owned_items = [{ id: 'chair', label: 'Chair', w_cm: 40, d_cm: 40, height_cm: 91,
    mode: 'fixed', placement: { x_cm: 60, y_cm: 5, rotation: 0 } }]
  expect(roomIssues(room)).toContainEqual({ code: 'blocked-area', message: 'Chair overlaps a blocked area.', ids: ['chair', 'window_clearance'] })
  room.owned_items[0].placement!.x_cm = 380
  expect(roomIssues(room)).toContainEqual({ message: 'Every item and blocked area must stay inside the room.', ids: ['chair'] })
})

test.each([89, 90, 91])('window clearance respects furniture height %s at a 90 cm sill', height => {
  const room = createRoom(false)
  room.openings = [{ id: 'window', kind: 'window', wall: 0, offset_cm: 50, width_cm: 80, sill_height_cm: 90 }]
  room.keep_free_zones = [{ id: 'window_clearance', x_cm: 50, y_cm: 0, w_cm: 80, d_cm: 10 }]
  room.owned_items = [{ id: 'desk', label: 'Desk', w_cm: 40, d_cm: 40, height_cm: height,
    mode: 'fixed', placement: { x_cm: 60, y_cm: 5, rotation: 0 } }]
  expect(roomIssues(room).some(issue => issue.ids.includes('window_clearance'))).toBe(height > 90)
})
