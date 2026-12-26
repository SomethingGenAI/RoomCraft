import type { CatalogueProductView as Product } from '../../../schema/ts/roomcraft'
import { addFurniture, type FurniturePreset } from '../pages/plan/model/furniture'
import { conflicts, spacingHints } from './space'
import { furnishIssue } from '../pages/furnish/draftRules'
import type { CataloguePiece } from '../pages/furnish/cataloguePreview'
import { blockedAreas, moveItem, overlapsBlockedArea, ownedRects, rotateItem, roomSize, wallRect, type RoomDraft } from '../pages/plan/model/room'

/** Only handle complete, unambiguous commands here. Compound wishes go through intake. */
export function simpleEdit(text: string, products: Product[] = []) {
  const clean = text.trim().toLowerCase().replace(/^(?:(?:can|could) you )?(?:please )?/, '').replace(/[.!?]$/, '')
  const move = /^move (?:my |the )?(bed|desk|chair|wardrobe|shelf) (?:to (?:the )?)?(left|right)(?: wall| side(?: of the room)?)?$/.exec(clean)
  if (move) return { category: move[1], action: move[2] as 'left' | 'right' }
  const cheaper = /^(?:find|show|get)(?: me)? a cheaper (bed|desk|chair|wardrobe|shelf)$/.exec(clean)
  if (cheaper) return { category: cheaper[1], action: 'cheaper' as const }
  const match = /^(?:(add) (?:a |an |one |another )?|(?:remove|delete) (?:my |the )?)([a-z ]+)$/.exec(clean)
  if (!match) return null
  const name = match[2].replaceAll(' ', '_')
  const category = name === 'lamp' ? 'floor_lamp' : name
  if (!products.some(p => p.facts.category === category)) return null
  return {category, action: match[1] === 'add' ? 'add' as const : 'remove' as const}
}

/** When re-planning, the solver protects explicit picks as well as requested
 * categories. Only the latter prevent a user from withdrawing their own pick.
 * The server still checks every must-have on the resulting selection. */
export function requiredPick(manuallyAdded: boolean | undefined, category: string | undefined, requirements?: string[]) {
  if (!manuallyAdded || !requirements || !category) return true
  const wish = category === 'shelf' ? 'shelving' : category === 'floor_lamp' ? 'lighting' : category
  return requirements.includes(wish)
}

// Frame outside dimensions differ from the sleeping surface. Do not infer the
// latter from the former or recommend an unknown size as an equivalent bed.
function mattress(product: Product) {
  return product.title.match(/\b(\d{2,3})\s*[x×]\s*(\d{3})\s*cm\b/i)?.slice(1).join('x')
}

export function sameSize(current: Product, other: Product) {
  return current.facts.category !== 'bed' ||
    (!!mattress(current) && mattress(current) === mattress(other))
}

export function lowerPrice(current: Product, products: Product[]) {
  return products.filter(p => p.facts.category === current.facts.category &&
    p.facts.merchandise_cents < current.facts.merchandise_cents &&
    sameSize(current, p))
    .sort((a,b) => a.facts.merchandise_cents - b.facts.merchandise_cents)[0]
}

/** A larger frame can grow away from a wall. Do not shift any neighbours. */
export function replacement(scene: RoomDraft, target: CataloguePiece, product: Product) {
  const pose = target.placement
  const before = ownedRects(scene).find(item => item.id === target.id)
  if (!pose || !before) return
  const [width, depth] = roomSize(scene)
  const { width_cm, depth_cm, product_id } = product.facts
  const [w, d] = pose.rotation % 180 ? [depth_cm, width_cm] : [width_cm, depth_cm]
  if (w > width || d > depth) return
  const x = pose.x_cm + before.w_cm === width ? width - w : Math.min(pose.x_cm, width - w)
  const y = pose.y_cm + before.d_cm === depth ? depth - d : Math.min(pose.y_cm, depth - d)
  return { ...target, product_id, manuallyAdded: true as const, placement: { ...pose, x_cm: x, y_cm: y } }
}

/** Keep all other poses. Try a headboard at the requested wall, then the
 * original orientation. Local candidates still require a server check. */
