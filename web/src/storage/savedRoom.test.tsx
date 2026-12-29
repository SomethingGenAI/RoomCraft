/** Device-local saving: consent, complete deletion, untrusted reads and mandatory re-check. */
import { act, cleanup, fireEvent, render, renderHook, screen, waitFor, within } from '@testing-library/react'
import { afterEach, beforeAll, beforeEach, expect, test, vi } from 'vitest'
import type { CatalogueItem, CatalogueView, ManualPlanRequest, PlanResponse, WishProfile } from '../../../schema/ts/roomcraft'
import App from '../App'
import { loadCatalogue, recommendFurniture } from '../api/catalogue'
import { checkPlan, interpretWishes, planRoom } from '../api/planning'
import { catalogue, roomFixture, verified, wishes } from '../api/planning.fixtures'
import { useFurnishing, type SavedFurnishing } from '../api/useFurnishing'
import { readSavedRoom, SAVED_ROOM_KEY, writeSavedRoom, type SavedRoom } from './savedRoom'

vi.mock('../api/planning', () => ({ checkPlan: vi.fn(), interpretWishes: vi.fn(), planRoom: vi.fn() }))
vi.mock('../api/catalogue', () => ({ loadCatalogue: vi.fn(), recommendFurniture: vi.fn() }))

const profile: WishProfile = { must_haves: ['desk'], style_tags: ['scandinavian'] }
function checked(body: ManualPlanRequest): PlanResponse {
  const response = verified(body.request)
  const snapshot = (response.plan!.items[0] as CatalogueItem).snapshot
  response.plan!.items = body.candidate.items.map(item => item.source === 'owned' ? item : { ...item, role: 'must_have', snapshot })
  response.plan!.placements = body.candidate.placements
  return response
}
beforeAll(() => {
  HTMLDialogElement.prototype.showModal = function () { this.setAttribute('open', '') }
  HTMLDialogElement.prototype.close = function () { this.removeAttribute('open') }
})
beforeEach(() => {
  localStorage.clear()
  vi.stubGlobal('ResizeObserver', class { observe() {} unobserve() {} disconnect() {} })
  vi.mocked(interpretWishes).mockReset().mockResolvedValue({ profile, reply: 'Synthetic intake.', follow_up_question: null, catalogue: { categories: ['desk'], unsupported_categories: [], disliked_attribute_tags: [] }, prompt_version: 'synthetic' })
  vi.mocked(planRoom).mockReset().mockImplementation(async request => verified(request))
  vi.mocked(checkPlan).mockReset().mockImplementation(async body => checked(body))
  vi.mocked(loadCatalogue).mockReset().mockResolvedValue(catalogue)
  vi.mocked(recommendFurniture).mockReset().mockRejectedValue(new Error('No synthetic ranking.'))
})
afterEach(() => { cleanup(); vi.restoreAllMocks(); vi.unstubAllGlobals() })

type HookProps = { view: CatalogueView | null; loading: boolean }
const furnishingHook = (initialProps: HookProps = { view: catalogue, loading: false }) =>
  renderHook(({ view, loading }: HookProps) => useFurnishing(room, wishes, view, [], 1, [], undefined, loading), { initialProps })
const room = roomFixture()

/** Generate and pin through the real hook, then take what the app would save. */
async function savedFurnishing(): Promise<SavedFurnishing> {
  const { result, unmount } = furnishingHook()
  await act(async () => { await result.current.generate() })
  act(() => result.current.draft(result.current.pieces, ['catalogue_desk']))
  await waitFor(() => expect(result.current.response?.status).toBe('verified'))
  const saved = JSON.parse(JSON.stringify(result.current.saved())) as SavedFurnishing
  unmount(); vi.mocked(checkPlan).mockClear()
  return saved
}
async function savedRoom(change: Partial<SavedRoom> = {}): Promise<SavedRoom> {
  return { room, wishes, furnishing: await savedFurnishing(), step: 4, furthestStep: 5, ...change }
}
const click = (name: string | RegExp) => fireEvent.click(screen.getByRole('button', { name }))
const stored = () => JSON.parse(localStorage.getItem(SAVED_ROOM_KEY)!) as SavedRoom
function agreeToSave() { click('Save on this device'); click('Save room') }

