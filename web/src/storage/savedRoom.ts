import type { Plan } from '../../../schema/ts/roomcraft'
import type { SavedFurnishing } from '../api/useFurnishing'
import type { WishesDraft } from '../pages/ideas/wishes'
import type { RoomDraft } from '../pages/plan/model/room'

/** Bump when the saved shape changes; other versions are discarded, never guessed at. */
const VERSION = 1
export const SAVED_ROOM_KEY = 'roomcraft.saved-room'

/** Photos are deliberately absent. A saved plan is input for a new check, never a verified result. */
export type SavedRoom = { room: RoomDraft; wishes: WishesDraft; furnishing: SavedFurnishing; step: number; furthestStep: number }

type Fields = Record<string, unknown>
const isObject = (value: unknown): value is Fields => !!value && typeof value === 'object' && !Array.isArray(value)
const isText = (value: unknown): value is string => typeof value === 'string'
const isList = (value: unknown, valid: (item: unknown) => boolean) => Array.isArray(value) && value.every(valid)
const hasNumbers = (value: unknown, ...keys: string[]) => isObject(value) && keys.every(key => Number.isSafeInteger(value[key]))
const isPlaced = (value: unknown) => value == null || hasNumbers(value, 'x_cm', 'y_cm', 'rotation')
const isStep = (value: unknown) => Number.isInteger(value) && (value as number) >= 0 && (value as number) <= 5

function isRoom(room: unknown): room is RoomDraft {
  return isObject(room) && room.schema_version === '1.0' && isText(room.id) && hasNumbers(room, 'revision', 'ceiling_height_cm') &&
    isList(room.outline, point => hasNumbers(point, 'x_cm', 'y_cm')) && (room.outline as unknown[]).length >= 3 &&
    isList(room.openings, item => hasNumbers(item, 'wall', 'offset_cm', 'width_cm') && isText((item as Fields).id)) &&
    [room.obstacles, room.keep_free_zones].every(items => isList(items, item => hasNumbers(item, 'x_cm', 'y_cm', 'w_cm', 'd_cm') && isText((item as Fields).id))) &&
    isList(room.owned_items, item => hasNumbers(item, 'w_cm', 'd_cm', 'height_cm') && isText((item as Fields).id) && isText((item as Fields).label) && isPlaced((item as Fields).placement)) &&
    isList(room.sloped_zones, zone => hasNumbers(zone, 'wall', 'low_height_cm', 'full_height_at_cm')) && isList(room.wall_anchor_permissions, isObject) &&
    [room.owned_item_info, room.piece_shapes, room.window_clearance_depths, room.radiator_walls].every(value => value === undefined || isObject(value)) &&
    (room.origin_offset === undefined || hasNumbers(room.origin_offset, 'x_cm', 'y_cm'))
}
function isWishes(wishes: unknown): wishes is WishesDraft {
  return isObject(wishes) && [wishes.message, wishes.style, wishes.budget].every(isText) && typeof wishes.budgetTouched === 'boolean' &&
    isList(wishes.mustHave, isText) && isList(wishes.messages, item => isObject(item) && isText(item.id) && isText(item.text))
}
function isPlan(plan: unknown): plan is Plan {
  return isObject(plan) && isText(plan.id) && isText(plan.room_id) && hasNumbers(plan, 'room_revision') &&
    isList(plan.items, item => isObject(item) && isText(item.id) && isText(item.source)) &&
    (plan.placements === undefined || isList(plan.placements, item => hasNumbers(item, 'x_cm', 'y_cm', 'rotation') && isText((item as Fields).item)))
}
function isFurnishing(value: unknown): value is SavedFurnishing {
  if (!isObject(value)) return false
  const { pieces, pins, plan, intake } = value
  return isList(pieces, item => isObject(item) && isText(item.id) && isText(item.product_id) && isPlaced(item.placement)) && isList(pins, isText) &&
    (plan === null || isPlan(plan)) &&
    (intake === null || isObject(intake) && isText(intake.key) && isText(intake.sourceKey) && isObject(intake.profile) && isList(intake.wishes, isText))
}

/** Local data can be edited or outdated. Unusable data is removed so nothing lingers unseen. */
export function readSavedRoom(): SavedRoom | null {
  try {
    const text = localStorage.getItem(SAVED_ROOM_KEY)
    if (text === null) return null
    let saved: unknown = null
    try { saved = JSON.parse(text) } catch { /* Removed below. */ }
    if (isObject(saved) && saved.version === VERSION && isRoom(saved.room) && isWishes(saved.wishes) && isFurnishing(saved.furnishing) && isStep(saved.step) && isStep(saved.furthestStep)) {
      const { room, wishes, furnishing } = saved
      return { room, wishes, furnishing, step: saved.step as number, furthestStep: saved.furthestStep as number }
    }
    localStorage.removeItem(SAVED_ROOM_KEY)
  } catch { /* Storage can be blocked; the app then works without saving. */ }
  return null
}

/** Call only after the user agreed to save. Returns false when the browser refuses. */
export function writeSavedRoom({ room, wishes, furnishing, step, furthestStep }: SavedRoom): boolean {
  try {
    localStorage.setItem(SAVED_ROOM_KEY, JSON.stringify({ version: VERSION, room, wishes, furnishing, step, furthestStep }))
    return true
  } catch { return false }
}

/** The record is also the consent marker: a tab must not recreate one deleted elsewhere. */
export function hasSavedRoom(): boolean {
  try { return localStorage.getItem(SAVED_ROOM_KEY) !== null } catch { return false }
}

export function deleteSavedRoom(): boolean {
  try { localStorage.removeItem(SAVED_ROOM_KEY); return true } catch { return false }
}
