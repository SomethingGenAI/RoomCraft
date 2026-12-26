import { addRoomElement, elementSizes, roomElementList, type ElementKind } from '../pages/plan/model/elements'
import { addFurniture, type FurniturePreset } from '../pages/plan/model/furniture'
import { pieceDetails } from '../pages/plan/model/pieces'
import { editableRects, MAX_ROOM_SIDE_CM, resizeHandles, resizeItem, roomSize, wallRect, type RoomDraft } from '../pages/plan/model/room'
import { measuredSize } from './brief'
import { insertPiece } from './edits'

export type Addition = ElementKind | FurniturePreset
export type Point = { x: number; y: number }

const clamp = (n: number, min: number, max: number) => Math.max(min, Math.min(n, max))

/** Position against the complete scene, but only save the measured item.
 * Purchases and a solver's movable poses must never become owned furniture. */
export function addToRoom(room: RoomDraft, scene: RoomDraft, tool: Addition, point?: Point) {
  const [w, d] = roomSize(room)
  if (typeof tool === 'string') {
    const defaults = { door: {x:w*.75,y:d}, window: resizeHandles(room)[0], radiator: {x:w,y:d*.5}, reserved: {x:w/2,y:d/2} }
    const at = point ?? defaults[tool]
    const {width,depth} = elementSizes.reserved
    return addRoomElement(room, tool, tool === 'reserved'
      ? { x: clamp(at.x,width/2,w-width/2), y: clamp(at.y,depth/2,d-depth/2) } : at)
  }
  const source = { ...scene, owned_item_info: room.owned_item_info, piece_shapes: room.piece_shapes }
  const added = point ? addFurniture(source, tool, {
    x: clamp(point.x, tool.width/2, w-tool.width/2),
    y: clamp(point.y, tool.depth/2, d-tool.depth/2),
  }) : insertPiece(source,tool)
  const { id } = added
  const item = added.room.owned_items.at(-1)!
  const next: RoomDraft = {
    ...room,
    owned_items: [...room.owned_items, item],
    owned_item_info: added.room.owned_item_info,
    piece_shapes: added.room.piece_shapes,
  }
  return { room: next, id }
}

export type Handle = Point & (
  | { kind: 'wall'; wall: number }
  | { kind: 'corner'; id: string; corner: number }
  | { kind: 'span'; id: string; wall: number; end: 'start'|'end'|'depth' }
)

/** Studio callers exclude real products and locked rooms. */
export function handles(room: RoomDraft, selected?: string): Handle[] {
  if (!selected) return resizeHandles(room).map(h => ({kind:'wall', wall:h.wall!, x:h.x, y:h.y}))
  const piece = roomElementList(room).find(item => item.id === selected)
  if (!piece) return []
  if (piece.kind === 'furniture' || piece.kind === 'reserved')
    return resizeHandles(room, selected).filter(h => h.id).map(h =>
      ({kind:'corner', id:selected, corner:h.corner!, x:h.x, y:h.y}))
  const { wall, offset, width, depth } = pieceDetails(room, piece)
  const span = (end: 'start'|'end'|'depth', along: number, across: number): Handle => {
    const point = wallRect(room, wall, along, 0, across)
    const x = point.x_cm + (wall === 3 ? across : 0)
    const y = point.y_cm + (wall === 0 ? across : 0)
    return { kind:'span', wall, end, id:selected, x, y }
  }
  const mid = piece.kind === 'radiator' ? depth/2 : 0
  const points = [span('start', offset, mid), span('end', offset+width, mid)]
  if (piece.kind === 'radiator') points.push(span('depth', offset+width/2, depth))
  return points
}

/** Work from the gesture's original measurements, never rounded intermediate frames. */
export function resizeFrom(room: RoomDraft, handle: Handle, dx: number, dy: number) {
  const [w, d] = roomSize(room)
  if (handle.kind === 'wall') {
    const width = clamp(w + [0,dx,0,-dx][handle.wall], 1, MAX_ROOM_SIDE_CM)
    const depth = clamp(d + [-dy,0,dy,0][handle.wall], 1, MAX_ROOM_SIDE_CM)
    return measuredSize(room, width, depth, handle.wall)
  }
  const { id } = handle
  if (handle.kind === 'corner') {
    const r = editableRects(room).find(item => item.id === id)!
    const west = handle.corner === 0 || handle.corner === 3
    const north = handle.corner < 2
    const right = r.x_cm + r.w_cm, bottom = r.y_cm + r.d_cm
    const width = clamp(r.w_cm + (west ? -dx : dx), 1, Math.min(850, west ? right : w-r.x_cm))
    const depth = clamp(r.d_cm + (north ? -dy : dy), 1, Math.min(850, north ? bottom : d-r.y_cm))
    return resizeItem(room, id, { ...r, x_cm: west ? right-width : r.x_cm, y_cm: north ? bottom-depth : r.y_cm,
      w_cm: width, d_cm: depth })
  }
  const { wall, end } = handle
  const piece = roomElementList(room).find(p => p.id === id)!
  const { width, depth, offset } = pieceDetails(room, piece)
  const along = [dx,dy,-dx,-dy][wall], across = [dy,-dx,-dy,dx][wall]
  const length = wall%2 ? d : w
  const newWidth = end === 'depth' ? width : end === 'start'
    ? clamp(width-along, 1, Math.min(850, offset+width))
    : clamp(width+along, 1, Math.min(850, length-offset))
  const start = end === 'start' ? offset+width-newWidth : offset
  const next = structuredClone(room)
  const opening = next.openings.find(o => o.id === id)
  if (opening) {
    opening.width_cm = newWidth
    opening.offset_cm = start
    const zone = next.keep_free_zones.find(z => z.id === id+'_clearance')
    if (zone) Object.assign(zone, wallRect(room,wall,start,newWidth,depth), {id:zone.id})
  } else {
    const thickness = end === 'depth' ? clamp(depth+across, 1, Math.min(850, wall%2 ? w : d)) : depth
    Object.assign(next.obstacles.find(o => o.id === id)!, wallRect(room,wall,start,newWidth,thickness), {id})
  }
  return next
}

/** Rebuild the preview without mixing catalogue and measured items on save. */
export function withDrop(scene: RoomDraft, drop: ReturnType<typeof addToRoom>): RoomDraft {
  const ghost = drop.room.owned_items.find(i => i.id === drop.id)
  return {...drop.room, owned_items:ghost ? [...scene.owned_items,ghost] : scene.owned_items}
}