test('writes nothing before the user agrees, including after Cancel', () => {
  const write = vi.spyOn(Storage.prototype, 'setItem')
  render(<App />)
  click('Create my room'); click(/^Open 17 m.*example$/); click('Continue to photos')
  click('Save on this device')
  expect(screen.getByRole('dialog')).toHaveAccessibleDescription(/Photos are not saved/)
  click('Cancel'); click('Back')
  expect(write).not.toHaveBeenCalled()
  expect(localStorage).toHaveLength(0)
})

test('saves later edits, reopens them after a reload and never stores photos', () => {
  vi.stubGlobal('URL', class extends URL { static createObjectURL() { return 'blob:photo' } static revokeObjectURL() {} })
  const first = render(<App />)
  click('Create my room'); agreeToSave()
  expect(screen.getByText('Saved on this device')).toBeInTheDocument()
  click('Continue to photos')
  fireEvent.change(screen.getByLabelText('Upload room photos'), { target: { files: [new File(['x'], 'private-corner.jpg', { type: 'image/jpeg' })] } })
  click('Continue to ideas')
  fireEvent.change(screen.getByLabelText('Furniture budget (€)'), { target: { value: '700' } })
  expect(stored().wishes.budget).toBe('700')
  expect(localStorage.getItem(SAVED_ROOM_KEY)).not.toMatch(/photo|private-corner/)
  first.unmount()

  render(<App />)
  click('Continue saved room')
  expect(screen.getByRole('heading', { name: 'Describe your ideal room' })).toBeInTheDocument()
  expect(screen.getByLabelText('Furniture budget (€)')).toHaveValue(700)
})

test('deletes the whole record and does not save the open room again', () => {
  render(<App />)
  click('Create my room'); agreeToSave()
  click('Delete saved room')
  fireEvent.click(screen.getAllByRole('button', { name: 'Delete saved room' }).at(-1)!)
  click('Continue to photos')
  expect(localStorage).toHaveLength(0)
  expect(screen.getByRole('button', { name: 'Save on this device' })).toBeInTheDocument()
  expect(screen.queryByRole('button', { name: 'Delete saved room' })).not.toBeInTheDocument()
})

test('deletes a saved room from the welcome page without opening it', async () => {
  writeSavedRoom(await savedRoom())
  render(<App />)
  click('Delete saved room')
  fireEvent.click(screen.getAllByRole('button', { name: 'Delete saved room' }).at(-1)!)
  expect(localStorage).toHaveLength(0)
  expect(screen.queryByRole('button', { name: 'Continue saved room' })).not.toBeInTheDocument()
})

test('does not recreate a room deleted in another tab', () => {
  render(<App />)
  click('Create my room'); agreeToSave()
  localStorage.clear() // The storage event may arrive after the next edit.
  click('Continue to photos')
  expect(localStorage).toHaveLength(0)
  expect(screen.queryByText('Saved on this device')).not.toBeInTheDocument()
})

test('a new room leaves the saved one untouched until the user agrees to replace it', async () => {
  writeSavedRoom(await savedRoom())
  const before = localStorage.getItem(SAVED_ROOM_KEY)
  render(<App />)
  click('Create my room'); click('Continue to photos')
  expect(localStorage.getItem(SAVED_ROOM_KEY)).toBe(before)
  click('Save on this device')
  expect(screen.getByRole('dialog')).toHaveAccessibleDescription(/replaces the room already saved/)
})

// Replacing the open room must not silently replace the saved one.
test.each([
  ['starting another room', () => {
    fireEvent.click(screen.getByRole('link', { name: 'RoomCraft' })); click('Create my room')
    expect(screen.getByRole('dialog')).toHaveAccessibleDescription(/saved room is kept/); click('Replace room')
  }],
  ['Reset', () => { click('Reset'); click('Reset room') }],
  ['opening the example', () => { click(/^Open 17 m.*example$/); fireEvent.click(within(screen.getByRole('dialog')).getAllByRole('button').at(-1)!) }],
])('%s pauses saving and keeps the saved room', (_, replace) => {
  const first = render(<App />)
  click('Create my room'); click(/^Open 17 m.*example$/)
  click('Edit Existing bed'); click('Remove Existing bed'); click('Remove')
  agreeToSave()
  const before = localStorage.getItem(SAVED_ROOM_KEY)
  expect(stored().room.owned_items).toHaveLength(5)
  replace()
  click('Continue to photos'); click('Back')
  expect(localStorage.getItem(SAVED_ROOM_KEY)).toBe(before)
  expect(screen.queryByText('Saved on this device')).not.toBeInTheDocument()
  click('Save on this device')
  expect(screen.getByRole('dialog')).toHaveAccessibleDescription(/replaces the room already saved/)
  click('Save room')
  expect(localStorage.getItem(SAVED_ROOM_KEY)).not.toBe(before)
  first.unmount()
})

