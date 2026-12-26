import { budgetCents } from '../pages/ideas/wishes'
import { MAX_ROOM_SIDE_CM, resizeRoom, resizeWall, roomSize, type RoomDraft } from '../pages/plan/model/room'

/** Typed measurements are still user input. Match an explicit room size only,
 * never an item's dimensions. Confirm changes before using them in planning. */
export type BriefInputs = { width: number; depth: number; budget: string }

function centimetres(value: string, unit: string) {
  const size = Number(value.replace(',', '.')) * (unit === 'm' ? 100 : 1)
  return Math.abs(Math.round(size) - size) < 1e-8 ? Math.round(size) : NaN
}

export function briefInputs(text: string, room: RoomDraft, budget: string): BriefInputs | string | null {
  const raw = text.trim().toLowerCase()
  const [width, depth] = roomSize(room)
  const next = { width, depth, budget }
  const sizes: number[][] = []
  const pairs = /\b(\d+(?:[.,]\d+)?)\s*(cm|m)?\s*(?:x|×|by)\s*(\d+(?:[.,]\d+)?)\s*(cm|m)\b/g
  for (const match of raw.matchAll(pairs)) {
    const [, a, unit, b, last] = match
    const before = raw.slice(0, match.index)
    const after = raw.slice(match.index + match[0].length)
    const roomBefore = /\b(?:room|bedroom|studio|zimmer)(?:\s+(?:size|is|of|measures|measuring|ist))?\s*[:=,]?\s*$/.test(before)
    const roomAfter = /^\s*(?:(?:small|large|student|studio|living|dorm)\s+)?(?:bedroom|room|studio|zimmer)\b/.test(after)
    if (!roomBefore && !roomAfter) continue
    if (/^\s*(?:bed|mattress|desk|table|shelf|wardrobe|bett)\b/.test(after)) continue
    sizes.push([centimetres(a, unit || last), centimetres(b, last)])
  }
  if (sizes.length > 1 || sizes.some(pair => pair.some(x => !Number.isInteger(x) || x < 1 || x > MAX_ROOM_SIDE_CM)))
    return 'Give one room size in whole centimetres, for example “room 400 × 320 cm”.'
  if (sizes.length) [next.width, next.depth] = sizes[0]

  // Only a total budget, never an item price. A higher limit always requires
  // an explicit confirmation, just like changing the measurements.
  const amounts = new Set<string>()
  const prices = /(?:€\s*|\beur\s+)(\d+(?:[.,]\d+)*)|\b(\d+(?:[.,]\d+)*)\s*(?:€|eur(?:os?)?\b)/g
  for (const match of raw.matchAll(prices)) {
    const before = raw.slice(0, match.index)
    const after = raw.slice(match.index + match[0].length)
    const total = /\b(?:budget|spend|total|all in|overall|everything|whole room)(?:\s+(?:of|is|up to|under|below|at most|limit|to|is set to))?\s*[:=,]?\s*$/.test(before) ||
      /^\s*(?:budget|total|in total|all in|overall|for (?:my|the|this) (?:whole )?(?:room|bedroom|studio))\b/.test(after)
    if (!total || /^\s*(?:per|each|for (?:a|the|my) (?:desk|bed|wardrobe|chair))\b/.test(after)) continue
    const amount = match[1] || match[2]
    if (!budgetCents(amount)) return 'Use a positive whole-euro budget without separators, for example “budget €750”.'
    amounts.add(amount)
  }
  if (amounts.size > 1) return 'Enter one total room budget in euros.'
  if (amounts.size) next.budget = [...amounts][0]
  return next.width === width && next.depth === depth && next.budget === budget ? null : next
}

export function measuredSize(room: RoomDraft, width: number, depth: number, draggedWall?: number) {
  if (draggedWall !== undefined) {
    const [w,d] = roomSize(room)
    return resizeWall(room, draggedWall, [d-depth, width-w, depth-d, w-width][draggedWall])
  }
  const next = resizeRoom(room, width, depth)
  // The door offset shown in Studio is relative to the start of its wall.
  for (const opening of next.openings) {
    const original = room.openings.find(o => o.id === opening.id)
    if (original?.kind === 'door') opening.offset_cm = original.offset_cm
  }
  return next
}
