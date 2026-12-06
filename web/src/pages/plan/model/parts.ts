import { furnitureKind } from '../drawing/furniture'

/**
 * Simple solid models for furniture: each piece is a few axis-aligned parts (top, legs, seat,
 * back, ...). Shapes are illustration only; the footprint and height that the checks use stay
 * exactly the item's measurements.
 *
 * Taken from the photo overlay in PR #25 (`furnish/photo/models.ts`) so the photo view and the
 * 3D view draw the same shapes. When #25 merges, it should import from here.
 */
export type Colour = [number, number, number]
export type Part = { x0: number; y0: number; x1: number; y1: number; z0: number; z1: number; colour: Colour }

/** Item-frame part: a along the width, b along the depth (front at b = 1), z from the floor, as fractions. */
type Local = [a0: number, a1: number, b0: number, b1: number, z0: number, z1: number, colour: Colour]

const OAK: Colour = [205, 172, 128]
const WHITE: Colour = [236, 233, 226]
const GREY: Colour = [150, 150, 148]
const DARK: Colour = [72, 72, 74]
const FABRIC: Colour = [196, 186, 170]
const LEAF: Colour = [96, 132, 84]
const POT: Colour = [176, 112, 82]

/** Four legs of `leg` cm in an item of w x d cm, up to height z1 (fraction). */
function legs(w: number, d: number, leg: number, z1: number, colour: Colour): Local[] {
  const a = Math.min(.4, leg / w), b = Math.min(.4, leg / d)
  return [[0, a, 0, b], [1 - a, 1, 0, b], [0, a, 1 - b, 1], [1 - a, 1, 1 - b, 1]].map(([a0, a1, b0, b1]) => [a0, a1, b0, b1, 0, z1, colour])
}

function local(kind: ReturnType<typeof furnitureKind>, w: number, d: number, h: number): Local[] {
  const top = Math.min(.12, 3 / h)
  switch (kind) {
    case 'desk':
    case 'side table':
      return [[0, 1, 0, 1, 1 - top, 1, kind === 'desk' ? WHITE : OAK], ...legs(w, d, 4, 1 - top, kind === 'desk' ? WHITE : OAK)]
    case 'chair': {
      const seat = Math.min(.55, 46 / h)
      return [[.04, .96, .08, .96, seat - .05, seat, DARK], [.06, .94, 0, .09, seat, 1, DARK], ...legs(w, d, 3, seat - .05, GREY)]
    }
    case 'armchair':
      return [[0, 1, 0, 1, .1, .45, FABRIC], [0, 1, 0, .22, .45, 1, FABRIC], [0, .15, .22, 1, .45, .66, FABRIC], [.85, 1, .22, 1, .45, .66, FABRIC], ...legs(w, d, 4, .1, OAK)]
    case 'bed':
      return [[0, 1, .03, 1, 0, .45, GREY], [.03, .97, .05, .99, .45, .8, WHITE], [0, 1, 0, .03, 0, 1, GREY]]
    case 'wardrobe':
      return [[0, 1, 0, 1, .02, 1, WHITE], [.495, .505, .98, 1, .05, .98, GREY], [.02, .98, .02, .98, 0, .02, GREY]]
    case 'shelf': {
      const side = Math.min(.2, 2 / w)
      const boards: Local[] = [0, .25, .5, .75].map(z => [side, 1 - side, 0, 1, z, z + .02, OAK])
      return [[0, side, 0, 1, 0, 1, OAK], [1 - side, 1, 0, 1, 0, 1, OAK], [side, 1 - side, 0, 1, .98, 1, OAK], ...boards]
    }
    case 'plant':
      return [[.25, .75, .25, .75, 0, .3, POT], [.08, .92, .08, .92, .3, 1, LEAF]]
    default:
      return [[0, 1, 0, 1, 0, 1, OAK]]
  }
}

/**
 * Parts in plan cm for an item of width w, depth d, height h whose rotated footprint starts at
 * (x, y). Rotation is the direction the front faces: 0 down, 90 left, 180 up, 270 right.
 */
export function modelParts(label: string | undefined, x: number, y: number, w: number, d: number, h: number, rotation: number): Part[] {
  const place = (a: number, b: number): [number, number] => {
    switch (rotation) {
      case 90: return [x + d * (1 - b), y + w * a]
      case 180: return [x + w * (1 - a), y + d * (1 - b)]
      case 270: return [x + d * b, y + w * (1 - a)]
      default: return [x + w * a, y + d * b]
    }
  }
  const kind = label === undefined ? 'cabinet' : furnitureKind(label)
  return local(kind, w, d, h).map(([a0, a1, b0, b1, z0, z1, colour]) => {
    const [p, q] = [place(a0, b0), place(a1, b1)]
    return { x0: Math.min(p[0], q[0]), x1: Math.max(p[0], q[0]), y0: Math.min(p[1], q[1]), y1: Math.max(p[1], q[1]), z0: z0 * h, z1: z1 * h, colour }
  })
}
