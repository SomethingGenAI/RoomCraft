import { describe, expect, it } from 'vitest'
import { createRoom } from '../../plan/model/sample'
import { lookAt, pixelToPlane, rotationMatrix, toCamera } from './camera'
import type { Vec3 } from './camera'
import { fitDepth, photoDepth, photoInFront, rayDirection as planRay, shellExit } from './depth'
import type { DepthMap } from './depth'
import { boxes, depthMask, hiddenAt, nearestHit, paintPhoto, SHADOW_GROW_CM } from './render'
import { modelParts } from './models'

const W = 623, H = 830
const room = createRoom(true)
const camera = lookAt([150, 440, 150], [200, 60, 40], 340, W, H)
const SCALE = 900, OFFSET = .4
const SHELL: Vec3 = [386, 464, room.ceiling_height_cm], FLAT = [1, 1, 1, 1, 1, 1]

/** A depth map that is exact on the floor (value = SCALE / depth + OFFSET) and noisy elsewhere. */
function syntheticMap(near?: { i0: number; i1: number; j0: number; j1: number; depth: number }, width = 98, height = 130): DepthMap {
  const data = new Float32Array(width * height)
  const m = rotationMatrix(camera.rotation)
  let seed = 5
  const noise = () => ((seed = seed * 16807 % 2147483647) / 2147483647 - .5)
  for (let j = 0; j < height; j++) {
    for (let i = 0; i < width; i++) {
      const u = (i + .5) * W / width, v = (j + .5) * H / height
      const floor = pixelToPlane(camera, u, v)
      const z = floor ? toCamera(camera, [floor.x, floor.y, 0], m)[2] : 2000
      data[j * width + i] = SCALE / z + OFFSET + noise() * .02
      if (near && i >= near.i0 && i <= near.i1 && j >= near.j0 && j <= near.j1) data[j * width + i] = SCALE / near.depth + OFFSET
    }
  }
  // Some wild values, like reflections the model gets wrong.
  for (let k = 0; k < 200; k++) data[Math.floor((noise() + .5) * data.length)] = 50
  return { width, height, data, ms: 0 }
}

describe('depth scale from the floor', () => {
  it('recovers the scale and offset of relative depth despite noise and outliers', () => {
    const fit = fitDepth(syntheticMap(), camera, room)!
    expect(fit).not.toBeNull()
    expect(Math.abs(fit.scale / SCALE - 1)).toBeLessThan(.02)
    expect(Math.abs(fit.offset - OFFSET)).toBeLessThan(.02)
  })

  it('refuses a depth map that does not follow the floor', () => {
    const map = syntheticMap()
    let seed = 9
    map.data = map.data.map(() => (seed = seed * 16807 % 2147483647) / 2147483647 * 10)
    expect(fitDepth(map, camera, room)).toBeNull()
  })

  it('needs a clear margin before the photo counts as in front', () => {
    expect(photoInFront(100, 300)).toBe(true)
    expect(photoInFront(295, 300)).toBe(false)
    expect(photoInFront(Infinity, 300)).toBe(false)
  })
})

