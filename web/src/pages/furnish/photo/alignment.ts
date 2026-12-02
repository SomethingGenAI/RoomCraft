import { roomSize, wallRect } from '../../plan/model/room'
import type { RoomDraft } from '../../plan/model/room'
import { MIN_POINTS, pixelToPlane, project, rotationMatrix, solveCamera, toCamera } from './camera'
import type { Camera, Solution, Stand, Vec3 } from './camera'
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
  /**
   * The marks lie at nearly one distance from the camera (all on a far wall, say). They fix the
   * camera's view of that distance but hardly its lens and position, so positions near the
   * photographer are uncertain however small the mark error is.
   */
  farOnly: boolean
}

/** Fewer marks than this solve, but a typo in one of them is hard to detect. */
export const RECOMMENDED_POINTS = 6
/** Good alignment: median mark error within 1 % of the image diagonal (goal G3). */
export const GOOD_FRACTION = .01
const FAIR_FRACTION = .02

/** A doorway shot can be taken from just outside the room; no photo is taken from behind a wall. */
export const DOORWAY_CM = 30

/** Where a photo of this room can have been taken from: inside it, or just outside a door. */
export function standArea(room: RoomDraft): Stand {
  const [w, d] = roomSize(room)
  const doors = room.openings.filter(opening => opening.kind === 'door').map(opening => {
    const r = wallRect(room, opening.wall, opening.offset_cm, opening.width_cm, -DOORWAY_CM)
    return [Math.min(r.x_cm, r.x_cm + r.w_cm), Math.min(r.y_cm, r.y_cm + r.d_cm), Math.max(r.x_cm, r.x_cm + r.w_cm), Math.max(r.y_cm, r.y_cm + r.d_cm)] as [number, number, number, number]
  })
  return { areas: [[0, 0, w, d], ...doors], z: [20, room.ceiling_height_cm] }
}

/** How far apart the marked points are in distance from the camera: 1 - nearest / farthest. */
export function depthSpread(camera: Camera, worlds: Vec3[]): number {
  const m = rotationMatrix(camera.rotation)
  const depths = worlds.map(world => toCamera(camera, world, m)[2])
  return 1 - Math.min(...depths) / Math.max(...depths)
}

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
  const stand = standArea(room)
  const solve = (entries: typeof used, seed?: Camera, starts?: number) =>
    solveCamera(entries.map(({ reference, mark }) => ({ world: reference.world, ...mark })), alignment.width, alignment.height,
      { room: bounds, previous: seed, starts, stand })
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
    farOnly: depthSpread(camera, used.map(entry => entry.reference.world)) < FAR_ONLY_SPREAD,
  }
}

/**
 * Below this depth spread the marks cannot fix the lens; see AlignmentResult.farOnly. Chosen from
 * the dev data: the four sample photos with their sample marks spread 0.39-0.76; the empty-room
 * test photos (all marks on the far wall) spread 0.07 and 0.21.
 */
export const FAR_ONLY_SPREAD = .3
/** Shown when AlignmentResult.farOnly is set. */
export const FAR_ONLY_NOTE = 'All your marks are about equally far away, so this photo cannot pin down the lens: pieces near where you stood may look shifted. Add a mark closer to you if the photo shows one.'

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
