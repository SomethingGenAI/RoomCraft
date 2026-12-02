import { expect, it } from 'vitest'
import { modelParts, occluderParts } from './models'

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

it('hides behind existing furniture only with its likely shape: beds up to the mattress, desks as top and legs', () => {
  const bed = occluderParts('Existing bed', 240, 262, 146, 202, 88, 0)
  expect(bed).toHaveLength(1)
  expect(bed[0].z1).toBe(50)
  const desk = occluderParts('Existing desk', 319, 58, 67, 116, 73, 0)
  expect(desk.length).toBeGreaterThan(1)
  expect(desk.every(part => part.z1 <= 73)).toBe(true)
  // Under the tabletop there is space: no part covers the middle of the desk at knee height.
  expect(desk.some(part => part.x0 < 352 && part.x1 > 352 && part.y0 < 116 && part.y1 > 116 && part.z0 < 40 && part.z1 > 40)).toBe(false)
})
