import policy from './previewDistances.json'
import { clearanceFields, hasClearances } from '../pages/furnish/cataloguePreview'
import { itemDistances } from '../pages/plan/model/measurements'
import { blockedAreas, intersects, moveItem, overlapsBlockedArea, ownedRects, roomSize, wallRect, type Rect, type RoomDraft } from '../pages/plan/model/room'
import { roomIssues, type RoomIssue } from '../pages/plan/model/validation'

// Draft feedback only. The server independently verifies the exact plan.
export type Band = Rect & {
  kind: 'radiator'|'window'|'operation'
  distance: number
  side?: string
  sill?: number
}

function strip(item: Rect, rotation: number, distance: number): Rect {
  const {x_cm:x,y_cm:y,w_cm:w,d_cm:d} = item
  const [x_cm,y_cm,w_cm,d_cm] = [
    [x,y+d,w,distance], [x-distance,y,distance,d], [x,y-distance,w,distance], [x+w,y,distance,d],
  ][rotation/90%4]
  return {id:item.id,x_cm,y_cm,w_cm,d_cm}
}

export function spaceBands(room: RoomDraft): Band[] {
  const bands: Band[] = []
  const gap = policy.radiator_clearance_cm
  for (const r of room.obstacles) {
    if (r.kind !== 'radiator' || !gap) continue
    bands.push({id:r.id, kind:'radiator', distance:gap,
      x_cm:r.x_cm-gap, y_cm:r.y_cm-gap, w_cm:r.w_cm+gap*2, d_cm:r.d_cm+gap*2})
  }
  for (const o of room.openings) {
    if (o.kind !== 'window' || !policy.window_clearance_cm) continue
    const distance = policy.window_clearance_cm
    bands.push({...wallRect(room,o.wall,o.offset_cm,o.width_cm,distance),
      id:o.id, kind:'window', distance, sill:o.sill_height_cm})
  }
  for (const rect of ownedRects(room)) {
    const item = room.owned_items.find(i => i.id === rect.id)!
    if (!hasClearances(item)) continue
    clearanceFields.forEach((field, index) => {
      const distance = item[field]!
      if (!distance) return
      bands.push({...strip(rect,item.placement!.rotation + index*90,distance),
        kind:'operation', distance, side:field.split('_')[0]})
    })
  }
  return bands
}

export function accessEdge(room: RoomDraft, id: string) {
  const side = room.owned_item_info?.[id]?.access_sides?.[0] ?? 'front'
  return ['front','left','back','right'].indexOf(side)
}

export function spaceDescription(room: RoomDraft, id: string) {
  const own = spaceBands(room).filter(band => band.id === id)
  const band = own[0]
  if (band?.kind === 'radiator') return `Keep furniture at least ${band.distance} cm from this radiator.`
  if (band?.kind === 'window') return `Pieces taller than the ${band.sill} cm sill need ${band.distance} cm of space. Your keep-clear depth applies to all pieces.`
  if (band) return 'Keep clear for use · '+own.map(b => b.distance+' cm '+b.side).join(', ')
  const info = room.owned_item_info?.[id]
  if (info) {
    // Use the very same nearest-edge measurement as the drawing. Overlapping
    // pieces have no reliable gap, and a distance never certifies a route.
    const pose = room.owned_items.find(i => i.id === id)?.placement
    const edge = pose && ['Bottom','Left','Top','Right'][(pose.rotation/90 + accessEdge(room,id))%4]
    const gap = edge && !conflicts(room).some(problem => problem.ids.includes(id))
      ? itemDistances(room,id).find(d => d.side === edge)?.cm : undefined
    const detail = gap == null ? 'The blue edge marks the side you use.' :
      `Blue edge · ${gap} cm gap at the ${info.access_sides?.[0] ?? 'front'}.`
    return detail + ' Choosing a side reserves no extra floor space.'
  }
  if (room.keep_free_zones.some(z => z.id === id)) return 'This space stays clear of all furniture.'
  return ''
}

function outside(r: Rect, w: number, d: number) {
  return r.x_cm < 0 || r.y_cm < 0 || r.x_cm+r.w_cm > w || r.y_cm+r.d_cm > d
}

type Conflict = RoomIssue & { moving?: Rect; blocker?: Rect }