describe('hiding new furniture behind nearer things', () => {
  const desk = { ...room.owned_items[0], id: 'mock_desk', label: 'Desk', w_cm: 110, d_cm: 55, height_cm: 74, placement: { x_cm: 150, y_cm: 150, rotation: 0 as const } }
  const withDesk = { ...room, owned_items: [...room.owned_items, desk] }
  const box = boxes(withDesk).find(b => b.id === 'mock_desk')!
  const parts = modelParts(box.label, box.x0, box.y0, box.w, box.d, box.h, box.rotation)
  const silhouette = [{ u: 0, v: 0 }, { u: W, v: 0 }, { u: W, v: H }, { u: 0, v: H }]
  const m = rotationMatrix(camera.rotation)
  /** Plan-axes direction of the ray through photo pixel (u, v), as the renderer computes it. */
  const rayDirection = (u: number, v: number): [number, number, number] => {
    const lx = (u - W / 2) / camera.f, ly = (v - H / 2) / camera.f
    return [m[0] * lx + m[3] * ly + m[6], -(m[1] * lx + m[4] * ly + m[7]), m[2] * lx + m[5] * ly + m[8]]
  }

  it('finds the nearest surface of a part along a ray', () => {
    expect(nearestHit([0, 0, 50], [1, 0, 0], [{ x0: 100, x1: 120, y0: -10, y1: 10, z0: 0, z1: 100, colour: [0, 0, 0] }])).toBeCloseTo(100)
    expect(nearestHit([0, 0, 50], [-1, 0, 0], [{ x0: 100, x1: 120, y0: -10, y1: 10, z0: 0, z1: 100, colour: [0, 0, 0] }])).toBe(Infinity)
  })

  it('hides cells where the photo shows something nearer than the piece, and only those', () => {
    const map = syntheticMap({ i0: 0, i1: 97, j0: 0, j1: 129, depth: 60 })
    const fit = { scale: SCALE, offset: OFFSET, samples: 1, spread: 0, shell: SHELL, surfaces: FLAT }
    const mask = depthMask(camera, m, parts, silhouette, { map, fit }, box)!
    expect(mask.hidden).toBeGreaterThan(20)
    expect(photoDepth(map, fit, 10, 10)).toBeCloseTo(60, 0)
  })

  it('hides exactly the depth cells that are in front, also where rows and columns differ in size', () => {
    // Depth cells are 623/98 px wide but 830/130 px tall here: mixing the two up shifts everything.
    const fit = { scale: SCALE, offset: OFFSET, samples: 1, spread: 0, shell: SHELL, surfaces: FLAT }
    const full = depthMask(camera, m, parts, silhouette, { map: syntheticMap({ i0: 0, i1: 97, j0: 0, j1: 129, depth: 60 }), fit }, { ...box, id: 'mock_full' })!
    const rows = Array.from({ length: full.height }, (_, y) => full.j0 + y).filter((_, y) => full.alpha.slice(y * full.width, (y + 1) * full.width).some(Boolean))
    const band = [rows[Math.floor(rows.length / 3)], rows[Math.floor(rows.length / 3)] + 6]
    const map = syntheticMap({ i0: 0, i1: 97, j0: band[0], j1: band[1], depth: 60 })
    const mask = depthMask(camera, m, parts, silhouette, { map, fit }, { ...box, id: 'mock_band' })!
    expect(mask.hidden).toBeGreaterThan(10)
    const entry = { id: 'mock_band', added: true, hull: silhouette, mask }
    for (let y = 0; y < mask.height; y++) {
      for (let x = 0; x < mask.width; x++) {
        const j = mask.j0 + y, i = mask.i0 + x
        const hidden = mask.alpha[y * mask.width + x] > 0
        if (hidden) expect(j >= band[0] && j <= band[1]).toBe(true)
        // The same cell, found again from photo pixels, as drawing and clicks do.
        expect(hiddenAt(entry, (i + .5) * W / map.width, (j + .5) * H / map.height)).toBe(hidden)
      }
    }
  })

  it('also hides the contact shadow where something stands in front of it', () => {
    const fit = { scale: SCALE, offset: OFFSET, samples: 1, spread: 0, shell: SHELL, surfaces: FLAT }
    // The model's real resolution: there the shadow ring is several cells wide.
    const map = syntheticMap({ i0: 0, i1: 293, j0: 0, j1: 391, depth: 60 }, 294, 392)
    const mask = depthMask(camera, m, parts, silhouette, { map, fit }, { ...box, id: 'mock_shadow' })!
    let shadowCells = 0, shadowHidden = 0
    for (let y = 0; y < mask.height; y++) {
      for (let x = 0; x < mask.width; x++) {
        const u = (mask.i0 + x + .5) * W / map.width, v = (mask.j0 + y + .5) * H / map.height
        const floor = pixelToPlane(camera, u, v)
        const onShadow = floor && floor.x >= box.x0 - SHADOW_GROW_CM && floor.x <= box.x1 + SHADOW_GROW_CM && floor.y >= box.y0 - SHADOW_GROW_CM && floor.y <= box.y1 + SHADOW_GROW_CM
        const onPiece = nearestHit(camera.centre, rayDirection(u, v), parts) < Infinity
        if (!onShadow || onPiece) continue
        shadowCells++
        if (mask.alpha[y * mask.width + x]) shadowHidden++
      }
    }
    expect(shadowCells).toBeGreaterThan(30)
    expect(shadowHidden / shadowCells).toBeGreaterThan(.9)
  })

  it('keeps a piece at a wall visible although the model reads walls nearer than they are', () => {
    // The empty-room test photos (2 Dec): floor-fitted depth put walls ~13 % too near, which erased
    // a desk's front legs and its shadow. Here the floor is exact and every wall and the ceiling
    // read 15 % too near; nothing real stands in the room.
    const width = 98, height = 130, data = new Float32Array(width * height)
    for (let j = 0; j < height; j++) {
      for (let i = 0; i < width; i++) {
        const exit = shellExit(camera.centre, planRay(camera, m, (i + .5) * W / width, (j + .5) * H / height), SHELL)
        data[j * width + i] = SCALE / (exit.t * (exit.surface === 0 ? 1 : .85)) + OFFSET
      }
    }
    const map = { width, height, data, ms: 0 }
    const fit = fitDepth(map, camera, room)!
    expect(fit.surfaces[0]).toBeCloseTo(1, 2)
    expect(fit.surfaces[1]).toBeCloseTo(.85, 2) // the top wall the camera looks at
    const atWall = { ...desk, id: 'mock_desk_wall', placement: { x_cm: 60, y_cm: 0, rotation: 0 as const } }
    const wallBox = boxes({ ...room, owned_items: [...room.owned_items, atWall] }).find(b => b.id === 'mock_desk_wall')!
    const wallParts = modelParts(wallBox.label, wallBox.x0, wallBox.y0, wallBox.w, wallBox.d, wallBox.h, wallBox.rotation)
    expect(depthMask(camera, m, wallParts, silhouette, { map, fit }, wallBox)).toBeNull()
    // Without the per-surface calibration, the same photo would hide part of the desk.
    expect(depthMask(camera, m, wallParts, silhouette, { map, fit: { ...fit, surfaces: FLAT } }, { ...wallBox, id: 'mock_desk_wall_2' })).not.toBeNull()
  })

  it('keeps the piece visible when the photo behind it is just floor and walls', () => {
    const map = syntheticMap()
    const fit = fitDepth(map, camera, room)!
    expect(depthMask(camera, m, parts, silhouette, { map, fit }, { ...box, id: 'mock_desk_2' })).toBeNull()
  })
})

