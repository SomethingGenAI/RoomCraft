import type { RoomDraft } from './room'

/**
 * Example fixture matching the four sample photos. Room size, ceiling, door, radiator and the five
 * fixed furniture pieces are reconstructed from reference clicks on those photos
 * (eval/photo-alignment, scale from a 140 x 200 bed and a standard desk height), not tape-measured.
 * The window span, the chair and the window reserve remain estimates.
 */
export function createRoom(example: boolean): RoomDraft {
  const w = example ? 386 : 390, d = example ? 464 : 325
  return {
    schema_version: '1.0', id: example ? 'sample_room' : 'my_room', revision: 1,
    name: example ? '17 m² example' : 'My room', ceiling_height_cm: example ? 248 : 250,
    outline: [{ x_cm: 0, y_cm: 0 }, { x_cm: w, y_cm: 0 }, { x_cm: w, y_cm: d }, { x_cm: 0, y_cm: d }],
    openings: example ? [
      { id: 'sample_door', kind: 'door', wall: 2, offset_cm: 243, width_cm: 83, hinge: 'end', swing: 'inward' },
      { id: 'sample_window', kind: 'window', wall: 0, offset_cm: 10, width_cm: 360, sill_height_cm: 88 },
    ] : [],
    obstacles: example ? [{ id: 'sample_radiator', kind: 'radiator', label: 'Radiator', x_cm: 192, y_cm: 0, w_cm: 194, d_cm: 26, height_cm: 76 }] : [],
    keep_free_zones: example ? [{ id: 'sample_window_clearance', label: 'Window access (demo assumption)', x_cm: 10, y_cm: 0, w_cm: 360, d_cm: 10 }] : [],
    sloped_zones: [],
    owned_items: example ? [
      { id: 'sample_bed', label: 'Existing bed', w_cm: 146, d_cm: 202, height_cm: 88, mode: 'fixed', placement: { x_cm: 240, y_cm: 262, rotation: 0 } },
      { id: 'sample_nightstand', label: 'Existing nightstand', w_cm: 40, d_cm: 41, height_cm: 53, mode: 'fixed', placement: { x_cm: 186, y_cm: 414, rotation: 0 } },
      { id: 'sample_wardrobe', label: 'Existing wardrobe', w_cm: 50, d_cm: 111, height_cm: 186, mode: 'fixed', placement: { x_cm: 0, y_cm: 353, rotation: 0 } },
      { id: 'sample_dresser', label: 'Existing dresser', w_cm: 46, d_cm: 80, height_cm: 76, mode: 'fixed', placement: { x_cm: 0, y_cm: 179, rotation: 0 } },
      { id: 'sample_desk', label: 'Existing desk', w_cm: 67, d_cm: 116, height_cm: 73, mode: 'fixed', placement: { x_cm: 319, y_cm: 58, rotation: 0 } },
      { id: 'sample_chair', label: 'Existing desk chair', w_cm: 54, d_cm: 55, height_cm: 94, mode: 'fixed', placement: { x_cm: 262, y_cm: 88, rotation: 0 } },
    ] : [],
  }
}
