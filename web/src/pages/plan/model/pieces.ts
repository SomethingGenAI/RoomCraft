import { freePosition, newElementId, radiatorWall, replaceOrAdd, roomSize, wallRect } from './room'
import type { RoomDraft } from './room'
import type { ElementSelection } from './elements'

/** Resolve measurements once for the form and its draft reader. */
export function pieceDetails(room: RoomDraft, selection: ElementSelection) {
  const kind = selection.kind
  const opening = room.openings.find(item => item.id === selection.id)
  const obstacle = room.obstacles.find(item => item.id === selection.id)
  const owned = room.owned_items.find(item => item.id === selection.id)
  const reserved = room.keep_free_zones.find(item => item.id === selection.id)
  const [w, d] = roomSize(room)
  let wall = opening?.wall ?? 0
  if (obstacle) {
    wall = radiatorWall(room, obstacle.id)
  }
  const horizontal = wall % 2 === 0
  const reserve = room.keep_free_zones.find(item => item.id === `${selection.id}_clearance`)
  const offset = opening?.offset_cm ?? (obstacle ? [obstacle.x_cm, obstacle.y_cm, w - obstacle.x_cm - obstacle.w_cm, d - obstacle.y_cm - obstacle.d_cm][wall] : 0)
  const obstacleWidth = obstacle ? (horizontal ? obstacle.w_cm : obstacle.d_cm) : undefined
  const obstacleDepth = obstacle ? (horizontal ? obstacle.d_cm : obstacle.w_cm) : undefined
  const width = opening?.width_cm ?? owned?.w_cm ?? reserved?.w_cm ?? obstacleWidth ?? 80
  const defaultDepth = { door: 0, window: 10, radiator: 17, reserved: 50, furniture: 50 }[kind]
  const depth = opening?.kind === 'window' && room.window_clearance_depths?.[opening.id] != null ? room.window_clearance_depths[opening.id] : reserve ? (horizontal ? reserve.d_cm : reserve.w_cm) : owned?.d_cm ?? reserved?.d_cm ?? obstacleDepth ?? defaultDepth
  const height = owned?.height_cm ?? obstacle?.height_cm ?? (kind === 'radiator' ? 60 : 75)
  const names = { door: 'Door', window: 'Window', radiator: 'Radiator', reserved: 'Reserved area', furniture: 'Custom piece' }
  const label = owned?.label ?? obstacle?.label ?? reserved?.label ?? names[kind]
  const x = owned?.placement?.x_cm ?? reserved?.x_cm ?? 0
  const y = owned?.placement?.y_cm ?? reserved?.y_cm ?? 0
  const rotated = (owned?.placement?.rotation ?? 0) % 180 !== 0

  return {
    opening, owned, label, wall, offset, width, depth, height, x, y,
    right: w - x - (rotated ? depth : width),
    bottom: d - y - (rotated ? width : depth),
  }
}

/** Read whole-centimetre inputs without mutating the current draft. */
export function readPiece(room: RoomDraft, selection: ElementSelection, data: FormData, changedField?: string): RoomDraft | string {
  const kind = selection.kind
  const owned = room.owned_items.find(item => item.id === selection.id)
  const reserved = room.keep_free_zones.find(item => item.id === selection.id)
  const number = (name: string) => Number(data.get(name))
  const measurements = ['width', ...(kind !== 'door' ? ['depth'] : []), ...(kind === 'furniture' || kind === 'radiator' ? ['height'] : [])]
  if (!measurements.every(name => Number.isSafeInteger(number(name)) && number(name) >= (kind === 'window' && name === 'depth' ? 0 : 1) && number(name) <= 850)) return 'Use whole centimetres between 1 and 850; window keep-clear depth may be zero.'
  const next = structuredClone(room)
  const id = selection.id ?? newElementId(kind)
  const label = kind === 'door' || kind === 'window' ? kind : String(data.get('label') ?? '').trim()
  if (!label) return 'Enter a name.'
  const position = owned?.placement ?? reserved ?? ((kind === 'furniture' || kind === 'reserved') ? freePosition(room, number('width'), number('depth')) : null)
  if ((kind === 'furniture' || kind === 'reserved') && !position) return 'No free space for this piece. Try smaller measurements.'
  const rect = { id, label, x_cm: position?.x_cm ?? 0, y_cm: position?.y_cm ?? 0, w_cm: number('width'), d_cm: number('depth') }
  if (data.has('x') && data.has('y')) {
    if (!['x', 'y'].every(name => (name === 'x' && changedField === 'right') || (name === 'y' && changedField === 'bottom') || (Number.isSafeInteger(number(name)) && number(name) >= 0))) return 'Use whole centimetres for position.'
    rect.x_cm = number('x'); rect.y_cm = number('y')
  }
  // Only the edited distance moves the piece; the opposite distance is derived.
  if (changedField === 'right' || changedField === 'bottom') {
    if (!Number.isSafeInteger(number(changedField))) return 'Use whole centimetres for position.'
    const [width, depth] = roomSize(room)
    const rotated = (owned?.placement?.rotation ?? 0) % 180 !== 0
    if (changedField === 'right') rect.x_cm = width - (rotated ? rect.d_cm : rect.w_cm) - number('right')
    else rect.y_cm = depth - (rotated ? rect.w_cm : rect.d_cm) - number('bottom')
  }
  const details = pieceDetails(room, selection)
  const selectedWall = data.has('wall') ? number('wall') : details.wall
  const offset = data.has('offset') ? number('offset') : details.offset
  if (!Number.isSafeInteger(offset) || offset < 0) return 'Enter a positive wall offset or zero.'
  if (kind === 'door') {
    next.openings = replaceOrAdd(next.openings, { id, kind, wall: selectedWall, offset_cm: offset, width_cm: number('width'), hinge: data.get('hinge') as 'start' | 'end', swing: data.get('swing') as 'inward' | 'outward' })
  } else if (kind === 'window') {
    next.openings = replaceOrAdd(next.openings, { id, kind, wall: selectedWall, offset_cm: offset, width_cm: number('width'), sill_height_cm: number('sill') })
    next.window_clearance_depths = { ...next.window_clearance_depths, [id]: number('depth') }
    next.keep_free_zones = next.keep_free_zones.filter(zone => zone.id !== `${id}_clearance`)
    if (number('depth') > 0) next.keep_free_zones.push({ ...wallRect(room, selectedWall, offset, number('width'), number('depth')), id: `${id}_clearance`, label: 'Window access' })
  } else if (kind === 'radiator') {
    next.obstacles = replaceOrAdd(next.obstacles, { ...wallRect(room, selectedWall, offset, number('width'), number('depth')), id, label, kind, height_cm: number('height') })
    next.radiator_walls = { ...next.radiator_walls, [id]: selectedWall }
  } else if (kind === 'reserved') {
    next.keep_free_zones = replaceOrAdd(next.keep_free_zones, rect)
  } else {
    next.owned_items = replaceOrAdd(next.owned_items, { ...owned, id, label, w_cm: rect.w_cm, d_cm: rect.d_cm, height_cm: number('height'), mode: owned?.mode ?? 'fixed', front_clearance_cm: owned?.front_clearance_cm ?? 0, placement: { x_cm: rect.x_cm, y_cm: rect.y_cm, rotation: owned?.placement?.rotation ?? 0 } })
    const shape = data.get('shape')
    if (shape === 'rectangle' || shape === 'rounded' || shape === 'oval') next.piece_shapes = { ...next.piece_shapes, [id]: shape }
  }
  return next
}
