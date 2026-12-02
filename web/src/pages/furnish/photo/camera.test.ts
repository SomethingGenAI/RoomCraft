import { describe, expect, it } from 'vitest'
import { lookAt, pixelToPlane, project, rotationMatrix, rotationVector, solveCamera } from './camera'
import type { Camera, Correspondence, Vec3 } from './camera'

const W = 623, H = 830, ROOM: Vec3 = [386, 464, 248]

/** Seeded generator so every run tests the same cameras. */
function random(seed: number) {
  return () => (seed = seed * 16807 % 2147483647) / 2147483647
}

/** Reference points like a user would mark: room and furniture corners at floor and top. */
const reference: Vec3[] = [
  [0, 0, 0], [386, 0, 0], [386, 464, 0], [0, 464, 0], [0, 0, 248], [386, 0, 248],
  [0, 179, 0], [46, 179, 0], [46, 259, 0], [46, 179, 76], [46, 259, 76],
  [319, 58, 0], [319, 174, 0], [319, 58, 73], [319, 174, 73],
  [241, 262, 0], [386, 262, 0], [186, 414, 53], [226, 414, 53], [50, 353, 186],
]

function visible(camera: Camera, noise: () => number, amount = 0): Correspondence[] {
  return reference.flatMap(world => {
    const q = project(camera, world)
    if (!q || q.u < 0 || q.u > W || q.v < 0 || q.v > H) return []
    return [{ world, u: q.u + (noise() - .5) * 2 * amount, v: q.v + (noise() - .5) * 2 * amount }]
  })
}

describe('camera geometry', () => {
  it('round-trips rotation vectors, including half turns', () => {
    for (const r of [[0, 0, 0], [.3, -.2, .1], [Math.PI, 0, 0], [0, Math.PI * .999, 0], [1.2, 1.1, -.4]] as Vec3[]) {
      const back = rotationMatrix(rotationVector(rotationMatrix(r)))
      rotationMatrix(r).forEach((value, i) => expect(back[i]).toBeCloseTo(value, 6))
    }
  })

  it('maps a pixel back to the floor point it shows', () => {
    const camera = lookAt([120, 430, 150], [200, 100, 40], 340, W, H)
    for (const point of [[30, 40], [200, 250], [350, 120], [100, 380]] as const) {
      const q = project(camera, [point[0], point[1], 0])!
      const back = pixelToPlane(camera, q.u, q.v)!
      expect(Math.hypot(back.x - point[0], back.y - point[1])).toBeLessThan(1e-6)
    }
  })

  it('does not project points behind the camera and ignores pixels above the horizon', () => {
    const camera = lookAt([170, 400, 150], [170, 0, 150], 500, W, H)
    expect(project(camera, [170, 460, 0])).toBeNull()
    expect(pixelToPlane(camera, W / 2, 10)).toBeNull()
  })
})

describe('solveCamera', () => {
  it('needs at least four points', () => {
    const camera = lookAt([120, 430, 150], [200, 100, 40], 340, W, H)
    expect(solveCamera(visible(camera, random(1)).slice(0, 3), W, H, { room: ROOM })).toBeNull()
  })

  it('recovers random cameras exactly from clean points (G3a)', () => {
    const next = random(7)
    let solved = 0
    for (let trial = 0; trial < 20; trial++) {
      const centre: Vec3 = [30 + next() * 326, 30 + next() * 404, 90 + next() * 80]
      const target: Vec3 = [next() * 386, next() * 464, next() * 100]
      const camera = lookAt(centre, target, 300 + next() * 400, W, H)
      const points = visible(camera, next)
      if (points.length < 6) continue
      const solution = solveCamera(points, W, H, { room: ROOM })!
      expect(solution.median).toBeLessThan(.01)
      expect(Math.hypot(...solution.camera.centre.map((v, i) => v - centre[i]))).toBeLessThan(.5)
      expect(Math.abs(solution.camera.f / camera.f - 1)).toBeLessThan(.002)
      solved++
    }
    expect(solved).toBeGreaterThanOrEqual(10)
  })

  it('keeps floor positions within a few cm with click noise like the reference rounds (G3a)', () => {
    const next = random(11)
    const floorErrors: number[] = []
    for (let trial = 0; trial < 20; trial++) {
      const camera = lookAt([40 + next() * 300, 300 + next() * 140, 120 + next() * 40], [100 + next() * 200, next() * 150, 30], 330 + next() * 350, W, H)
      const points = visible(camera, next, 1.5) // ±1.5 px, more than the measured 0.6 px median
      if (points.length < 6) continue
      const solution = solveCamera(points, W, H, { room: ROOM })!
      for (const [x, y] of [[100, 120], [200, 250], [300, 350]]) {
        const q = project(camera, [x, y, 0])
        if (!q || q.u < 0 || q.u > W || q.v < 0 || q.v > H) continue
        const back = pixelToPlane(solution.camera, q.u, q.v)!
        floorErrors.push(Math.hypot(back.x - x, back.y - y))
      }
    }
    floorErrors.sort((a, b) => a - b)
    expect(floorErrors.length).toBeGreaterThan(20)
    expect(floorErrors[Math.floor(floorErrors.length / 2)]).toBeLessThan(2)
    expect(floorErrors[Math.floor(floorErrors.length * .9)]).toBeLessThan(5)
  })

  it('isolates one wrongly labelled point instead of bending the camera around it', () => {
    const camera = lookAt([140, 440, 150], [200, 60, 40], 340, W, H)
    const points = visible(camera, random(3))
    points[2] = { ...points[2], u: points[2].u + 60 }
    const solution = solveCamera(points, W, H, { room: ROOM })!
    expect(solution.errors[2]).toBeGreaterThan(40)
    expect(solution.median).toBeLessThan(1)
  })
})
