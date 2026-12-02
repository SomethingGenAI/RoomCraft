import { blockedAreas, ownedRects, roomSize } from '../../plan/model/room'
import type { RoomDraft } from '../../plan/model/room'
import { pixelToPlane, rotationMatrix, toCamera } from './camera'
import type { Camera } from './camera'
import type { DepthRequest, DepthResponse } from './depthMessages'

/** Relative inverse depth from the model: larger is nearer; scale and offset unknown. */
export type DepthMap = { width: number; height: number; data: Float32Array; ms: number }
/** The model's values for this photo in camera terms: value ≈ scale / depth_cm + offset. */
export type DepthFit = { scale: number; offset: number; samples: number; spread: number }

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
  return spread < .08 ? { ...fit, samples: keep.length, spread } : null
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
