import { describe, expect, it } from 'vitest'
import { createRoom } from './sample'
import { ownedRects, roomSize } from './room'
import type { RoomDraft } from './room'
import { conflictIds, DOOR_HEIGHT_CM, roomSlopes, roomSolids, WALL_CM, wallHeight, windowHead } from './scene3d'
import type { Solid } from './scene3d'

const room = createRoom(true)
const solids = roomSolids(room)
const wallPieces = (wall: number) => solids.filter(solid => solid.kind === 'wall' && solid.wall === wall)

/** Is the point (x, z) on a wall face covered by one of the wall's boxes? */
function covered(pieces: Solid[], along: (solid: Solid) => [number, number], t: number, z: number) {
  return pieces.some(solid => { const [a, b] = along(solid); return t > a && t < b && z > solid.z0 && z < solid.z1 })
}

describe('roomSolids', () => {
  it('shows every element of the 2D plan, and nothing else', () => {
    const ids = new Set(solids.filter(solid => !['floor', 'wall'].includes(solid.kind)).map(solid => solid.id))
    expect(ids).toEqual(new Set([
      ...room.openings.map(opening => opening.id),
      ...room.obstacles.map(item => item.id),
      ...room.keep_free_zones.map(zone => zone.id),
      ...room.owned_items.filter(item => item.placement).map(item => item.id),
    ]))
  })

  it('keeps each piece of furniture inside its 2D footprint and up to its height', () => {
    for (const rect of ownedRects(room)) {
      const parts = solids.filter(solid => solid.id === rect.id)
      const height = room.owned_items.find(item => item.id === rect.id)!.height_cm
      expect(Math.min(...parts.map(part => part.x0))).toBeCloseTo(rect.x_cm)
      expect(Math.max(...parts.map(part => part.x1))).toBeCloseTo(rect.x_cm + rect.w_cm)
      expect(Math.min(...parts.map(part => part.y0))).toBeCloseTo(rect.y_cm)
      expect(Math.max(...parts.map(part => part.y1))).toBeCloseTo(rect.y_cm + rect.d_cm)
      expect(Math.min(...parts.map(part => part.z0))).toBeGreaterThanOrEqual(0)
      expect(Math.max(...parts.map(part => part.z1))).toBeCloseTo(height)
    }
  })

  it('follows a rotation: a 90° bed swaps its footprint like the 2D plan', () => {
    const turned: RoomDraft = { ...room, owned_items: [{ ...room.owned_items[0], placement: { x_cm: 10, y_cm: 20, rotation: 90 } }] }
    const parts = roomSolids(turned).filter(solid => solid.kind === 'furniture')
    const item = turned.owned_items[0]
    expect(Math.max(...parts.map(part => part.x1)) - Math.min(...parts.map(part => part.x0))).toBeCloseTo(item.d_cm)
    expect(Math.max(...parts.map(part => part.y1)) - Math.min(...parts.map(part => part.y0))).toBeCloseTo(item.w_cm)
  })

  it('leaves a hole in the wall for each opening and keeps the inner measurements', () => {
    const [w, d] = roomSize(room)
    const window = room.openings.find(opening => opening.kind === 'window')!
    const door = room.openings.find(opening => opening.kind === 'door')!
    const top = wallPieces(0), bottom = wallPieces(2)
    const alongX = (solid: Solid): [number, number] => [solid.x0, solid.x1]
    const mid = window.offset_cm + window.width_cm / 2
    const glassHeight = (window.sill_height_cm + windowHead(room)) / 2
    expect(covered(top, alongX, mid, glassHeight)).toBe(false)
    expect(covered(top, alongX, mid, window.sill_height_cm / 2)).toBe(true)
    expect(covered(top, alongX, mid, windowHead(room) + 5)).toBe(true)
    // The bottom wall's offsets run right to left.
    const doorX = w - door.offset_cm - door.width_cm / 2
    expect(covered(bottom, alongX, doorX, DOOR_HEIGHT_CM / 2)).toBe(false)
    expect(covered(bottom, alongX, doorX, DOOR_HEIGHT_CM + 10)).toBe(true)
    expect(covered(bottom, alongX, doorX + door.width_cm, 100)).toBe(true)
    // Walls sit outside the outline, so the room inside is exactly w x d.
    for (const solid of solids.filter(solid => solid.kind === 'wall')) {
      const inside = solid.x0 < w && solid.x1 > 0 && solid.y0 < d && solid.y1 > 0
      expect(inside).toBe(false)
      expect(Math.max(solid.x1 - solid.x0, solid.y1 - solid.y0)).toBeGreaterThanOrEqual(WALL_CM)
    }
  })

  it('shows an inward door open at 90° within its own swing area, with a frame and a handle', () => {
    const door = room.openings.find(opening => opening.kind === 'door')!
    const pieces = solids.filter(solid => solid.kind === 'door' && solid.id === door.id)
    const depth = (solid: Solid) => solid.y1 - solid.y0
    const leaf = pieces.find(solid => Math.abs(depth(solid) - door.width_cm) < .01)!
    expect(leaf.y1).toBeCloseTo(roomSize(room)[1])
    expect(leaf.z1).toBe(DOOR_HEIGHT_CM)
    // The handle sits on both faces of the leaf, near its free edge, at handle height.
    const handle = pieces.find(solid => solid.z1 - solid.z0 === 3)!
    expect(handle.x0).toBeLessThan(leaf.x0)
    expect(handle.x1).toBeGreaterThan(leaf.x1)
    expect(handle.y0).toBeGreaterThan(leaf.y0)
    expect(handle.y0 - leaf.y0).toBeLessThan(20)
    expect(handle.z0).toBe(105)
    // The frame: two jambs and a head, 2 cm deep on the room side of the opening.
    const frame = pieces.filter(solid => solid !== leaf && solid !== handle)
    expect(frame).toHaveLength(3)
    for (const piece of frame) expect(depth(piece)).toBeCloseTo(2)
    expect(Math.max(...frame.map(piece => piece.z1))).toBeGreaterThan(DOOR_HEIGHT_CM)
  })

  it('keeps an outward door as a framed opening without a leaf', () => {
    const outward: RoomDraft = { ...room, openings: room.openings.map(opening => opening.kind === 'door' ? { ...opening, swing: 'outward' } : opening) }
    const door = outward.openings.find(opening => opening.kind === 'door')!
    expect(roomSolids(outward).filter(solid => solid.id === door.id)).toHaveLength(3)
  })

  it('marks only the pieces in conflict, and clears them once the draft is valid again', () => {
    expect(conflictIds(room)).toEqual(new Set())
    const bed = room.owned_items[0]
    const outside: RoomDraft = { ...room, owned_items: room.owned_items.map(item => item.id === bed.id ? { ...item, placement: { ...item.placement!, x_cm: 600, y_cm: 0 } } : item) }
    // Like a bed dragged out of the room: only the bed is in conflict, the selected door is not.
    const conflicts = conflictIds(outside)
    expect(conflicts).toEqual(new Set([bed.id]))
    expect(conflicts.has(bed.id)).toBe(true)
    expect(room.openings.every(opening => !conflicts.has(opening.id))).toBe(true)
    // A window's access area counts for the window itself.
    const window = room.openings.find(opening => opening.kind === 'window')!
    const blocked: RoomDraft = { ...room, owned_items: room.owned_items.map(item => item.id === bed.id ? { ...item, placement: { x_cm: window.offset_cm, y_cm: 0, rotation: 0 } } : item) }
    expect([...conflictIds(blocked)].every(id => !id.endsWith('_clearance'))).toBe(true)
  })

  it('lowers the knee wall of a sloped ceiling and adds the slope', () => {
    const sloped: RoomDraft = { ...room, sloped_zones: [{ id: 'slope_top', wall: 0, low_height_cm: 120, full_height_at_cm: 150 }] }
    expect(wallHeight(sloped, 0)).toBe(120)
    expect(Math.max(...roomSolids(sloped).filter(solid => solid.kind === 'wall' && solid.wall === 0).map(solid => solid.z1))).toBe(120)
    expect(roomSlopes(sloped)).toEqual([{ id: 'slope_top', wall: 0, low_cm: 120, full_at_cm: 150, ceiling_cm: room.ceiling_height_cm }])
  })
})
