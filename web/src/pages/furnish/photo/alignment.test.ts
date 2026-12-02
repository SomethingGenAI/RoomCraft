import { describe, expect, it } from 'vitest'
import { createRoom } from '../../plan/model/sample'
import { moveItem } from '../../plan/model/room'
import type { RoomDraft } from '../../plan/model/room'
import { standGap } from './camera'
import { confirmedElements, DOORWAY_CM, solveAlignment, standArea } from './alignment'
import { references } from './references'
import { sampleAlignment, SAMPLE_IMAGE } from './sampleAlignment'

const sample = (photo: string) => ({ marks: sampleAlignment[photo], source: 'sample' as const, ...SAMPLE_IMAGE })

describe('sample photo alignment', () => {
  it('maps every sample mark to a reference in the sample room', () => {
    const ids = new Set(references(createRoom(true)).map(reference => reference.id))
    for (const marks of Object.values(sampleAlignment)) for (const id of Object.keys(marks)) expect(ids).toContain(id)
  })

  it.each(['window', 'entry', 'bed', 'desk'])('aligns the %s photo well with the sample room', photo => {
    const result = solveAlignment(createRoom(true), sample(photo))!
    expect(result.quality).toBe('good')
    expect(result.solution.median).toBeLessThan(3)
  })

  it.each(['window', 'entry'])('explains a dresser the plan places wrongly in the %s photo', photo => {
    const room = createRoom(true)
    const before = solveAlignment(room, sample(photo))!
    expect(before.hints.filter(hint => hint.element === 'sample_dresser')).toHaveLength(0)
    // The plan now claims the dresser is 50 cm closer to the bottom wall than in the photos.
    const moved = moveItem(room, 'sample_dresser', 0, 229)
    const after = solveAlignment(moved, sample(photo))!
    const hint = after.hints.find(hint => hint.element === 'sample_dresser')!
    expect(hint.text).toMatch(/dresser looks about \d+ cm closer to the top wall/)
    expect(hint.cm).toBeGreaterThanOrEqual(30)
    expect(hint.cm).toBeLessThanOrEqual(70)
    // The camera keeps following the rest of the room and no other element is blamed.
    const shift = Math.hypot(...after.camera.centre.map((v, i) => v - before.camera.centre[i]))
    expect(shift).toBeLessThan(15)
    expect(after.hints.map(hint => hint.element)).toEqual(['sample_dresser'])
  })

  it('ignores marks whose furniture was removed and refuses too few marks', () => {
    const room = createRoom(true)
    const marks = Object.fromEntries(Object.entries(sampleAlignment.bed).slice(0, 3))
    expect(solveAlignment(room, { ...sample('bed'), marks })).toBeNull()
    const withoutBed = { ...room, owned_items: room.owned_items.filter(item => item.id !== 'sample_bed') }
    const result = solveAlignment(withoutBed, sample('bed'))!
    expect(result.used.every(entry => !entry.reference.id.includes('sample_bed'))).toBe(true)
  })

  it.each(['window', 'entry', 'bed', 'desk'])('never lets the unmarked plan chair hide new furniture in the %s photo', photo => {
    const confirmed = confirmedElements(solveAlignment(createRoom(true), sample(photo)))
    expect(confirmed.size).toBeGreaterThan(0)
    expect(confirmed).not.toContain('sample_chair')
  })

  it('stops treating furniture as confirmed once the photo disputes its place', () => {
    const room = createRoom(true)
    expect(confirmedElements(solveAlignment(room, sample('entry')))).toContain('sample_dresser')
    const moved = moveItem(room, 'sample_dresser', 0, 229)
    const confirmed = confirmedElements(solveAlignment(moved, sample('entry')))
    expect(confirmed).not.toContain('sample_dresser')
    expect(confirmed).toContain('sample_wardrobe')
  })
})

