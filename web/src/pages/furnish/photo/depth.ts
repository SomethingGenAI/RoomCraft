import { blockedAreas, ownedRects, roomSize } from '../../plan/model/room'
import { isMockFurniture } from '../mocks'
import type { RoomDraft } from '../../plan/model/room'
import { pixelToPlane, rotationMatrix, toCamera } from './camera'
import type { Camera, Vec3 } from './camera'
import type { DepthRequest, DepthResponse } from './depthMessages'

/** Relative inverse depth from the model: larger is nearer; scale and offset unknown. */
export type DepthMap = { width: number; height: number; data: Float32Array; ms: number }
/**
 * The model's values for this photo in camera terms: value ≈ scale / depth_cm + offset, fitted on
 * the floor. `shell` is the room box [width, depth, ceiling] in cm and `surfaces` how the photo's
 * depth compares with that empty box on each of its six surfaces (see SURFACES).
 */
export type DepthFit = { scale: number; offset: number; samples: number; spread: number; shell: Vec3; surfaces: number[] }

// ---- Running the model -----------------------------------------------------------------

let worker: Worker | null = null
let nextId = 0
const waiting = new Map<number, (response: DepthResponse) => void>()
const cache = new WeakMap<File, Promise<DepthMap>>()
/** Long enough for the first model download on a slow connection; then depth counts as unavailable. */
const TIMEOUT_MS = 90_000

/** A worker that fails to load or crashes never answers; fail everything it owes instead of waiting forever. */
function failAll(error: string) {
  for (const [id, resolve] of waiting) resolve({ id, ok: false, error })
  waiting.clear()
  worker?.terminate()
  worker = null
}

/** Depth for a photo, computed once per file in a worker. Rejects where workers are missing. */
export function estimateDepth(file: File): Promise<DepthMap> {
  let promise = cache.get(file)
  if (!promise) {
    promise = (async () => {
      if (typeof Worker === 'undefined' || typeof createImageBitmap === 'undefined') throw new Error('Depth is not available in this browser.')
      if (!worker) {
        worker = new Worker(new URL('./depth.worker.ts', import.meta.url), { type: 'module' })
        worker.onmessage = ({ data }: MessageEvent<DepthResponse>) => { waiting.get(data.id)?.(data); waiting.delete(data.id) }
        worker.onerror = event => { event.preventDefault(); failAll(event.message || 'The depth worker could not start.') }
        worker.onmessageerror = () => failAll('The depth worker sent an unreadable answer.')
      }
      const image = await createImageBitmap(file, { resizeWidth: 1024, resizeQuality: 'high' })
      const id = nextId++
      const response = await new Promise<DepthResponse>(resolve => {
        const timer = setTimeout(() => { waiting.delete(id); resolve({ id, ok: false, error: 'Depth took too long.' }) }, TIMEOUT_MS)
        waiting.set(id, answer => { clearTimeout(timer); resolve(answer) })
        worker!.postMessage({ id, image } satisfies DepthRequest, [image])
      })
      if (!response.ok) throw new Error(response.error)
      return { width: response.width, height: response.height, data: response.data, ms: response.ms }
    })()
    cache.set(file, promise)
    promise.catch(() => cache.delete(file))
  }
  return promise
}

// ---- Giving the depth a scale ------------------------------------------------------------

/**
 * Fit the model's values to the true inverse depth of visible floor. The solved camera knows
 * how far every floor pixel is; furniture footprints, blocked areas and the room's edges are
 * left out. Robust: three rounds of least squares, each dropping points beyond 3 MAD.
 * Returns null when too little floor is visible or the fit does not hold.
 */
