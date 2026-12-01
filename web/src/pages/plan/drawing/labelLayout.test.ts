import { afterEach, expect, test, vi } from 'vitest'
import { createRoom } from '../model/sample'
import { floorLayout } from './floor'
import { dimensionTargets, labelsOverlap, placeLabel } from './labelLayout'
import { drawMeasurements } from './measurements'

afterEach(() => vi.restoreAllMocks())

test.each([.4, 1, 3])('keeps the 17 cm annotation clear of furniture and wall labels at zoom %s', zoom => {
  vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(null)
  const room = createRoom(false)
  room.owned_items = [{ id: 'bed', label: 'Bed', w_cm: 100, d_cm: 205, height_cm: 55,
    mode: 'fixed', placement: { x_cm: 100, y_cm: 17, rotation: 0 } }]
  const layout = floorLayout(room, 700, 500)
  layout.scale *= zoom
  const occupied = dimensionTargets(room, 'bed', layout).map(target => target.box)
  const drawn: typeof occupied = []
  const ctx = new Proxy({ measureText: (text: string) => ({ width: text.length * 7 }),
    fillRect: (x: number, y: number, width: number, height: number) => drawn.push({ x: x + width / 2, y: y + height / 2, width, height }),
  }, { get: (target, key) => key in target ? target[key as keyof typeof target] : () => {} }) as unknown as CanvasRenderingContext2D
  drawMeasurements(ctx, room, 'bed', layout)
  expect(drawn).toHaveLength(4)
  for (const [index, label] of drawn.entries()) {
    expect([...occupied, ...drawn.slice(0, index)].some(other => labelsOverlap(label, other))).toBe(false)
    expect(label.y - label.height / 2).toBeGreaterThanOrEqual(4)
    expect(label.y + label.height / 2).toBeLessThanOrEqual(layout.height - 4)
  }
})

test('preserves a free label position and separates a colliding label by four pixels', () => {
  const label = { x: 100, y: 100, width: 60, height: 20 }
  expect(placeLabel(label, [], 300, 200)).toEqual(label)
  const moved = placeLabel(label, [label], 300, 200)
  expect(labelsOverlap(label, moved)).toBe(false)
  expect(Math.abs(moved.y - label.y)).toBe(24)
})
