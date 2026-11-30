import { freePosition, newElementId, replaceOrAdd, roomSize, wallRect } from './room'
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
    if (obstacle.y_cm === 0) wall = 0
    else if (obstacle.x_cm + obstacle.w_cm === w) wall = 1
    else if (obstacle.y_cm + obstacle.d_cm === d) wall = 2
    else wall = 3
  }
  const horizontal = wall % 2 === 0
  const reserve = room.keep_free_zones.find(item => item.id === `${selection.id}_clearance`)
  const offset = opening?.offset_cm ?? (obstacle ? [obstacle.x_cm, obstacle.y_cm, w - obstacle.x_cm - obstacle.w_cm, d - obstacle.y_cm - obstacle.d_cm][wall] : 0)
  const obstacleWidth = obstacle ? (horizontal ? obstacle.w_cm : obstacle.d_cm) : undefined
  const obstacleDepth = obstacle ? (horizontal ? obstacle.d_cm : obstacle.w_cm) : undefined
  const width = opening?.width_cm ?? owned?.w_cm ?? reserved?.w_cm ?? obstacleWidth ?? 80
  const defaultDepth = { door: 0, window: 30, radiator: 17, reserved: 50, furniture: 50 }[kind]
  const depth = reserve ? (horizontal ? reserve.d_cm : reserve.w_cm) : owned?.d_cm ?? reserved?.d_cm ?? obstacleDepth ?? defaultDepth
  const height = owned?.height_cm ?? obstacle?.height_cm ?? (kind === 'radiator' ? 60 : 75)
  const names = { door: 'Door', window: 'Window', radiator: 'Radiator', reserved: 'Reserved area', furniture: 'Custom piece' }
  const label = owned?.label ?? obstacle?.label ?? reserved?.label ?? names[kind]

  return { opening, owned, label, wall, offset, width, depth, height }
}

/** Build a candidate without mutating the saved room. The page validates on Add/Update. */
export function readPiece(room: RoomDraft, selection: ElementSelection, data: FormData): RoomDraft | string {
  const kind = selection.kind
  const owned = room.owned_items.find(item => item.id === selection.id)
  const reserved = room.keep_free_zones.find(item => item.id === selection.id)
  const number = (name: string) => Number(data.get(name))
  const next = structuredClone(room)
  const id = selection.id ?? newElementId(kind)
  const label = kind === 'door' || kind === 'window' ? kind : String(data.get('label') ?? '').trim()
  if (!label) return 'Enter a name.'
  const position = owned?.placement ?? reserved ?? ((kind === 'furniture' || kind === 'reserved') ? freePosition(room, number('width'), number('depth')) : null)
  if ((kind === 'furniture' || kind === 'reserved') && !position) return 'No free space for this piece. Try smaller measurements.'
  const rect = { id, label, x_cm: position?.x_cm ?? 0, y_cm: position?.y_cm ?? 0, w_cm: number('width'), d_cm: number('depth') }
  const selectedWall = number('wall')
  const offset = pieceDetails(room, selection).offset
  if (kind === 'door') {
    next.openings = replaceOrAdd(next.openings, { id, kind, wall: selectedWall, offset_cm: offset, width_cm: number('width'), hinge: data.get('hinge') as 'start' | 'end', swing: data.get('swing') as 'inward' | 'outward' })
  } else if (kind === 'window') {
    next.openings = replaceOrAdd(next.openings, { id, kind, wall: selectedWall, offset_cm: offset, width_cm: number('width'), sill_height_cm: number('sill') })
    next.keep_free_zones = replaceOrAdd(next.keep_free_zones, { ...wallRect(room, selectedWall, offset, number('width'), number('depth')), id: `${id}_clearance`, label: 'Window access' })
  } else if (kind === 'radiator') {
    next.obstacles = replaceOrAdd(next.obstacles, { ...wallRect(room, selectedWall, offset, number('width'), number('depth')), id, label, kind, height_cm: number('height') })
  } else if (kind === 'reserved') {
    next.keep_free_zones = replaceOrAdd(next.keep_free_zones, rect)
  } else {
    next.owned_items = replaceOrAdd(next.owned_items, { id, label, w_cm: rect.w_cm, d_cm: rect.d_cm, height_cm: number('height'), mode: 'fixed', front_clearance_cm: owned?.front_clearance_cm ?? 0, placement: { x_cm: rect.x_cm, y_cm: rect.y_cm, rotation: owned?.placement?.rotation ?? 0 } })
  }
  return next
}
