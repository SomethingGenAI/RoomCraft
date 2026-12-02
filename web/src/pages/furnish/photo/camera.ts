/**
 * Pinhole camera for one room photo, in plan centimetres.
 *
 * Plan axes follow docs/decisions.md: origin at the room's top-left, x right, y down (away
 * from the top wall), z up from the floor. Internally the y axis is flipped so that the world
 * frame is right-handed. The model has a single focal length, square pixels and the principal
 * point at the image centre; phone photos (including 0.5x lenses) are already undistorted.
 *
 * Everything here is deterministic geometry code. No model output decides a camera.
 */

export type Vec3 = [number, number, number]
export type Camera = {
  /** Focal length in image pixels. */
  f: number
  /** Image size in pixels; the principal point is its centre. */
  width: number
  height: number
  /** Rotation vector (axis × angle) from world to camera axes. */
  rotation: Vec3
  /** Camera centre in plan cm (x right, y down, z up). */
  centre: Vec3
}
/** A plan point (cm) and where it appears in the photo (pixels). */
export type Correspondence = { world: Vec3; u: number; v: number }
export type Projection = { u: number; v: number; depth: number }

/** Distance in front of the camera below which points are not drawn (cm). */
export const NEAR_CM = 5

type Mat3 = [number, number, number, number, number, number, number, number, number]

export function rotationMatrix([a, b, c]: Vec3): Mat3 {
  const theta = Math.hypot(a, b, c)
  if (theta < 1e-12) return [1, 0, 0, 0, 1, 0, 0, 0, 1]
  const [x, y, z] = [a / theta, b / theta, c / theta]
  const s = Math.sin(theta), k = 1 - Math.cos(theta)
  return [
    1 - k * (y * y + z * z), -s * z + k * x * y, s * y + k * x * z,
    s * z + k * x * y, 1 - k * (x * x + z * z), -s * x + k * y * z,
    -s * y + k * x * z, s * x + k * y * z, 1 - k * (x * x + y * y),
  ]
}

export function rotationVector(m: Mat3): Vec3 {
  const cos = Math.max(-1, Math.min(1, (m[0] + m[4] + m[8] - 1) / 2))
  const theta = Math.acos(cos)
  if (theta < 1e-9) return [0, 0, 0]
  if (Math.PI - theta < 1e-6) {
    // Near 180°: take the axis from the diagonal, signs from the off-diagonal terms.
    const x = Math.sqrt(Math.max(0, (m[0] + 1) / 2))
    const y = Math.sqrt(Math.max(0, (m[4] + 1) / 2)) * (m[1] >= 0 ? 1 : -1)
    const z = Math.sqrt(Math.max(0, (m[8] + 1) / 2)) * (m[2] >= 0 ? 1 : -1)
    return [x * theta, y * theta, z * theta]
  }
  const scale = theta / (2 * Math.sin(theta))
  return [(m[7] - m[5]) * scale, (m[2] - m[6]) * scale, (m[3] - m[1]) * scale]
}

/** Camera-frame coordinates (x right, y down, z forward) of a plan point. */
export function toCamera(camera: Camera, [x, y, z]: Vec3, m: Mat3 = rotationMatrix(camera.rotation)): Vec3 {
  const dx = x - camera.centre[0], dy = -(y - camera.centre[1]), dz = z - camera.centre[2]
  return [m[0] * dx + m[1] * dy + m[2] * dz, m[3] * dx + m[4] * dy + m[5] * dz, m[6] * dx + m[7] * dy + m[8] * dz]
}

/** Image position of a camera-frame point; callers check depth first. */
export function imageOf(camera: Camera, [x, y, z]: Vec3): { u: number; v: number } {
  return { u: camera.width / 2 + camera.f * x / z, v: camera.height / 2 + camera.f * y / z }
}

/** Where a plan point appears in the photo, or null when it is behind the camera. */
export function project(camera: Camera, point: Vec3): Projection | null {
  const local = toCamera(camera, point)
  if (local[2] < NEAR_CM) return null
  return { ...imageOf(camera, local), depth: local[2] }
}

/** The plan point at height z (default: the floor) that a photo pixel looks at. */
export function pixelToPlane(camera: Camera, u: number, v: number, z = 0): { x: number; y: number } | null {
  const m = rotationMatrix(camera.rotation)
  const local: Vec3 = [(u - camera.width / 2) / camera.f, (v - camera.height / 2) / camera.f, 1]
  // World direction = Rᵀ · local (right-handed frame), then flip y back to plan axes.
  const dx = m[0] * local[0] + m[3] * local[1] + m[6] * local[2]
  const dy = m[1] * local[0] + m[4] * local[1] + m[7] * local[2]
  const dz = m[2] * local[0] + m[5] * local[1] + m[8] * local[2]
  if (Math.abs(dz) < 1e-9) return null
  const t = (z - camera.centre[2]) / dz
  if (t <= 0) return null
  return { x: camera.centre[0] + t * dx, y: camera.centre[1] - t * dy }
}

