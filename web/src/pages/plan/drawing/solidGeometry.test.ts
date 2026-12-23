import { expect, it } from 'vitest'
import { solidGeometry } from './solidGeometry'

it.each(['rectangle', 'rounded', 'oval'] as const)('renders %s within the same measured bounds', shape => {
  const geometry = solidGeometry(2, 1, 3, shape)
  geometry.computeBoundingBox()
  expect(geometry.boundingBox?.min.toArray()).toEqual([-1, -.5, -1.5])
  expect(geometry.boundingBox?.max.toArray()).toEqual([1, .5, 1.5])
  const vertices = geometry.getAttribute('position')
  const hasCorner = Array.from({ length: vertices.count }, (_, i) => i)
    .some(i => Math.abs(vertices.getX(i)) === 1 && Math.abs(vertices.getZ(i)) === 1.5)
  expect(hasCorner).toBe(shape === 'rectangle')
  geometry.dispose()
})
