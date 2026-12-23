import { Group, Mesh, MeshBasicMaterial, PlaneGeometry, Shape, ShapeGeometry } from 'three'
import { ownedRects } from '../model/room'
import type { RoomDraft } from '../model/room'
import { furnitureKind } from './furniture'

/** Visual markers in furniture-local coordinates. They do not participate in fit or picking. */
export function accessMarkers3d(room: RoomDraft, selected: string | undefined) {
  const item = room.owned_items.find(piece => piece.id === selected)
  if (!item?.placement) return
  const footprint = ownedRects(room).find(rect => rect.id === item.id)!
  const width = item.w_cm / 100, depth = item.d_cm / 100
  const marks = new Group()
  marks.position.set((footprint.x_cm + footprint.w_cm / 2) / 100, item.height_cm / 100 + .015, (footprint.y_cm + footprint.d_cm / 2) / 100)
  marks.rotation.y = -item.placement.rotation * Math.PI / 180

  const edges = {
    front: [width / 2, .035, 0, depth / 2],
    left: [.035, depth / 2, -width / 2, 0],
    back: [width / 2, .035, 0, -depth / 2],
    right: [.035, depth / 2, width / 2, 0],
  }
  for (const side of room.owned_item_info?.[item.id]?.access_sides ?? []) {
    const [w, d, x, z] = edges[side]
    const strip = new Mesh(new PlaneGeometry(w, d), new MeshBasicMaterial({ color: '#075f9e' }))
    strip.rotateX(-Math.PI / 2)
    strip.position.set(x, 0, z)
    marks.add(strip)
  }

  if (furnitureKind(`${item.id} ${item.label}`) === 'plant') return marks
  const size = Math.min(.09, width / 5, depth / 5)
  const arrow = new Shape()
  arrow.moveTo(0, -size)
  arrow.lineTo(size * .7, size)
  arrow.lineTo(-size * .7, size)
  arrow.closePath()
  const front = new Mesh(new ShapeGeometry(arrow), new MeshBasicMaterial({ color: '#075f9e' }))
  front.rotateX(-Math.PI / 2)
  front.position.z = depth / 2 - size * 1.5
  marks.add(front)
  return marks
}
