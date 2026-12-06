import { BoxGeometry, ExtrudeGeometry, Shape } from 'three'
import type { PieceShape } from '../model/room'

/** Visual geometry within the measured bounds. Placement checks still use the rectangle. */
export function solidGeometry(width: number, height: number, depth: number, shape?: PieceShape) {
  if (!shape || shape === 'rectangle') return new BoxGeometry(width, height, depth)
  const outline = new Shape()
  if (shape === 'oval') {
    outline.absellipse(width / 2, depth / 2, width / 2, depth / 2, 0, Math.PI * 2, false, 0)
  } else {
    const radius = Math.min(width, depth) * .15
    outline.moveTo(radius, 0)
    outline.lineTo(width - radius, 0)
    outline.quadraticCurveTo(width, 0, width, radius)
    outline.lineTo(width, depth - radius)
    outline.quadraticCurveTo(width, depth, width - radius, depth)
    outline.lineTo(radius, depth)
    outline.quadraticCurveTo(0, depth, 0, depth - radius)
    outline.lineTo(0, radius)
    outline.quadraticCurveTo(0, 0, radius, 0)
  }
  outline.closePath()
  return new ExtrudeGeometry(outline, { depth: height, bevelEnabled: false, curveSegments: 12 })
    .rotateX(Math.PI / 2).center()
}
