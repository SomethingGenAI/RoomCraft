export type FurniturePreset = { name: string; width: number; depth: number; height: number }
export const customPiece: FurniturePreset = { name: 'Custom piece', width: 70, depth: 50, height: 75 }
export const furniturePresets: FurniturePreset[] = [
  { name: 'Bed', width: 100, depth: 205, height: 88 },
  { name: 'Desk', width: 110, depth: 55, height: 75 },
  { name: 'Wardrobe', width: 80, depth: 55, height: 190 },
  { name: 'Shelf', width: 45, depth: 30, height: 150 },
  { name: 'Armchair', width: 70, depth: 78, height: 94 },
]

/** Ignore drops from outside the room editor's known palette. */
export function droppedFurniture(data: DataTransfer): FurniturePreset | undefined {
  return [...furniturePresets, customPiece].find(preset => preset.name === data.getData('application/roomcraft-furniture'))
}