/**
 * An empty 4.27 x 3.43 m room photographed from the door and from the window (user test, 2 Dec).
 * Only far-wall points can be marked: the photos cannot tell a wide lens close by from a narrow
 * one far away, and the camera used to end up 81 cm into the hallway and behind the window wall.
 * Plan entered from the user's measurements; window, door, pillar, radiator and the 258 cm
 * ceiling estimated from the photos. Marks read from 5x crops of the photos (1024 x 1365 px).
 */
const emptyRoom: RoomDraft = {
  schema_version: '1.0', id: 'my_room', revision: 1, name: 'My room', ceiling_height_cm: 258,
  outline: [{ x_cm: 0, y_cm: 0 }, { x_cm: 343, y_cm: 0 }, { x_cm: 343, y_cm: 427 }, { x_cm: 0, y_cm: 427 }],
  openings: [
    { id: 'door', kind: 'door', wall: 2, offset_cm: 127, width_cm: 80, hinge: 'start', swing: 'inward' },
    { id: 'window', kind: 'window', wall: 0, offset_cm: 11, width_cm: 130, sill_height_cm: 90 },
  ],
  obstacles: [
    { id: 'radiator', kind: 'radiator', label: 'Radiator', x_cm: 21, y_cm: 0, w_cm: 121, d_cm: 10, height_cm: 69 },
    { id: 'pillar', kind: 'radiator', label: 'Pillar', x_cm: 0, y_cm: 406, w_cm: 66, d_cm: 21, height_cm: 258 },
  ],
  keep_free_zones: [], sloped_zones: [], owned_items: [],
}
const emptyMarks: Record<string, Record<string, [number, number]>> = {
  window: { 'room:floor:0': [370, 710], 'room:floor:1': [766, 707], 'room:ceiling:0': [325, 393], 'room:ceiling:1': [787, 358], 'obstacle:radiator:top:3': [377, 636], 'obstacle:radiator:top:2': [519, 634] },
  door: { 'room:floor:2': [262, 897], 'room:ceiling:2': [252, 502], 'opening:door:start': [455, 897], 'opening:door:end': [576, 894], 'obstacle:pillar:top:1': [693, 492], 'obstacle:pillar:top:0': [798, 492] },
}
const empty = (photo: string) => ({
  marks: Object.fromEntries(Object.entries(emptyMarks[photo]).map(([id, [u, v]]) => [id, { u, v }])), source: 'user' as const, width: 1024, height: 1365,
})

describe('photos whose marks are all far away', () => {
  it('lets the camera stand in the room or just outside a door, nowhere else', () => {
    const stand = standArea(emptyRoom)
    expect(standGap(stand, 170, 200)).toEqual([0, 0])
    expect(standGap(stand, 170, 427 + DOORWAY_CM)).toEqual([0, 0]) // in the doorway
    expect(standGap(stand, 170, 427 + DOORWAY_CM + 20)).toEqual([0, 20]) // in the hallway
    expect(standGap(stand, 300, 450)).toEqual([0, 23]) // behind the wall beside the door
    expect(standGap(stand, 170, -15)).toEqual([0, 15]) // behind the window wall
  })

  it.each(['window', 'door'])('keeps the %s-view camera where the photographer can have stood', photo => {
    const result = solveAlignment(emptyRoom, empty(photo))!
    expect(result.quality).toBe('good')
    const [x, y, z] = result.camera.centre, [gx, gy] = standGap(standArea(emptyRoom), x, y)
    expect(Math.hypot(gx, gy)).toBeLessThan(2)
    expect(z).toBeGreaterThan(100)
    expect(z).toBeLessThan(200)
  })

  it('says when the marks cannot pin down the lens, and not for the sample photos', () => {
    for (const photo of ['window', 'door']) expect(solveAlignment(emptyRoom, empty(photo))!.farOnly).toBe(true)
    for (const photo of ['window', 'entry', 'bed', 'desk']) expect(solveAlignment(createRoom(true), sample(photo))!.farOnly).toBe(false)
  })
})