export function fitDepth(map: DepthMap, camera: Camera, room: RoomDraft): DepthFit | null {
  const [w, d] = roomSize(room)
  const margin = 15
  const covered = [...ownedRects(room), ...blockedAreas(room)]
  const m = rotationMatrix(camera.rotation)
  const xs: number[] = [], ys: number[] = []
  // Every third cell is plenty for two unknowns and keeps this one-off fit short.
  for (let j = 1; j < map.height; j += 3) {
    for (let i = 1; i < map.width; i += 3) {
      const u = (i + .5) * camera.width / map.width, v = (j + .5) * camera.height / map.height
      const floor = pixelToPlane(camera, u, v)
      if (!floor || floor.x < margin || floor.y < margin || floor.x > w - margin || floor.y > d - margin) continue
      if (covered.some(r => floor.x > r.x_cm - margin && floor.x < r.x_cm + r.w_cm + margin && floor.y > r.y_cm - margin && floor.y < r.y_cm + r.d_cm + margin)) continue
      const z = toCamera(camera, [floor.x, floor.y, 0], m)[2]
      xs.push(1 / z); ys.push(map.data[j * map.width + i])
    }
  }
  if (xs.length < 120) return null
  let keep = xs.map((_, i) => i)
  let fit = { scale: 0, offset: 0 }
  for (let round = 0; round < 3; round++) {
    const n = keep.length
    const mx = keep.reduce((s, i) => s + xs[i], 0) / n, my = keep.reduce((s, i) => s + ys[i], 0) / n
    const sxx = keep.reduce((s, i) => s + (xs[i] - mx) ** 2, 0)
    if (sxx <= 0) return null
    const scale = keep.reduce((s, i) => s + (xs[i] - mx) * (ys[i] - my), 0) / sxx
    fit = { scale, offset: my - scale * mx }
    const residuals = keep.map(i => Math.abs(ys[i] - fit.offset - fit.scale * xs[i]))
    const mad = [...residuals].sort((a, b) => a - b)[Math.floor(residuals.length / 2)] || 1e-9
    keep = keep.filter((_, k) => residuals[k] <= 3 * mad)
  }
  if (fit.scale <= 0 || keep.length < 80) return null
  const values = keep.map(i => ys[i])
  const range = Math.max(...values) - Math.min(...values)
  const residuals = keep.map(i => Math.abs(ys[i] - fit.offset - fit.scale * xs[i])).sort((a, b) => a - b)
  const spread = residuals[Math.floor(residuals.length / 2)] / (range || 1)
  if (spread >= .08) return null
  const shell: Vec3 = [w, d, room.ceiling_height_cm]
  return { ...fit, samples: keep.length, spread, shell, surfaces: surfaceRatios(map, camera, room, { ...fit, shell }) }
}

/** Shell surfaces in `DepthFit.surfaces` order: floor, top, right, bottom and left wall, ceiling. */
export const SURFACES = ['floor', 'top wall', 'right wall', 'bottom wall', 'left wall', 'ceiling'] as const

/**
 * Where a ray from inside (or a doorway of) the room box leaves it: distance along `dir` and
 * the surface it leaves through (index into SURFACES). With `dir` scaled to unit camera depth,
 * the distance is the depth in the photo.
 */
export function shellExit(origin: Vec3, dir: Vec3, shell: Vec3): { t: number; surface: number } {
  let t = Infinity, surface = -1
  // Leaving through the low or high side of each axis: x -> left/right wall, y -> top/bottom wall, z -> floor/ceiling.
  const sides = [[4, 2], [1, 3], [0, 5]]
  for (let axis = 0; axis < 3; axis++) {
    if (Math.abs(dir[axis]) < 1e-12) continue
    const high = dir[axis] > 0, exit = ((high ? shell[axis] : 0) - origin[axis]) / dir[axis]
    if (exit < t) { t = exit; surface = sides[axis][high ? 1 : 0] }
  }
  return { t, surface }
}

/**
 * The depth model is fitted on the floor, but reads walls and the ceiling nearer than they are
 * (about 13 % in the empty-room test photos, 2 Dec). Per surface, the median ratio of photo depth
 * to the empty room box, over rays that meet no furniture or obstacle in the plan. Comparing with
 * that, not with the raw box, tells "only the room is here" from "a real object is here".
 */
