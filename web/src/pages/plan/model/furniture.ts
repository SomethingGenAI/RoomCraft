import { freePosition, newElementId } from './room'
import type { RoomDraft } from './room'

export type FurniturePreset = { name: string; category?: string; width: number; depth: number; height: number }
export const customPiece: FurniturePreset = { name: 'Custom piece', category: 'custom_piece', width: 60, depth: 60, height: 80 }
export const furniturePresets: FurniturePreset[] = [
  { name: 'Bed', category: 'bed', width: 100, depth: 205, height: 55 },
  { name: 'Desk', category: 'desk', width: 110, depth: 55, height: 74 },
  { name: 'Wardrobe', category: 'wardrobe', width: 80, depth: 55, height: 200 },
  { name: 'Shelf', category: 'shelf', width: 45, depth: 30, height: 160 },
  { name: 'Armchair', category: 'armchair', width: 70, depth: 78, height: 94 },
  { name: 'Chair', category: 'chair', width: 45, depth: 45, height: 85 },
  { name: 'Floor plant', category: 'floor_plant', width: 40, depth: 40, height: 100 },
  { name: 'Side table', category: 'side_table', width: 50, depth: 50, height: 50 },
]

/** Ignore drops from outside the room editor's known palette. */
export function droppedFurniture(data: DataTransfer): FurniturePreset | undefined {
  return [...furniturePresets, customPiece].find(preset => preset.name === data.getData('application/roomcraft-furniture'))
}

/** Palette clicks find free space; drops use the pointer as the piece's centre. */
export function addFurniture(room: RoomDraft, preset: FurniturePreset, point?: { x: number; y: number }, prefix = ''): {id: string; room: RoomDraft} {
  const normal = point ? null : freePosition(room, preset.width, preset.depth)
  const rotated = !point && !normal ? freePosition(room, preset.depth, preset.width) : null
  const position = point
    ? { x_cm: Math.round(point.x - preset.width / 2), y_cm: Math.round(point.y - preset.depth / 2) }
    : normal ?? rotated ?? { x_cm: 0, y_cm: 0 }
  const id = newElementId(prefix + preset.name.toLowerCase().replaceAll(' ', '_'))
  const item = {
    id, label: preset.name, w_cm: preset.width, d_cm: preset.depth, height_cm: preset.height,
    mode: 'fixed' as const, placement: { ...position, rotation: rotated ? 90 as const : 0 as const },
  }
  return {
    id,
    room: {
      ...room,
      owned_items: [...room.owned_items, item],
      // Category comes from the chosen preset. Catalogue preview pieces and
      // arbitrary dimensions do not provide evidence of ownership.
      owned_item_info: preset.category ? { ...room.owned_item_info,
        [id]: { category: preset.category, access_sides: ['front'] },
      } : room.owned_item_info,
      piece_shapes: preset.name === 'Custom piece' ? { ...room.piece_shapes, [id]: 'rectangle' as const } : room.piece_shapes,
    },
  }
}