test('replacing an unfurnished saved room without a confirmation also keeps it', () => {
  render(<App />)
  click('Create my room'); agreeToSave()
  click(/^Open 17 m.*example$/)
  expect(stored().room.id).toBe('my_room')
})

test('reports a refused write instead of claiming the room is saved', () => {
  vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => { throw new DOMException('full', 'QuotaExceededError') })
  render(<App />)
  click('Create my room'); agreeToSave()
  expect(screen.getByText('This browser did not allow saving.')).toBeInTheDocument()
  expect(screen.queryByText('Saved on this device')).not.toBeInTheDocument()
})

test.each([
  ['broken JSON', () => '{'],
  ['another version', (saved: SavedRoom) => JSON.stringify({ ...saved, version: 99 })],
  ['a malformed room', (saved: SavedRoom) => JSON.stringify({ ...saved, version: 1, room: { ...saved.room, outline: null } })],
  ['malformed furniture', (saved: SavedRoom) => JSON.stringify({ ...saved, version: 1, furnishing: { ...saved.furnishing, pieces: [{ id: 1 }] } })],
])('discards %s', async (_, edit) => {
  localStorage.setItem(SAVED_ROOM_KEY, edit(await savedRoom()))
  expect(readSavedRoom()).toBeNull()
  expect(localStorage).toHaveLength(0)
})

test('reopening in the app checks the saved furniture against the current catalogue', async () => {
  writeSavedRoom(await savedRoom({ step: 5 }))
  render(<App />)
  click('Continue saved room')
  expect(screen.getByRole('heading', { name: 'Furnish your room' })).toBeInTheDocument()
  await waitFor(() => expect(checkPlan).toHaveBeenCalled())
  expect(vi.mocked(checkPlan).mock.lastCall![0].candidate.placements).toEqual([{ item: 'catalogue_desk', x_cm: 20, y_cm: 20, rotation: 0 }])
  expect(planRoom).toHaveBeenCalledTimes(1) // Only the setup generated a plan.
})

test('a reopened draft is unverified until ranking settles and its check passes, keeping pins and wishes', async () => {
  const saved = await savedFurnishing()
  const { result, rerender } = furnishingHook({ view: null, loading: false })
  act(() => result.current.restore(saved))
  expect(result.current.pieces).toEqual(saved.pieces)
  expect(result.current.response).toBeNull()
  expect(result.current.message).toContain('unverified draft')
  rerender({ view: catalogue, loading: true })
  expect(checkPlan).not.toHaveBeenCalled()
  rerender({ view: catalogue, loading: false })
  await waitFor(() => expect(result.current.response?.status).toBe('verified'))
  const { request } = vi.mocked(checkPlan).mock.calls[0][0]
  expect(request.previous?.pinned_item_ids).toEqual(['catalogue_desk'])
  expect(request.wishes).toEqual(['A calm study room'])
  expect(request.profile).toEqual(profile)
})

test('a failed reopen check keeps furniture and later removals as an unverified draft', async () => {
  const saved = await savedFurnishing()
  vi.mocked(checkPlan).mockImplementation(async () => ({ status: 'selection_rejected', reason: 'product_unavailable', rejection_reason: 'product_unavailable', rejection_ids: ['desk_white'], shopping_list: [] }))
  const extra = { id: 'catalogue_two', product_id: 'desk_grey', placement: { x_cm: 200, y_cm: 200, rotation: 0 as const } }
  const { result } = furnishingHook()
  act(() => result.current.restore({ ...saved, pins: [], pieces: [...saved.pieces, extra] }))
  await waitFor(() => expect(result.current.message).toContain('kept as an unverified draft'))
  expect(result.current.pieces).toHaveLength(2)
  expect(result.current.response).toBeNull()
  // Both products may be gone: removing one must not be rolled back.
  act(() => result.current.draft([extra]))
  await waitFor(() => expect(result.current.pending).toBe(false))
  expect(result.current.pieces).toEqual([extra])
  expect(result.current.response).toBeNull()
})