describe('which existing furniture may hide new pieces', () => {
  // A 2D context that records nothing: enough to run the painter without a real canvas.
  const ctx = new Proxy({}, { get: (_, key) => key === 'getTransform' ? () => ({ a: 1 }) : () => undefined }) as unknown as CanvasRenderingContext2D
  const shelf = { ...room.owned_items[0], id: 'mock_shelf', label: 'Shelf', w_cm: 70, d_cm: 30, height_cm: 109, placement: { x_cm: 170, y_cm: 229, rotation: 0 as const } }
  const withShelf = { ...room, owned_items: [...room.owned_items, shelf] }
  const paint = (depth?: Parameters<typeof paintPhoto>[0]['depth']) => paintPhoto({
    ctx, image: {} as CanvasImageSource, camera, scale: 1, left: 0, top: 0, boxes: boxes(withShelf),
    occluders: new Set(['sample_bed', 'sample_desk']), invalid: new Set(), depth,
  })

  it('with depth, the photo alone decides: plan boxes neither hide new pieces nor catch clicks', () => {
    const map = syntheticMap()
    const painted = paint({ map, fit: fitDepth(map, camera, room)! })
    expect(painted.map(entry => entry.id)).toEqual(['mock_shelf'])
  })

  it('without depth, confirmed furniture hides with its likely shape, not its whole box', () => {
    const painted = paint()
    const bed = painted.find(entry => entry.id === 'sample_bed')!
    expect(bed.shapes).toHaveLength(1)
    // The 50 cm mattress shape is lower in the photo than the 88 cm box it came from.
    const top = (points: { v: number }[]) => Math.min(...points.map(p => p.v))
    expect(top(bed.shapes![0])).toBeGreaterThan(top(bed.hull) + 5)
  })
})
