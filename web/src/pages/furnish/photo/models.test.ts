import { expect, it } from 'vitest'
import { modelParts } from './models'

const kinds = ['Desk', 'Chair', 'Armchair', 'Bed', 'Wardrobe', 'Shelf', 'Floor plant', 'Side table', 'Custom piece']

it.each([0, 90, 180, 270])('keeps every part inside the rotated footprint and height at %s°', rotation => {
  for (const label of kinds) {
    const [w, d, h] = [110, 55, 74]
    const [fw, fd] = rotation % 180 ? [d, w] : [w, d]
    for (const part of modelParts(label, 30, 40, w, d, h, rotation)) {
      expect(part.x0).toBeGreaterThanOrEqual(30 - 1e-9); expect(part.x1).toBeLessThanOrEqual(30 + fw + 1e-9)
      expect(part.y0).toBeGreaterThanOrEqual(40 - 1e-9); expect(part.y1).toBeLessThanOrEqual(40 + fd + 1e-9)
      expect(part.z0).toBeGreaterThanOrEqual(0); expect(part.z1).toBeLessThanOrEqual(h)
    }
  }
})

it('puts a chair back opposite the direction its front faces', () => {
  const back = (rotation: number) => modelParts('Chair', 0, 0, 45, 45, 85, rotation).reduce((top, part) => part.z1 > top.z1 ? part : top)
  expect(back(0).y1).toBeLessThan(10) // front faces down, back at the top
  expect(back(180).y0).toBeGreaterThan(35) // front faces up, back at the bottom
  expect(back(90).x0).toBeGreaterThan(35) // front faces left, back at the right
  expect(back(270).x1).toBeLessThan(10) // front faces right, back at the left
})
