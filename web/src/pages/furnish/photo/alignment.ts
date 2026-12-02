import { roomSize } from '../../plan/model/room'
import type { RoomDraft } from '../../plan/model/room'
import { MIN_POINTS, pixelToPlane, project, solveCamera } from './camera'
import type { Camera, Solution } from './camera'
import { references } from './references'
import type { Reference } from './references'

export type Mark = { u: number; v: number }
/** Marked reference points of one photo, keyed by reference id. */
export type Marks = Record<string, Mark>
export type AlignmentSource = 'sample' | 'user'
export type Alignment = { marks: Marks; source: AlignmentSource; width: number; height: number }

/** Where the photo and the plan disagree; shown as a hint, never applied to the plan. */
export type Hint = { element: string; text: string; px: number; cm?: number }
export type Quality = 'good' | 'fair' | 'poor'
export type AlignmentResult = {
  camera: Camera
  solution: Solution
  /** Marks that matched a reference in the current plan, with their pixel error. */
  used: Array<{ reference: Reference; mark: Mark; error: number }>
  quality: Quality
  hints: Hint[]
}

/** Fewer marks than this solve, but a typo in one of them is hard to detect. */
export const RECOMMENDED_POINTS = 6
/** Good alignment: median mark error within 1 % of the image diagonal (goal G3). */
export const GOOD_FRACTION = .01
const FAIR_FRACTION = .02

export function quality(medianPx: number, width: number, height: number): Quality {
  const fraction = medianPx / Math.hypot(width, height)
  return fraction <= GOOD_FRACTION ? 'good' : fraction <= FAIR_FRACTION ? 'fair' : 'poor'
}

/**
 * Solve the photo's camera from its marks against the current plan. Marks whose reference no
 * longer exists (deleted furniture) are ignored. Returns null below MIN_POINTS usable marks.
 */
export function solveAlignment(room: RoomDraft, alignment: Alignment, previous?: Camera): AlignmentResult | null {
  const byId = new Map(references(room).map(reference => [reference.id, reference]))
  const used = Object.entries(alignment.marks).flatMap(([id, mark]) => {
    const reference = byId.get(id)
    return reference ? [{ reference, mark }] : []
  })
  if (used.length < MIN_POINTS) return null
  const [w, d] = roomSize(room)
  const bounds: [number, number, number] = [w, d, room.ceiling_height_cm]
  const solve = (entries: typeof used, seed?: Camera, starts?: number) =>
    solveCamera(entries.map(({ reference, mark }) => ({ world: reference.world, ...mark })), alignment.width, alignment.height,
      { room: bounds, previous: seed, starts })
  let solution = solve(used, previous)
  if (!solution) return null
  const limit = (s: Solution) => Math.max(GOOD_FRACTION * Math.hypot(alignment.width, alignment.height), 3 * s.median)
  // A misplaced element with many marks can pull the camera instead of standing out. When marks
  // disagree, leave out one element at a time; if the rest then fits clearly better, that element
  // is the one the plan has wrong. At most two elements are set aside per photo.
  const excluded = new Set<string>()
  for (let round = 0; round < 2; round++) {
    const remaining = used.filter(entry => !excluded.has(entry.reference.element))
    const current = round === 0 ? solution : solve(remaining, solution.camera, 12)!
    if (!current.errors.some(error => error > limit(current))) break
    let best: { element: string; solution: Solution } | null = null
    for (const element of new Set(remaining.map(entry => entry.reference.element))) {
      const rest = remaining.filter(entry => entry.reference.element !== element)
      if (rest.length < RECOMMENDED_POINTS) continue
      const trial = solve(rest, current.camera, 12)
      if (trial && (!best || trial.median < best.solution.median)) best = { element, solution: trial }
    }
    if (!best || best.solution.median > current.median / 2) break
    excluded.add(best.element)
    solution = best.solution
  }
  const camera = solution.camera
  const withErrors = used.map(entry => {
    const q = project(camera, entry.reference.world)
    return { ...entry, error: q ? Math.hypot(q.u - entry.mark.u, q.v - entry.mark.v) : Infinity }
  })
  return {
    camera, solution, used: withErrors,
    quality: quality(solution.median, alignment.width, alignment.height),
    hints: disagreementHints(camera, withErrors, solution.median),
  }
}

/** Floor offsets below this are within marking accuracy and produce no hint. */
export const MIN_HINT_CM = 10
const WALL_SIDES = { left: 'the left wall', right: 'the right wall', top: 'the top wall', bottom: 'the bottom wall' }

/**
 * Turn marks that the solved camera cannot explain into plain hints. A mark counts when its
 * error is both above 1 % of the image diagonal and well above the photo's typical error.
 * Floor marks also say how far the element appears from its plan position, in cm.
 */
export function disagreementHints(camera: Camera, used: AlignmentResult['used'], median: number): Hint[] {
  const limit = Math.max(GOOD_FRACTION * Math.hypot(camera.width, camera.height), 3 * median)
  const worst = new Map<string, AlignmentResult['used'][number]>()
  for (const entry of used) {
    if (entry.error <= limit) continue
    const current = worst.get(entry.reference.element)
    if (!current || entry.error > current.error) worst.set(entry.reference.element, entry)
  }
  return [...worst.values()].sort((a, b) => b.error - a.error).flatMap(({ reference, mark, error }) => {
    const px = Math.round(error)
    const seen = reference.floor ? pixelToPlane(camera, mark.u, mark.v) : null
    if (seen) {
      const dx = seen.x - reference.world[0], dy = seen.y - reference.world[1]
      const cm = Math.round(Math.hypot(dx, dy) / 5) * 5
      // Marks on distant floor are only good to a few cm; smaller offsets are not worth a hint.
      if (cm < MIN_HINT_CM) return []
      const side = Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? WALL_SIDES.right : WALL_SIDES.left) : (dy > 0 ? WALL_SIDES.bottom : WALL_SIDES.top)
      return [{ element: reference.element, px, cm, text: `In this photo, the ${reference.elementLabel} looks about ${cm} cm closer to ${side} than in your plan.` }]
    }
    return [{ element: reference.element, px, text: `The ${reference.elementLabel} does not line up with this photo (${px} px off). Check its size and position in your plan, or move its mark.` }]
  })
}

/**
 * Existing furniture whose place this photo confirms: it has marks here and no disagreement
 * hint. Only these may hide new furniture behind them. A piece the photo does not confirm (a
 * chair that moved, an estimate in the plan) would otherwise paste photo pixels of whatever
 * really stands there over the new furniture.
 */
export function confirmedElements(result: AlignmentResult | null): Set<string> {
  if (!result) return new Set()
  const disputed = new Set(result.hints.map(hint => hint.element))
  return new Set(result.used.map(entry => entry.reference.element).filter(element => !disputed.has(element)))
}
