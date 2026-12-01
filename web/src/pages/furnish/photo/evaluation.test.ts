/// <reference types="node" />
/**
 * Goal G3 on the dev set (the four sample photos), using the product's own camera code.
 *
 * - Shipped: the sample marks (round 1) solve each camera; round 2, clicked by a second person,
 *   measures the result. Plan = reconstructed sample room.
 * - Leave one photo out: the plan is reconstructed WITHOUT the photo being tested
 *   (eval/photo-alignment/results/reconstruction-without-*.json); the camera comes from 6 of its
 *   round-1 marks, like a user aligning a photo; every other round-2 point measures it.
 * - Leave one photo out with all of its round-1 marks, to separate plan error from too few marks.
 *
 * Set EVAL_OUT to a file path to write the table. Thresholds are the agreed G3 targets; this is
 * development data, so passing here is not evidence of generalisation (see the README).
 */
import { readFileSync, writeFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { describe, expect, it } from 'vitest'
import { createRoom } from '../../plan/model/sample'
import type { RoomDraft } from '../../plan/model/room'
import { pixelToPlane, project } from './camera'
import { solveAlignment } from './alignment'
import type { Alignment, Marks } from './alignment'
import { references } from './references'

// Tests run from web/; the evaluation data lives in the repository's eval/ folder.
const ROOT = resolve(process.cwd(), '../eval/photo-alignment')
const read = (path: string) => JSON.parse(readFileSync(resolve(ROOT, path), 'utf8'))
const PHOTOS = ['window', 'entry', 'bed', 'desk'] as const
const W = 623, H = 830, DIAGONAL = Math.hypot(W, H)
type Clicks = Record<string, { u: number; v: number }>
const rounds: Array<Record<string, { points: Clicks }>> = [read('clicks/round1.json').photos, read('clicks/round2.json').photos]

/** Sketch-coordinate click names (the click page) to the product's reference ids. */
const SKETCH: Record<string, [number, number]> = { bed: [196, 291], nightstand: [154, 453], wardrobe: [0, 420], dresser: [0, 316], desk: [281, 38] }
function referenceId(name: string): string {
  const p = name.split('_')
  const corner = (xmax: boolean, ymax: boolean) => [[0, 3], [1, 2]][xmax ? 1 : 0][ymax ? 1 : 0]
  if (p[0] === 'floor' || p[0] === 'ceiling') return `room:${p[0]}:${corner(p[1] !== '0', p[2] !== '0')}`
  if (p[0] === 'door') return `opening:sample_door:${p[2] === '152' ? 'start' : 'end'}`
  if (p[0] === 'radiator') return `obstacle:sample_radiator:top:${p[2] === '186' ? 3 : 2}`
  const [sx, sy] = SKETCH[p[0]]
  return `item:sample_${p[0]}:${p[1]}:${corner(Number(p[2]) !== sx, Number(p[3]) !== sy)}`
}
const asMarks = (clicks: Clicks): Marks => Object.fromEntries(Object.entries(clicks).map(([name, mark]) => [referenceId(name), mark]))

/** The sample room with the numbers of one reconstruction. */
function reconstructedRoom(file: string): RoomDraft {
  const plan = read(`results/${file}`).plan
  const room = createRoom(true)
  room.outline = [{ x_cm: 0, y_cm: 0 }, { x_cm: plan.room_w, y_cm: 0 }, { x_cm: plan.room_w, y_cm: plan.room_d }, { x_cm: 0, y_cm: plan.room_d }]
  room.ceiling_height_cm = plan.ceiling_height_cm
  const door = room.openings.find(o => o.id === 'sample_door')!
  door.width_cm = plan.door.width
  door.offset_cm = plan.room_w - plan.door.x0 - plan.door.width
  Object.assign(room.obstacles[0], { x_cm: plan.radiator.x0, w_cm: plan.radiator.x1 - plan.radiator.x0, d_cm: plan.radiator.depth, height_cm: plan.radiator.height })
  for (const [key, item] of Object.entries(plan.items) as Array<[string, { x: number; y: number; w: number; d: number; h: number }]>) {
    const owned = room.owned_items.find(o => o.id === `sample_${key}`)!
    Object.assign(owned, { w_cm: item.w, d_cm: item.d, height_cm: item.h, placement: { x_cm: item.x, y_cm: item.y, rotation: 0 } })
  }
  return room
}

/** Six marks spread across the photo (farthest-point order), at least four on the floor. */
function userLikeSubset(marks: Marks, room: RoomDraft): Marks {
  const floor = new Set(references(room).filter(r => r.floor).map(r => r.id))
  const ids = Object.keys(marks).sort()
  const chosen: string[] = []
  const gap = (x: string) => chosen.length ? Math.min(...chosen.map(c => Math.hypot(marks[c].u - marks[x].u, marks[c].v - marks[x].v))) : marks[x].v
  const pick = (pool: string[]) => chosen.push(pool.reduce((best, id) => gap(id) > gap(best) ? id : best))
  while (chosen.filter(id => floor.has(id)).length < 4) {
    const pool = ids.filter(id => floor.has(id) && !chosen.includes(id))
    if (!pool.length) break
    pick(pool)
  }
  while (chosen.length < 6) pick(ids.filter(id => !chosen.includes(id)))
  return Object.fromEntries(chosen.map(id => [id, marks[id]]))
}

type Row = { photo: string; method: string; points: number; median_px: number; max_px: number; median_pct: number; max_pct: number; floor_points: number; floor_median_cm: number | null; floor_max_cm: number | null }
function measure(photo: string, method: string, room: RoomDraft, alignment: Alignment, exclude: Set<string> = new Set()): Row {
  const result = solveAlignment(room, alignment)!
  const byId = new Map(references(room).map(r => [r.id, r]))
  const px: number[] = [], cm: number[] = []
  for (const [id, mark] of Object.entries(asMarks(rounds[1][photo].points))) {
    const reference = byId.get(id)
    if (!reference || exclude.has(id)) continue
    const q = project(result.camera, reference.world)
    px.push(q ? Math.hypot(q.u - mark.u, q.v - mark.v) : Infinity)
    if (reference.floor) {
      const at = pixelToPlane(result.camera, mark.u, mark.v)
      cm.push(at ? Math.hypot(at.x - reference.world[0], at.y - reference.world[1]) : Infinity)
    }
  }
  return summarise(photo, method, px, cm)
}
function summarise(photo: string, method: string, px: number[], cm: number[]): Row {
  const median = (v: number[]) => [...v].sort((a, b) => a - b)[Math.floor(v.length / 2)]
  const r = (v: number) => Math.round(v * 10) / 10
  return {
    photo, method, points: px.length, median_px: r(median(px)), max_px: r(Math.max(...px)),
    median_pct: r(100 * median(px) / DIAGONAL), max_pct: r(100 * Math.max(...px) / DIAGONAL),
    floor_points: cm.length, floor_median_cm: cm.length ? r(median(cm)) : null, floor_max_cm: cm.length ? r(Math.max(...cm)) : null,
  }
}

const rows: Row[] = []

describe('G3 on the dev set', () => {
  it.each(PHOTOS)('shipped sample alignment of the %s photo meets G3 against round 2', photo => {
    const row = measure(photo, 'shipped (round-1 marks, full reconstruction)', reconstructedRoom('reconstruction-all.json'),
      { marks: asMarks(rounds[0][photo].points), source: 'sample', width: W, height: H })
    rows.push(row)
    expect(row.median_pct).toBeLessThanOrEqual(1)
    expect(row.max_pct).toBeLessThanOrEqual(2)
  })

  it.each(PHOTOS)('a 6-point alignment of the %s photo against a plan built without it', photo => {
    const room = reconstructedRoom(`reconstruction-without-${photo}.json`)
    const subset = userLikeSubset(asMarks(rounds[0][photo].points), room)
    rows.push(measure(photo, 'leave-one-photo-out, 6 marks', room, { marks: subset, source: 'user', width: W, height: H }, new Set(Object.keys(subset))))
  })

  it.each(PHOTOS)('all round-1 marks of the %s photo against a plan built without it', photo => {
    const room = reconstructedRoom(`reconstruction-without-${photo}.json`)
    rows.push(measure(photo, 'leave-one-photo-out, all marks', room, { marks: asMarks(rounds[0][photo].points), source: 'user', width: W, height: H }))
  })

  it('writes the table when asked', () => {
    if (process.env.EVAL_OUT) writeFileSync(process.env.EVAL_OUT, JSON.stringify(rows, null, 1) + '\n')
    expect(rows).toHaveLength(12)
  })
})
