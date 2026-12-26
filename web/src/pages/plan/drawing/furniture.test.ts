import { afterEach, describe, expect, it, vi } from 'vitest'
import { drawFurniture, furnitureKind, loadFurniture } from './furniture'

afterEach(() => vi.unstubAllGlobals())

describe('furniture illustration names', () => {
  it.each([
    ['Existing nightstand', 'side table'],
    ['Bedside table', 'side table'],
    ['Existing desk chair', 'chair'],
    ['Bookshelf', 'shelf'],
    ['Bookcase', 'shelf'],
    ['Armchair', 'armchair'],
    ['Floor plant', 'plant'],
    ['Existing dresser', 'cabinet'],
    ['Custom piece', 'cabinet'],
  ])('uses the correct art for %s', (name, kind) => {
    expect(furnitureKind(name)).toBe(kind)
  })
})

it.each([[110, 55], [30, 100], [100, 30], [20, 20]])('keeps the desk plant circular and inside a %s by %s footprint', async (width, depth) => {
  vi.stubGlobal('Image', class {
    complete = true
    naturalWidth = 40
    decode = () => Promise.resolve()
  })
  await loadFurniture()
  const drawImage = vi.fn()
  drawFurniture({ drawImage } as unknown as CanvasRenderingContext2D, 'desk', width, depth)
  const [, x, y, w, d] = drawImage.mock.calls[1]
  expect(w).toBe(d)
  expect(x).toBeGreaterThanOrEqual(0)
  expect(y).toBeGreaterThanOrEqual(0)
  expect(x + w).toBeLessThanOrEqual(width)
  expect(y + d).toBeLessThanOrEqual(depth)
})