/** Camera at `centre` looking at `target` with the image's up direction along +z. */
export function lookAt(centre: Vec3, target: Vec3, f: number, width: number, height: number): Camera {
  const flip = (p: Vec3): Vec3 => [p[0], -p[1], p[2]]
  const c = flip(centre), t = flip(target)
  const forward = normalise([t[0] - c[0], t[1] - c[1], t[2] - c[2]])
  let right = cross(forward, [0, 0, 1])
  if (Math.hypot(...right) < 1e-9) right = [1, 0, 0]
  right = normalise(right)
  const down = cross(forward, right)
  const m: Mat3 = [...right, ...down, ...forward] as Mat3
  return { f, width, height, centre, rotation: rotationVector(m) }
}

function cross(a: Vec3, b: Vec3): Vec3 {
  return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
}
function normalise(a: Vec3): Vec3 {
  const n = Math.hypot(...a)
  return [a[0] / n, a[1] / n, a[2] / n]
}

// ---- Solving a camera from correspondences ----------------------------------------------

const PARAMS = 7 // f, rotation (3), centre (3)
const pack = (c: Camera) => [c.f, ...c.rotation, ...c.centre]
const unpack = (p: number[], width: number, height: number): Camera =>
  ({ f: p[0], rotation: [p[1], p[2], p[3]], centre: [p[4], p[5], p[6]], width, height })

/**
 * Where the photographer can have stood: plan rectangles [x0, y0, x1, y1] in cm (the room, and a
 * strip outside each door) and a camera height range. Marks that all lie on far walls cannot tell
 * a wide lens close by from a narrow lens far away; without this, such a camera drifts behind a
 * wall and pieces near the photographer are drawn tens of cm off (empty-room test, 2 Dec).
 */
export type Stand = { areas: Array<[number, number, number, number]>; z: [number, number] }
/** Pixels of residual per cm the camera stands outside its `Stand`: firm, but only where marks cannot decide. */
const STAND_PX_PER_CM = 2

/** Cm from (x, y) to the nearest stand area, as an [x, y] gap (0 inside). */
export function standGap(stand: Stand, x: number, y: number): [number, number] {
  let best: [number, number] = [Infinity, Infinity]
  for (const [x0, y0, x1, y1] of stand.areas) {
    const gap: [number, number] = [Math.max(x0 - x, 0, x - x1), Math.max(y0 - y, 0, y - y1)]
    if (Math.hypot(...gap) < Math.hypot(...best)) best = gap
  }
  return best
}

/** Pixel errors, made robust: beyond `huber` px an error counts linearly, not squared. */
function residuals(p: number[], points: Correspondence[], width: number, height: number, huber: number, out: Float64Array, stand?: Stand) {
  const camera = unpack(p, width, height), m = rotationMatrix(camera.rotation)
  for (let i = 0; i < points.length; i++) {
    const local = toCamera(camera, points[i].world, m)
    if (local[2] < NEAR_CM) { out[2 * i] = 1e3; out[2 * i + 1] = 1e3; continue }
    const { u, v } = imageOf(camera, local)
    out[2 * i] = robust(u - points[i].u, huber)
    out[2 * i + 1] = robust(v - points[i].v, huber)
  }
  if (stand) {
    const [x, y, z] = camera.centre, [gx, gy] = standGap(stand, x, y), n = 2 * points.length
    out[n] = STAND_PX_PER_CM * gx
    out[n + 1] = STAND_PX_PER_CM * gy
    out[n + 2] = STAND_PX_PER_CM * Math.max(stand.z[0] - z, 0, z - stand.z[1])
  }
  if (p[0] <= 0) out.fill(1e3) // keep the focal length positive
}
function robust(r: number, delta: number): number {
  const a = Math.abs(r)
  return a <= delta ? r : Math.sign(r) * Math.sqrt(2 * delta * a - delta * delta)
}
const sumSquares = (r: Float64Array) => { let s = 0; for (const v of r) s += v * v; return s }

/** Damped Gauss–Newton (Levenberg–Marquardt) with a forward-difference Jacobian. */
function refine(start: number[], points: Correspondence[], width: number, height: number, huber: number, iterations: number, stand?: Stand): { p: number[]; cost: number } {
  const n = points.length * 2 + (stand ? 3 : 0)
  let p = start.slice(), lambda = 1e-3
  const r = new Float64Array(n), trial = new Float64Array(n), shifted = new Float64Array(n)
  const jac = new Float64Array(n * PARAMS)
  residuals(p, points, width, height, huber, r, stand)
  let cost = sumSquares(r)
  for (let iteration = 0; iteration < iterations; iteration++) {
    for (let j = 0; j < PARAMS; j++) {
      const step = 1e-6 * Math.max(1, Math.abs(p[j]))
      const q = p.slice(); q[j] += step
      residuals(q, points, width, height, huber, shifted, stand)
      for (let i = 0; i < n; i++) jac[i * PARAMS + j] = (shifted[i] - r[i]) / step
    }
    const a = new Float64Array(PARAMS * PARAMS), g = new Float64Array(PARAMS)
    for (let i = 0; i < n; i++) {
      for (let j = 0; j < PARAMS; j++) {
        const jij = jac[i * PARAMS + j]
        g[j] += jij * r[i]
        for (let k = j; k < PARAMS; k++) a[j * PARAMS + k] += jij * jac[i * PARAMS + k]
      }
    }
    for (let j = 0; j < PARAMS; j++) for (let k = 0; k < j; k++) a[j * PARAMS + k] = a[k * PARAMS + j]
    let improved = false
    while (lambda < 1e10) {
      const damped = Array.from(a)
      for (let j = 0; j < PARAMS; j++) damped[j * PARAMS + j] += lambda * (a[j * PARAMS + j] + 1e-9)
      const delta = solveLinear(damped, Array.from(g, v => -v))
      if (!delta) { lambda *= 4; continue }
      const q = p.map((v, j) => v + delta[j])
      residuals(q, points, width, height, huber, trial, stand)
      const next = sumSquares(trial)
      if (next < cost) {
        const change = Math.max(...delta.map(Math.abs))
        p = q; cost = next; r.set(trial); lambda = Math.max(lambda / 3, 1e-9); improved = true
        if (change < 1e-7) return { p, cost }
        break
      }
      lambda *= 4
    }
    if (!improved) break
  }
  return { p, cost }
}

