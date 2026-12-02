import { describe, expect, it } from 'vitest'
import { createRoom } from '../../plan/model/sample'
import { moveItem } from '../../plan/model/room'
import { confirmedElements, solveAlignment } from './alignment'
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