export function conflicts(room: RoomDraft, selected?: string): Conflict[] {
  const issues: Conflict[] = []
  const [w,d] = roomSize(room)
  const rects = ownedRects(room)
  const bands = spaceBands(room)
  const zones = blockedAreas(room)
  const bodies = selected ? rects.toSorted((a,b) => Number(b.id === selected)-Number(a.id === selected)) : rects
  for (const item of bodies) {
    const data = room.owned_items.find(i => i.id === item.id)!
    if (data.mode === 'replace') continue
    const hit = (blocker:Rect, message:string, moving=item) => {
      issues.push({message,ids:[item.id,blocker.id],moving,blocker})
    }
    const label = item.label
    if (outside(item,w,d)) issues.push({ids:[item.id], message:`${label} extends past a wall. Move it inside or use Undo.`})
    for (const band of bands) {
      if (band.id === item.id || !intersects(item,band)) continue
      if (band.kind === 'radiator') hit(band,`${label} is too close to the radiator (${band.distance} cm required).`)
      if (band.kind === 'window' && data.height_cm > band.sill!)
        hit(band,`${label} is taller than the sill. Keep ${band.distance} cm clear of the window.`)
      if (band.kind === 'operation') {
        const owner = rects.find(r => r.id === band.id)!
        hit(band,`${label} blocks the ${band.distance} cm needed at the ${band.side} of ${owner.label}.`)
      }
    }
    for (const other of rects) {
      if (other.id !== item.id && intersects(item,other))
        hit(other, label === other.label ? `Two pieces named ${label} overlap.` : `${label} overlaps ${other.label}.`)
    }
    for (const zone of zones) {
      // An explicit keep-free zone is unconditional, even below a sill.
      const reserved = room.keep_free_zones.some(z => z.id === zone.id)
      if (reserved && intersects(item,zone)) hit(zone,`${label} overlaps ${zone.label ?? 'a reserved area'}.`)
      else if (!reserved && room.openings.some(o => o.id === zone.id) && overlapsBlockedArea(room,item,zone))
        hit(zone,`${label} blocks the door swing.`)
    }
    for (const band of bands.filter(b => b.kind === 'operation' && b.id === item.id)) {
      const message = `${label} needs ${band.distance} cm clear at the ${band.side}.`
      if (outside(band,w,d)) issues.push({ids:[item.id],message:message+' Move it away from the wall.'})
      for (const other of bands) {
        if (other.kind === 'operation' || (other.kind === 'window' && data.height_cm <= other.sill!)) continue
        if (intersects(band,other)) hit(other,message,band)
      }
      for (const other of [...rects,...zones]) {
        if (other.id === item.id || !intersects(band,other)) continue
        if (room.keep_free_zones.some(z=>z.id === other.id) || !overlapsBlockedArea(room,band,other)) continue
        hit(other,message,band)
      }
    }
  }
  // Keep the shared validation (geometry, ceiling, openings) without showing
  // a second, less specific warning for a pair already identified above.
  return [...issues, ...roomIssues(room).filter(i =>
    !i.code || !issues.some(other => i.ids.every(id => other.ids.includes(id))))]
}

/** Suggest a direction only if the translated piece actually clears the
 * surrounding objects, including after a rotation or near a second wall. */
export function placementProblem(room: RoomDraft, selected?: string, locks: string[] = []) {
  const issues = conflicts(room,selected)
  const first = issues.find(i => selected && i.ids.includes(selected)) ?? issues[0]
  if (!first) return ''
  const { message } = first
  const reserve = room.keep_free_zones.find(z => z.id === selected && z.id === first.blocker?.id)
  const moving = reserve ?? first.moving
  const blocker = reserve ? first.moving : first.blocker
  if (!moving || !blocker || locks.includes(moving.id)) return message
  const body = reserve ?? ownedRects(room).find(r => r.id === moving.id)
  if (!body) return message
  const item = room.owned_items.find(i => i.id === body.id)
  const anchored = item && 'wall_anchored' in item && item.wall_anchored
  const offsets: [number,number,string][] = [
    [blocker.x_cm-moving.x_cm-moving.w_cm,0,'left'],
    [blocker.x_cm+blocker.w_cm-moving.x_cm,0,'right'],
    [0,blocker.y_cm-moving.y_cm-moving.d_cm,'up'],
    [0,blocker.y_cm+blocker.d_cm-moving.y_cm,'down'],
  ]
  for (const [x,y,direction] of offsets.sort(([x,y],[u,v]) => Math.abs(x+y)-Math.abs(u+v))) {
    if (anchored && (item.placement!.rotation%180 ? x : y)) continue
    const next = moveItem(room,body.id,body.x_cm+x,body.y_cm+y)
    if (!conflicts(next).some(i=>i.ids.includes(body.id)))
      return `${message} Try moving ${body.label || 'the reserved area'} ${Math.abs(x+y)} cm ${direction}.`
  }
  return message
}

/** Candidates for browsing and chat should avoid obstacles too. These
 * envelopes are never sent back as measured keep-free areas. */
export function spacingHints(room: RoomDraft, height: number, skip?: string): Rect[] {
  return spaceBands(room).filter(b => b.id !== skip && (b.kind !== 'window' || height > b.sill!))
    .map(b => ({...b,id:b.id+'_hint'}))
}