/** Gaussian elimination with partial pivoting; null if singular. */
export function solveLinear(a: number[], b: number[]): number[] | null {
  const n = b.length, m = a.slice(), x = b.slice()
  for (let c = 0; c < n; c++) {
    let pivot = c
    for (let r = c + 1; r < n; r++) if (Math.abs(m[r * n + c]) > Math.abs(m[pivot * n + c])) pivot = r
    if (Math.abs(m[pivot * n + c]) < 1e-14) return null
    if (pivot !== c) {
      for (let k = 0; k < n; k++) [m[c * n + k], m[pivot * n + k]] = [m[pivot * n + k], m[c * n + k]]
      ;[x[c], x[pivot]] = [x[pivot], x[c]]
    }
    for (let r = c + 1; r < n; r++) {
      const factor = m[r * n + c] / m[c * n + c]
      if (!factor) continue
      for (let k = c; k < n; k++) m[r * n + k] -= factor * m[c * n + k]
      x[r] -= factor * x[c]
    }
  }
  for (let r = n - 1; r >= 0; r--) {
    let s = x[r]
    for (let k = r + 1; k < n; k++) s -= m[r * n + k] * x[k]
    x[r] = s / m[r * n + r]
  }
  return x
}

export type Solution = {
  camera: Camera
  /** Pixel distance between each marked point and where the solved camera puts it. */
  errors: number[]
  /** Median of `errors`. */
  median: number
}

export type SolveOptions = {
  /** Room bounds used to seed camera positions: [width, depth, ceiling] in cm. */
  room: Vec3
  /** Errors above this many pixels count linearly, so one slip cannot drag the fit. */
  huber?: number
  /** Number of seeded starts; more is slower but less likely to miss the true camera. */
  starts?: number
  /** A previous camera for the same photo, tried first. */
  previous?: Camera
  /** Where the photographer can have stood; keeps an undecided camera out of the walls. */
  stand?: Stand
}

/** Minimum marked points for a camera: 7 unknowns need at least 4 points (8 equations). */
export const MIN_POINTS = 4

/**
 * Find the camera that best explains marked points. Seeds cameras on a grid of positions
 * inside the room looking at the points' centroid, refines each briefly, then fully refines
 * the best. Deterministic: the same input gives the same camera.
 */
export function solveCamera(points: Correspondence[], width: number, height: number, options: SolveOptions): Solution | null {
  if (points.length < MIN_POINTS) return null
  const huber = options.huber ?? 3
  const [roomW, roomD, ceiling] = options.room
  const centroid: Vec3 = [0, 1, 2].map(i => points.reduce((s, p) => s + p.world[i], 0) / points.length) as Vec3
  const diagonal = Math.hypot(width, height)
  const seeds: Camera[] = options.previous ? [options.previous] : []
  const count = Math.max(2, Math.round(Math.sqrt((options.starts ?? 48) / 3)))
  for (let i = 0; i < count; i++) {
    for (let j = 0; j < count; j++) {
      const x = roomW * (i + .5) / count, y = roomD * (j + .5) / count
      for (const focal of [.45, .75, 1.1]) {
        seeds.push(lookAt([x, y, Math.min(150, ceiling * .6)], centroid, focal * diagonal, width, height))
      }
    }
  }
  let best: { p: number[]; cost: number } | null = null
  for (const seed of seeds) {
    const trial = refine(pack(seed), points, width, height, huber, 25, options.stand)
    if (!best || trial.cost < best.cost) best = trial
  }
  const final = refine(best!.p, points, width, height, huber, 200, options.stand)
  const camera = unpack(final.p, width, height)
  const errors = points.map(point => {
    const q = project(camera, point.world)
    return q ? Math.hypot(q.u - point.u, q.v - point.v) : Infinity
  })
  if (errors.some(e => !Number.isFinite(e))) return null
  const sorted = [...errors].sort((a, b) => a - b)
  return { camera, errors, median: sorted[Math.floor(sorted.length / 2)] }
}
