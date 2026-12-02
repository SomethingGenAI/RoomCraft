import type { RoomDraft } from './room'

/**
 * Test fixture: the original hand-drawn 17 m² sketch (340 x 500 cm). Editor tests use it as a
 * stable furnished room; the product's example room now follows the sample photos (sample.ts).
 */
export function sketchRoom(): RoomDraft {
  const example = true

  const w = example ? 340 : 390, d = example ? 500 : 325
  return {
    schema_version: '1.0', id: example ? 'sample_room' : 'my_room', revision: 1,
    name: example ? '17 m² example' : 'My room', ceiling_height_cm: 250,
    outline: [{ x_cm: 0, y_cm: 0 }, { x_cm: w, y_cm: 0 }, { x_cm: w, y_cm: d }, { x_cm: 0, y_cm: d }],
    openings: example ? [
      { id: 'sample_door', kind: 'door', wall: 2, offset_cm: 188, width_cm: 86, hinge: 'end', swing: 'inward' },
      { id: 'sample_window', kind: 'window', wall: 0, offset_cm: 15, width_cm: 310, sill_height_cm: 88 },
    ] : [],
    obstacles: example ? [{ id: 'sample_radiator', kind: 'radiator', label: 'Radiator', x_cm: 186, y_cm: 0, w_cm: 133, d_cm: 17, height_cm: 60 }] : [],
    keep_free_zones: example ? [{ id: 'sample_window_clearance', label: 'Window access (demo assumption)', x_cm: 15, y_cm: 0, w_cm: 310, d_cm: 10 }] : [],
    sloped_zones: [],
    owned_items: example ? [
      { id: 'sample_bed', label: 'Existing bed', w_cm: 144, d_cm: 209, height_cm: 88, mode: 'fixed', placement: { x_cm: 196, y_cm: 291, rotation: 0 } },
      { id: 'sample_nightstand', label: 'Existing nightstand', w_cm: 40, d_cm: 44, height_cm: 52, mode: 'fixed', placement: { x_cm: 154, y_cm: 453, rotation: 0 } },
      { id: 'sample_wardrobe', label: 'Existing wardrobe', w_cm: 60, d_cm: 80, height_cm: 190, mode: 'fixed', placement: { x_cm: 0, y_cm: 420, rotation: 0 } },
      { id: 'sample_dresser', label: 'Existing dresser', w_cm: 45, d_cm: 99, height_cm: 75, mode: 'fixed', placement: { x_cm: 0, y_cm: 316, rotation: 0 } },
      { id: 'sample_desk', label: 'Existing desk', w_cm: 59, d_cm: 115, height_cm: 75, mode: 'fixed', placement: { x_cm: 281, y_cm: 38, rotation: 0 } },
      { id: 'sample_chair', label: 'Existing desk chair', w_cm: 54, d_cm: 55, height_cm: 94, mode: 'fixed', placement: { x_cm: 224, y_cm: 76, rotation: 0 } },
    ] : [],
  }
}