function surfaceRatios(map: DepthMap, camera: Camera, room: RoomDraft, fit: Pick<DepthFit, 'scale' | 'offset' | 'shell'>): number[] {
  const m = rotationMatrix(camera.rotation)
  const solids = [
    ...ownedRects(room).filter(rect => !isMockFurniture(rect.id)).map(rect => ({ ...rect, h: room.owned_items.find(item => item.id === rect.id)?.height_cm ?? 0 })),
    ...room.obstacles.map(obstacle => ({ ...obstacle, h: obstacle.height_cm })),
  ]
  const ratios: number[][] = SURFACES.map(() => [])
  for (let j = 1; j < map.height; j += 3) {
    for (let i = 1; i < map.width; i += 3) {
      const dir = rayDirection(camera, m, (i + .5) * camera.width / map.width, (j + .5) * camera.height / map.height)
      const exit = shellExit(camera.centre, dir, fit.shell)
      if (exit.surface < 0 || !(exit.t > 0)) continue
      if (solids.some(box => hitsBox(camera.centre, dir, [box.x_cm, box.y_cm, 0], [box.x_cm + box.w_cm, box.y_cm + box.d_cm, box.h], exit.t))) continue
      const photo = photoDepth(map, fit as DepthFit, i, j)
      if (Number.isFinite(photo)) ratios[exit.surface].push(photo / exit.t)
    }
  }
  // Too few rays on a surface (barely in view): trust the floor fit there.
  return ratios.map(list => list.length < 30 ? 1 : list.sort((a, b) => a - b)[Math.floor(list.length / 2)])
}

/** Plan-axes direction of the ray through photo pixel (u, v), scaled to unit depth in the photo. */
export function rayDirection(camera: Camera, m: ReturnType<typeof rotationMatrix>, u: number, v: number): Vec3 {
  const lx = (u - camera.width / 2) / camera.f, ly = (v - camera.height / 2) / camera.f
  // World direction Rᵀ·local in the right-handed frame, then y flipped back to plan axes.
  return [m[0] * lx + m[3] * ly + m[6], -(m[1] * lx + m[4] * ly + m[7]), m[2] * lx + m[5] * ly + m[8]]
}

function hitsBox(origin: Vec3, dir: Vec3, lo: Vec3, hi: Vec3, before: number): boolean {
  let near = 0, far = before
  for (let axis = 0; axis < 3 && near <= far; axis++) {
    if (Math.abs(dir[axis]) < 1e-12) { if (origin[axis] < lo[axis] || origin[axis] > hi[axis]) return false; continue }
    let t0 = (lo[axis] - origin[axis]) / dir[axis], t1 = (hi[axis] - origin[axis]) / dir[axis]
    if (t0 > t1) [t0, t1] = [t1, t0]
    near = Math.max(near, t0); far = Math.min(far, t1)
  }
  return near <= far
}

/** How much nearer than the empty room (after SURFACES calibration) the photo must be to show a real object. */
export const SHELL_MARGIN = .12

/** Whether the photo shows something real here: clearly nearer than the calibrated empty room behind. */
export function photoAboveShell(photo: number, exit: { t: number; surface: number }, fit: DepthFit): boolean {
  if (exit.surface < 0 || !Number.isFinite(exit.t)) return true
  return photo < exit.t * fit.surfaces[exit.surface] * (1 - SHELL_MARGIN)
}

/** Depth in cm that the photo shows at a depth-map cell; Infinity for "far away". */
export function photoDepth(map: DepthMap, fit: DepthFit, i: number, j: number): number {
  const value = map.data[j * map.width + i] - fit.offset
  return value > 0 ? fit.scale / value : Infinity
}

/**
 * Whether the photo shows something clearly nearer than a new piece's surface at `itemDepth`.
 * The margin grows with distance because relative depth gets coarser further away.
 */
export function photoInFront(photo: number, itemDepth: number): boolean {
  return photo < itemDepth - Math.max(10, .08 * itemDepth)
}