export function atWall(scene: RoomDraft, id: string, side: 'left'|'right', pins: string[]) {
  const item = scene.owned_items.find(i => i.id === id)
  if (!item?.placement || pins.includes(id)) return null
  const [width, depth] = roomSize(scene)
  const pose = item.placement
  const centre = pose.y_cm + (pose.rotation % 180 ? item.w_cm : item.d_cm) / 2
  for (const rotation of new Set([side === 'left' ? 270 as const : 90 as const, pose.rotation])) {
    const w = rotation % 180 ? item.d_cm : item.w_cm
    const d = rotation % 180 ? item.w_cm : item.d_cm
    if (w > width || d > depth) continue
    const x = side === 'left' ? 0 : width-w
    const neighbours = ownedRects(scene).filter(r => r.id !== id && r.x_cm < x+w && r.x_cm+r.w_cm > x)
    const distance = (y:number) => {
      const roomToMove = neighbours.every(r => y+d+30 <= r.y_cm || y >= r.y_cm+r.d_cm+30)
      return Math.abs(y + d/2 - centre) + (roomToMove ? 0 : 35)
    }
    const offsets = Array.from({length:depth-d+1}, (_,i) => i).sort((a,b) => distance(a)-distance(b))
    for (const y of offsets) {
      const draft = moveItem(scene,id,x,y)
      draft.owned_items.find(i => i.id === id)!.placement!.rotation = rotation
      if (!furnishIssue(scene,draft,pins) && !conflicts(draft).length) return draft
    }
  }
  return null
}

/** A starting point for Browse and Next wall. Current anchored products need
 * their backs flush against the wall. The backend still checks every pose. */
export function backToWall(room: RoomDraft, product: Product, skipId?: string, walls = [0,1,2,3]) {
  const [width, depth] = roomSize(room)
  const { width_cm: w, depth_cm: d, height_cm: h, category } = product.facts
  const occupied = [...blockedAreas(room), ...spacingHints(room,h,skipId), ...ownedRects(room).filter(item => item.id !== skipId)]
  const positions = [0, 90, 180, 270] as const
  let best: CataloguePiece['placement']
  let score = Infinity
  for (const wall of walls) {
    const length = wall % 2 ? depth : width
    const across = wall % 2 ? width : depth
    if (across < d || length < w) continue
    const openings = room.openings.filter(o => o.wall === wall)
    const light = openings.find(o => category === 'desk' && o.kind === 'window' && h <= o.sill_height_cm)
    for (let offset=0; offset<=length-w; offset++) {
      if (openings.some(o => (o !== light || product.planning_snapshot?.wall_anchoring) &&
          o.offset_cm < offset+w && o.offset_cm+o.width_cm > offset)) continue
      const rect = wallRect(room,wall,offset,w,d)
      if (occupied.some(o => overlapsBlockedArea(room,rect,o))) continue
      // Prefer daylight for desks and usable space in front of a purchase.
      // A tight spot still wins over no spot when space is scarce.
      const front = wallRect(room,wall,offset,w,d+45)
      const tight = across < d+45 || occupied.some(o => overlapsBlockedArea(room,front,o))
      const target = light ? light.offset_cm + light.width_cm/2 : length/2
      const cost = Math.abs(offset+w/2-target)/length + (tight ? 3 : 0) - (light ? 1 : 0)
      if (cost < score) {
        score = cost
        best = { x_cm: rect.x_cm, y_cm: rect.y_cm, rotation: positions[wall] }
      }
    }
  }
  return best
}

// Use the v2 window depth as an initial placement hint only. These extra
// rectangles never become measured obstacles or override the server policy.
export function insertPiece(room: RoomDraft, preset: FurniturePreset, prefix='') {
  const hints = spacingHints(room,preset.height)
  const draft = {...room, keep_free_zones:[...room.keep_free_zones,...hints]}
  const added = addFurniture(draft,preset,undefined,prefix)
  return {...added, room:{...added.room,keep_free_zones:room.keep_free_zones}}
}

/** A turn against a wall should slide just far enough to stay inside the room. */
export function turnInside(room: RoomDraft, id: string, direction: 1|-1) {
  const rotated = rotateItem(room,id,direction)
  const rect = ownedRects(rotated).find(r=>r.id===id)
  if (!rect) return rotated
  const [width,depth] = roomSize(room)
  const x = Math.max(0, Math.min(rect.x_cm,width-rect.w_cm))
  const y = Math.max(0, Math.min(rect.y_cm,depth-rect.d_cm))
  return moveItem(rotated,id,x,y)
}
