import { afterEach, expect, test, vi } from 'vitest'
import { createRoom } from '../model/sample'
import { editableRects } from '../model/room'
import { floorLayout } from './floor'
import { dimensionTargets, elementLabelObstacles, labelsOverlap, placeLabel } from './labelLayout'
import { addRoomElement } from '../model/elements'
import { addFurniture, furniturePresets, customPiece } from '../model/furniture'
import { studioProducts } from '../../furnish/products.fixture'
import { drawMeasurements } from './measurements'

afterEach(() => vi.restoreAllMocks())

test.each([.4, 1, 3])('keeps the 17 cm annotation clear of furniture and wall labels at zoom %s', zoom => {
  vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(null)
  const room = createRoom(false)
  room.owned_items = [{ id: 'bed', label: 'Bed', w_cm: 100, d_cm: 205, height_cm: 55,
    mode: 'fixed', placement: { x_cm: 100, y_cm: 17, rotation: 0 } }]
  const layout = floorLayout(room, 700, 500)
  layout.scale *= zoom
  const occupied = [...elementLabelObstacles(room, layout, 'bed'), ...dimensionTargets(room, 'bed', layout).map(target => target.box)]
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
  expect(labelsOverlap(label, moved!)).toBe(false)
  expect(Math.abs(moved!.y - label.y)).toBe(24)
})

const examples = [
  ...[...furniturePresets, customPiece].map(preset => ({ name: `plan-${preset.name}`, preset, kind: undefined })),
  ...studioProducts.map(product => ({ name: product.id, preset: product.preset, kind: undefined })),
  ...(['radiator', 'door', 'window', 'reserved'] as const).map(kind => ({ name: kind, kind, preset: undefined })),
]

test.each(examples)('$name stays anchored while dimensions avoid artwork across 400 zoom, pan, size and edge combinations', ({ preset, kind }) => {
  vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(null)
  for (const [px, py] of [[40, 0], [390, 40], [40, 325], [0, 40]]) {
    const base = createRoom(false)
    const added = kind ? addRoomElement(base, kind, { x: px, y: py }) : addFurniture(base, preset!, { x: px, y: py })
    const room = added.room
    for (const zoom of [.4, .75, 1, 1.5, 3]) for (const [width, height] of [[180, 420], [320, 420], [700, 500], [1100, 640]]) {
      for (const [panX, panY] of [[0, 0], [-200, 0], [200, 0], [0, -180], [0, 180]]) {
        const layout = floorLayout(room, width, height)
        layout.left = width / 2 + (layout.left - width / 2) * zoom + panX
        layout.top = height / 2 + (layout.top - height / 2) * zoom + panY
        layout.scale *= zoom
        const targets = dimensionTargets(room, added.id, layout)
        const obstacles = elementLabelObstacles(room, layout, added.id)
        const rect = editableRects(room).find(item => item.id === added.id)!
        for (const [index, target] of targets.entries()) {
          if (target.id === added.id) {
            expect(target.text).not.toContain(' cm')
            expect(target.box.x).toBeCloseTo(layout.left + (rect.x_cm + rect.w_cm / 2) * layout.scale)
            expect(target.box.y).toBeCloseTo(layout.top + rect.y_cm * layout.scale - 20)
            continue
          }
          expect([...obstacles, ...targets.slice(0, index).map(other => other.box)].some(other => labelsOverlap(target.box, other))).toBe(false)
          expect(target.box.x - target.box.width / 2).toBeGreaterThanOrEqual(4 - 1e-8)
          expect(target.box.x + target.box.width / 2).toBeLessThanOrEqual(width - 4 + 1e-8)
          expect(target.box.y - target.box.height / 2).toBeGreaterThanOrEqual(4 - 1e-8)
          expect(target.box.y + target.box.height / 2).toBeLessThanOrEqual(height - 4 + 1e-8)
        }
      }
    }
  }
})

test('radiator name and expanded dimension editor do not cover the top-wall radiator', () => {
  vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(null)
  const { room, id } = addRoomElement(createRoom(false), 'radiator', { x: 120, y: 0 })
  const layout = floorLayout(room, 700, 500)
  for (const editing of ['', id]) {
    const label = dimensionTargets(room, id, layout, editing).find(target => target.id === id)
    expect(label).toBeDefined()
    expect(elementLabelObstacles(room, layout, id).some(other => labelsOverlap(label!.box, other))).toBe(false)
  }
})

test('a completely occupied viewport omits annotations instead of covering a piece', () => {
  expect(placeLabel({ x: 100, y: 100, width: 60, height: 20 }, [{ x: 150, y: 100, width: 300, height: 200 }], 300, 200)).toBeNull()
})

test.each([0, 90, 180, 270] as const)('distance labels avoid crowded rotated furniture at %s degrees', rotation => {
  vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(null)
  for (const zoom of [.4, 1, 3]) for (const width of [180, 320, 700]) {
    const room = createRoom(true)
    room.owned_items.push({ id: 'mock_rotated', label: 'A very long product name '.repeat(8), w_cm: 90, d_cm: 40, height_cm: 70, mode: 'fixed', placement: { x_cm: 40, y_cm: 150, rotation } })
    const layout = floorLayout(room, width, 500)
    layout.scale *= zoom
    const drawn: Array<{ x: number; y: number; width: number; height: number }> = []
    const ctx = new Proxy({ measureText: (text: string) => ({ width: text.length * 7 }),
      fillRect: (x: number, y: number, w: number, h: number) => drawn.push({ x: x + w / 2, y: y + h / 2, width: w, height: h }),
    }, { get: (target, key) => key in target ? target[key as keyof typeof target] : () => {} }) as unknown as CanvasRenderingContext2D
    drawMeasurements(ctx, room, 'mock_rotated', layout)
    const targets = dimensionTargets(room, 'mock_rotated', layout)
    const annotations = targets.filter(target => target.id !== 'mock_rotated').map(target => target.box)
    const name = targets.find(target => target.id === 'mock_rotated')!.box
    const obstacles = [...elementLabelObstacles(room, layout, 'mock_rotated'), name]
    for (const [index, label] of [...annotations, ...drawn].entries()) {
      expect([...obstacles, ...[...annotations, ...drawn].slice(0, index)].some(other => labelsOverlap(label, other))).toBe(false)
    }
  }
})

test('the furniture name stays attached even when it overlaps another piece', () => {
  vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(null)
  const room = createRoom(false)
  room.owned_items = [
    { id: 'desk', label: 'LINNMON / ADILS', w_cm: 100, d_cm: 60, height_cm: 74, mode: 'fixed', placement: { x_cm: 100, y_cm: 100, rotation: 0 } },
    { id: 'neighbour', label: 'Neighbour', w_cm: 160, d_cm: 60, height_cm: 74, mode: 'fixed', placement: { x_cm: 70, y_cm: 40, rotation: 0 } },
  ]
  const layout = floorLayout(room, 700, 500)
  const label = dimensionTargets(room, 'desk', layout).find(target => target.id === 'desk')!
  expect(label.text).toBe('LINNMON / ADILS')
  expect(labelsOverlap(label.box, elementLabelObstacles(room, layout, 'desk')[1])).toBe(true)
  room.owned_items[1].placement!.x_cm = 260
  expect(dimensionTargets(room, 'desk', layout).find(target => target.id === 'desk')!.box).toEqual(label.box)
  room.owned_items[0].placement!.y_cm += 20
  const moved = dimensionTargets(room, 'desk', layout).find(target => target.id === 'desk')!
  expect(moved.box.y - label.box.y).toBeCloseTo(20 * layout.scale)
})
