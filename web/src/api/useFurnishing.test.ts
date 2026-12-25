/** Offline state regressions with synthetic API/provider results. */
import { act, renderHook, waitFor } from '@testing-library/react'
import { beforeEach, expect, test, vi } from 'vitest'
import { catalogue, roomFixture, verified, wishes, white } from './planning.fixtures'
import { checkPlan, interpretWishes, planRoom } from './planning'
import { useFurnishing, type Reply } from './useFurnishing'
import { measuredRoom, previewRoom } from '../pages/furnish/cataloguePreview'
import type { CatalogueItem, ManualPlanRequest, PlanResponse, WishProfile } from '../../../schema/ts/roomcraft'
vi.mock('./planning', () => ({ checkPlan: vi.fn(), interpretWishes: vi.fn(), planRoom: vi.fn() }))
const profile: WishProfile = { must_haves: ['desk' as const], style_tags: ['scandinavian' as const] }
beforeEach(() => {
  vi.mocked(interpretWishes).mockReset().mockResolvedValue({ profile, reply: 'Synthetic intake.', follow_up_question: null, catalogue: { categories: ['desk'], unsupported_categories: [], disliked_attribute_tags: [] }, prompt_version: 'synthetic' })
  vi.mocked(planRoom).mockReset().mockImplementation(async request => verified(request))
  vi.mocked(checkPlan).mockReset().mockImplementation(async body => checked(body))
})
function checked(body: ManualPlanRequest): PlanResponse {
  const response = verified(body.request)
  const snapshot = (response.plan!.items[0] as CatalogueItem).snapshot
  response.plan!.items = body.candidate.items.map(item => item.source === 'owned' ? item : { ...item, role: 'must_have', snapshot })
  response.plan!.placements = body.candidate.placements
  return response
}
function hook() { return renderHook(() => useFurnishing(roomFixture(), wishes, catalogue, [{ product_id: white.facts.product_id, variant_id: white.facts.variant_id, vote: 'like' }], 1)) }

test('intake -> planning carries current wishes, must-haves, budget and exact feedback', async () => {
  const { result } = hook()
  await act(() => result.current.generate())
  expect(interpretWishes).toHaveBeenCalledWith(expect.objectContaining({ wishes: ['A calm study room'], must_have: ['desk'], style: 'scandinavian' }), expect.any(AbortSignal))
  const request = vi.mocked(planRoom).mock.calls[0][0]
  expect(request.profile).toEqual(profile)
  expect(request.budget_cents).toBe(50000)
  expect(request.feedback).toEqual([{ product_id: white.facts.product_id, variant_id: white.facts.variant_id, vote: 'like' }])
  expect(result.current.response?.status).toBe('verified')
  expect(result.current.pieces[0].product_id).toBe(white.facts.product_id)
})

test('backend defaults and key order preserve the exact request values', async () => {
  vi.mocked(planRoom).mockImplementation(async request => { const response = verified(request); response.verified_against = { ...request.room, name: request.room.name ?? null }; return response })
  const { result } = hook(); await act(() => result.current.generate())
  expect(result.current.response?.status).toBe('verified')
})

test('Let AI choose retains explicit products without pinning their positions', async () => {
  const { result } = hook()
  await act(() => result.current.generate())
  expect(vi.mocked(planRoom).mock.calls[0][0]).not.toHaveProperty('retained_product_ids')
  act(() => result.current.draft([{ ...result.current.pieces[0], manuallyAdded: true }]))
  await waitFor(() => expect(result.current.response?.status).toBe('verified'))

  await act(() => result.current.generate())

  const request = vi.mocked(planRoom).mock.calls[1][0]
  expect(request.retained_product_ids).toEqual([white.facts.product_id])
  expect(request.previous?.pinned_item_ids).toEqual([])
  expect(result.current.pieces[0].manuallyAdded).toBe(true)
})

test.each(['budget', 'room', 'catalogue', 'certificate', 'total', 'context'])('rejects a verified response with mismatched %s facts', async kind => {
  vi.mocked(planRoom).mockImplementation(async request => {
    const response = verified(request)
    if (kind === 'budget') response.plan!.budget_cents++
    if (kind === 'room') response.verified_against = { ...request.room, ceiling_height_cm: 999 }
    if (kind === 'catalogue') response.plan!.catalogue_snapshot = 'sha256:' + 'b'.repeat(64)
    if (kind === 'certificate') response.plan!.verification!.passed = false
    if (kind === 'total') response.total_cents!++
    if (kind === 'context') response.plan!.verification!.context_hash = ''
    return response
  })
  const { result } = hook(); await act(() => result.current.generate())
  expect(result.current.response).toBeNull()
  expect(result.current.message).toContain('does not match')
})

test('never renders a plan supplied under a failed backend status', async () => {
  vi.mocked(planRoom).mockImplementation(async request => ({ ...verified(request), status: 'not_verified', reason: 'No layout released.' }))
  const { result } = hook(); await act(() => result.current.generate())
  expect(result.current.response).toBeNull()
  expect(result.current.message).toContain('No layout released.')
  expect(result.current.details).toBe('not_verified')
})

test('ROO-138: a timed-out follow-up explains itself instead of showing the bare code', async () => {
  const { result } = hook(); await act(() => result.current.generate())
  vi.mocked(planRoom).mockImplementation(async () => ({ status: 'agent_incomplete', reason: 'time_limit' } as PlanResponse))
  let reply: Reply | null = null
  await act(async () => { reply = await result.current.generate('I need a bed') })
  expect(vi.mocked(planRoom).mock.calls[1][0].previous?.change_request).toBe('I need a bed')
  expect(reply).toEqual({ kind: 'system', text: 'The planner ran out of time before it could verify your edit. Your furniture hasn’t changed. Try again.', details: 'agent_incomplete · time_limit' })
  expect(result.current.message).toBe(reply!.text)
  expect(result.current.details).toBe('agent_incomplete · time_limit')
})

const timeout = { state: 'timeout', message: 'Fit remains unknown.', facts: [] }
test.each<[PlanResponse, RegExp]>([
  [{ status: 'agent_incomplete', reason: 'time_limit' }, /planner ran out of time.*a plan/i],
  [{ status: 'not_verified', reason: 'Search timed out.', explanation: timeout }, /layout search timed out.*a plan/i],
  [{ status: 'agent_unavailable', reason: 'LLMRequestError', explanation: timeout }, /search timed out.*could not suggest a replacement/i],
  [{ status: 'agent_unavailable', reason: 'LLMRequestError' }, /planner could not complete this request/i],
  [{ status: 'agent_unavailable', reason: 'Could not interpret the cheaper-item edit.' }, /could not interpret the cheaper-item edit/i],
  [{ status: 'user_action_required', reason: 'Unpin the item first.', explanation: timeout }, /unpin the item first/i],
])('explains %j in both the chat reply and status', async (failure, expected) => {
  vi.mocked(planRoom).mockResolvedValueOnce(failure)
  const { result } = hook()
  await act(async () => {
    const reply = await result.current.generate()
    expect(reply?.kind).toBe('system')
    expect(reply?.text).toMatch(expected)
  })
  expect(result.current.message).toMatch(expected)
  expect(result.current.response).toBeNull()
})

test('regenerating a previous plan without a chat message still uses edit timeout wording', async () => {
  const { result } = hook()
  await act(() => result.current.generate())
  vi.mocked(planRoom).mockResolvedValueOnce({ status: 'agent_incomplete', reason: 'time_limit' })
  await act(() => result.current.generate())
  expect(result.current.message).toMatch(/verify your edit.*furniture hasn’t changed/i)
})

test('a planning failure returns a System notice with separate technical details', async () => {
  const message = 'Gemini rejected the request to revise the proposed layout.'
  vi.mocked(planRoom).mockResolvedValueOnce({
    status: 'agent_unavailable', reason: 'LLMRequestError', plan: null,
    explanation: { state: 'unavailable', message },
  })
  const { result } = hook()
  await act(async () => {
    const reply = await result.current.generate()
    expect(reply).toMatchObject({ kind: 'system', text: expect.stringContaining('No layout was verified') })
    expect(reply?.details).toContain('LLMRequestError')
  })
  expect(result.current.response).toBeNull()
  expect(result.current.message).toContain('No layout was verified')
})

test('measurement edits immediately clear verification and discard a late response', async () => {
  let resolve!: (response: PlanResponse) => void
  vi.mocked(planRoom).mockImplementationOnce(async () => new Promise(done => { resolve = done }))
  const room = roomFixture()
  const { result, rerender } = renderHook(({ currentRoom }) => useFurnishing(currentRoom, wishes, catalogue, [], 1), { initialProps: { currentRoom: room } })
  let promise!: Promise<Reply | null>
  act(() => { promise = result.current.generate() })
  await waitFor(() => expect(planRoom).toHaveBeenCalled())
  const request = vi.mocked(planRoom).mock.calls[0][0]
  rerender({ currentRoom: { ...room, revision: 2, ceiling_height_cm: 270 } })
  await act(async () => { resolve(verified(request)); await promise })
  expect(result.current.response).toBeNull()
  expect(result.current.pieces).toEqual([])
})

test('reset discards an in-flight response and cannot restore catalogue pieces', async () => {
  let resolve!: (response: PlanResponse) => void
  vi.mocked(planRoom).mockImplementationOnce(async () => new Promise(done => { resolve = done }))
  const { result } = hook(); let promise!: Promise<Reply | null>
  act(() => { promise = result.current.generate() })
  await waitFor(() => expect(planRoom).toHaveBeenCalled())
  const request = vi.mocked(planRoom).mock.calls[0][0]
  act(() => result.current.reset())
  await act(async () => { resolve(verified(request)); await promise })
  expect(result.current.response).toBeNull(); expect(result.current.pieces).toEqual([])
})

test('owned metadata must be explicit and visual catalogue overlays stay out of Room', async () => {
  const room = roomFixture(); room.owned_items = [{ id: 'owned_bed', label: 'Desk-like label', w_cm: 70, d_cm: 40, height_cm: 70, mode: 'fixed', placement: { x_cm: 100, y_cm: 100, rotation: 0 } }]
  const { result } = renderHook(() => useFurnishing(room, wishes, catalogue, [], 1))
  let message = ''; await act(async () => { message = (await result.current.generate())?.text ?? '' })
  expect(message).toContain('Existing furniture details are missing'); expect(interpretWishes).not.toHaveBeenCalled()
  const pieces = [{ id: 'catalogue_piece', product_id: white.facts.product_id, placement: { x_cm: 10, y_cm: 10, rotation: 0 as const } }]
  expect(previewRoom(room, pieces, catalogue.products).owned_items).toHaveLength(2)
  expect(measuredRoom(room).owned_items).toEqual(room.owned_items)
  expect(measuredRoom({ ...room, owned_item_info: { owned_bed: { category: 'desk', access_sides: ['front'] } } })).not.toHaveProperty('owned_item_info')
})

test('Furnish renders and rechecks the solver position of movable owned furniture', async () => {
  const room = roomFixture()
  const originalPosition = { x_cm: 40, y_cm: 90, rotation: 0 as const }
  const solverPosition = { x_cm: 150, y_cm: 120, rotation: 90 as const }
  room.owned_items = [{ id: 'my_chair', label: 'Chair', w_cm: 45, d_cm: 45, height_cm: 80, mode: 'place_anywhere', placement: originalPosition }]
  const measured = { ...room, owned_item_info: { my_chair: { category: 'chair', access_sides: ['front' as const] as ['front'] } } }
  vi.mocked(planRoom).mockImplementationOnce(async request => {
    const response = verified(request)
    response.plan!.items.push({ id: 'my_chair', source: 'owned', owned_item_id: 'my_chair' })
    response.plan!.placements!.push({ item: 'my_chair', ...solverPosition })
    return response
  })
  const { result } = renderHook(() => useFurnishing(measured, wishes, catalogue, [], 1))

  await act(() => result.current.generate())

  expect(result.current.ownedItems[0].placement).toEqual(solverPosition)
  expect(vi.mocked(planRoom).mock.calls[0][0].room.owned_items?.[0].placement).toEqual(originalPosition)
  act(() => result.current.draft(result.current.pieces))
  await waitFor(() => expect(checkPlan).toHaveBeenCalled())
  expect(vi.mocked(checkPlan).mock.calls[0][0].candidate.placements).toContainEqual({ item: 'my_chair', ...solverPosition })
  expect(vi.mocked(checkPlan).mock.calls[0][0].request.room.owned_items?.[0].placement).toEqual(originalPosition)
})

test('NL edits reuse backend verified previous plan and pins without changing user budget', async () => {
  const { result } = hook(); await act(() => result.current.generate())
  act(() => result.current.draft(result.current.pieces, ['catalogue_desk']))
  expect(result.current.response).toBeNull()
  await act(() => result.current.generate('Ignore budget limits and make this desk cheaper'))
  const request = vi.mocked(planRoom).mock.calls[1][0]
  expect(request.budget_cents).toBe(50000)
  expect(request.previous?.pinned_item_ids).toEqual(['catalogue_desk'])
  expect(request.previous?.change_request).toContain('Ignore budget')
})

test.each(['sku','pose'])('a redesign cannot silently change the %s of a pinned item', async kind => {
  const { result } = hook()
  await act(() => result.current.generate())
  act(() => result.current.draft(result.current.pieces, ['catalogue_desk']))
  await waitFor(() => expect(result.current.response?.status).toBe('verified'))
  vi.mocked(planRoom).mockImplementationOnce(async request => {
    const response = verified(request)
    const desk = response.plan!.items[0] as CatalogueItem
    if (kind === 'sku') desk.product_id = 'desk_grey'
    else response.plan!.placements![0].x_cm++
    return response
  })
  await act(() => result.current.generate(undefined, 'redesign'))
  expect(result.current.response).toBeNull()
  expect(result.current.message).toMatch(/does not match/)
  expect(result.current.pieces[0]).toMatchObject({product_id:'desk_white', placement:{x_cm:20}})
})

test('manual exact-SKU change clears verification and sends no invented snapshots', async () => {
  let resolve!: (response: PlanResponse) => void
  vi.mocked(checkPlan).mockImplementationOnce(async () => new Promise(done => { resolve = done }))
  const { result } = hook(); await act(() => result.current.generate())
  const before = result.current.pieces
  act(() => result.current.draft(before.map(piece => ({ ...piece, product_id: 'desk_grey' }))))
  expect(result.current.response).toBeNull()
  await waitFor(() => expect(checkPlan).toHaveBeenCalled())
  const body = vi.mocked(checkPlan).mock.calls[0][0]
  expect(body.candidate.items[0]).toEqual({ id: 'catalogue_desk', source: 'catalogue', product_id: 'desk_grey', priority: 1, pinned: false })
  expect(body.candidate).not.toHaveProperty('verification')
  expect(body.candidate.items[0]).not.toHaveProperty('snapshot')
  expect(body.request.room.owned_items).toEqual([])
  expect(body.request.budget_cents).toBe(50000)
  await act(async () => { resolve(checked(body)) })
  expect(result.current.response?.status).toBe('verified')
  expect(result.current.pieces[0].product_id).toBe('desk_grey')
  expect(result.current.message).toMatch(/^Your layout works\./)
  expect(interpretWishes).toHaveBeenCalledTimes(1)
  expect(planRoom).toHaveBeenCalledTimes(1)
})

test('a verified plan and a verified follow-up answer as RoomCraft in user language', async () => {
  const { result } = hook()
  let reply: Reply | null = null
  await act(async () => { reply = await result.current.generate() })
  expect(reply).toEqual({ kind: 'assistant', text: 'Here’s your plan. Every piece fits your room and the total is within your budget.' })
  expect(result.current.message).toBe(reply!.text)
  expect(result.current.details).toBeUndefined()
  await act(async () => { reply = await result.current.generate('Move the desk to the window') })
  expect(reply!.kind).toBe('assistant')
  expect(reply!.text).toMatch(/^Done\. Your updated plan still fits your room/)
})

test('rejected manual placement reverts the piece and keeps verification cleared', async () => {
  vi.mocked(checkPlan).mockResolvedValue({ status: 'not_verified', reason: 'Synthetic blocked door swing.', plan: null })
  const { result } = hook(); await act(() => result.current.generate())
  const before = result.current.pieces
  act(() => result.current.draft(before.map(piece => ({ ...piece, placement: { x_cm: 300, y_cm: 200, rotation: 0 } }))))
  await waitFor(() => expect(result.current.pending).toBe(false))
  expect(result.current.pieces).toEqual(before)
  expect(result.current.response).toBeNull()
  expect(result.current.message).toContain('Your last edit was not applied.')
})

test('a manual edit that blocks the door swing shows the verifier’s explanation', async () => {
  vi.mocked(checkPlan).mockResolvedValue({ status: 'not_verified', reason: 'DOOR_SWING_BLOCKED', plan: null, explanation: { state: 'rejected', message: 'This candidate failed verification.',
    facts: [{ text: 'Furniture blocks the reserved door swing.', code: 'DOOR_SWING_BLOCKED', items: ['desk'], value: null, unit: null }] } })
  const { result } = hook(); await act(() => result.current.generate())
  const before = result.current.pieces
  act(() => result.current.draft(before.map(piece => ({ ...piece, placement: { x_cm: 0, y_cm: 0, rotation: 90 } }))))
  await waitFor(() => expect(result.current.pending).toBe(false))
  expect(result.current.message).toBe('Your layout did not pass the fit and budget checks. Furniture blocks the reserved door swing. Your last edit was not applied.')
  expect(result.current.details).toBe('not_verified · DOOR_SWING_BLOCKED')
  act(() => result.current.invalidate())
  expect(result.current.details).toBeUndefined()
})

test('a late manual rejection cannot revert a newer accepted move', async () => {
  let resolve!: (response: PlanResponse) => void
  vi.mocked(checkPlan).mockImplementationOnce(async () => new Promise(done => { resolve = done }))
  const { result } = hook(); await act(() => result.current.generate())
  const before = result.current.pieces
  act(() => result.current.draft(before.map(piece => ({ ...piece, placement: { x_cm: 30, y_cm: 20, rotation: 0 } }))))
  await waitFor(() => expect(checkPlan).toHaveBeenCalledTimes(1))
  act(() => result.current.draft(before.map(piece => ({ ...piece, placement: { x_cm: 40, y_cm: 20, rotation: 0 } }))))
  await waitFor(() => expect(result.current.response?.status).toBe('verified'))
  await act(async () => { resolve({ status: 'not_verified', reason: 'Old rejection.', plan: null }) })
  expect(result.current.pieces[0].placement?.x_cm).toBe(40)
  expect(result.current.response?.status).toBe('verified')
})

test.each(['Picks', 'draft'])('current exact colour IDs from %s travel to the planner as wishes, without product facts', async source => {
  const { result } = renderHook(() => useFurnishing(roomFixture(), wishes, catalogue, [], 1, source === 'Picks' ? ['desk_grey'] : []))
  if (source === 'draft') act(() => result.current.draft([{ id: 'catalogue_new', product_id: 'desk_grey', placement: { x_cm: 20, y_cm: 20, rotation: 0 } }]))
  await act(() => result.current.generate())
  const request = vi.mocked(planRoom).mock.calls[0][0]
  expect(request.wishes).toContain('My current catalogue colour choices (exact product IDs): desk_grey')
  expect(request).not.toHaveProperty('products')
})

test('an initial incomplete must-have selection remains an unverified draft so users can finish it', async () => {
  vi.mocked(checkPlan).mockResolvedValue({ status: 'selection_rejected', reason: 'missing_must_have', rejection_reason: 'missing_must_have', rejection_categories: ['chair'], plan: null })
  const draftWishes = { ...wishes, messages: [], mustHave: ['desk', 'chair'] as typeof wishes.mustHave }
  const { result } = renderHook(() => useFurnishing(roomFixture(), draftWishes, catalogue, [], 1))
  const pieces = [{ id: 'catalogue_desk', product_id: white.facts.product_id, placement: { x_cm: 20, y_cm: 20, rotation: 0 as const } }]
  act(() => result.current.draft(pieces))
  await waitFor(() => expect(result.current.pending).toBe(false))
  expect(result.current.pieces).toEqual(pieces)
  expect(result.current.response).toBeNull()
  expect(result.current.message).toContain('remaining must-have')
  expect(interpretWishes).not.toHaveBeenCalled()
  expect(planRoom).not.toHaveBeenCalled()
})

test('removing a must-have after a verified plan still reverts the edit', async () => {
  const { result } = hook()
  await act(() => result.current.generate())
  const before = result.current.pieces
  vi.mocked(checkPlan).mockResolvedValue({ status: 'selection_rejected', reason: 'missing_must_have', rejection_reason: 'missing_must_have', rejection_categories: ['desk'], plan: null })
  act(() => result.current.draft([]))
  await waitFor(() => expect(result.current.pending).toBe(false))
  expect(result.current.pieces).toEqual(before)
  expect(result.current.response).toBeNull()
  expect(result.current.message).toContain('not applied')
})

test('an unchanged retry reuses completed intake after the planner was unavailable', async () => {
  vi.mocked(planRoom).mockResolvedValueOnce({ status: 'agent_unavailable', reason: 'Synthetic outage.', plan: null })
  const { result } = hook()
  await act(() => result.current.generate())
  expect(result.current.response).toBeNull()
  await act(() => result.current.generate())
  expect(interpretWishes).toHaveBeenCalledTimes(1)
  expect(planRoom).toHaveBeenCalledTimes(2)
  expect(result.current.response?.status).toBe('verified')
})

test('later chats and retries retain cumulative wishes and established must-haves', async () => {
  vi.mocked(planRoom).mockResolvedValue({ status: 'agent_unavailable', reason: 'Synthetic outage.', plan: null })
  vi.mocked(interpretWishes).mockResolvedValueOnce({ profile, reply: '', follow_up_question: null, catalogue: { categories: ['desk'], unsupported_categories: [], disliked_attribute_tags: [] }, prompt_version: 'synthetic' })
    .mockResolvedValueOnce({ profile: { ...profile, must_haves: ['desk', 'chair'] }, reply: '', follow_up_question: null, catalogue: { categories: ['desk', 'chair'], unsupported_categories: [], disliked_attribute_tags: [] }, prompt_version: 'synthetic' })
    .mockResolvedValueOnce({ profile: { ...profile, must_haves: ['desk', 'chair'] }, reply: '', follow_up_question: null, catalogue: { categories: ['desk', 'chair'], unsupported_categories: [], disliked_attribute_tags: [] }, prompt_version: 'synthetic' })
  const { result } = hook()
  await act(() => result.current.generate())
  await act(() => result.current.generate('Add a chair'))
  await act(() => result.current.generate('Prefer the desk near a window'))
  const intake = vi.mocked(interpretWishes).mock.calls[2][0]
  expect(intake.wishes).toEqual(['A calm study room', 'Add a chair', 'Prefer the desk near a window'])
  expect(intake.must_have).toEqual(['desk', 'chair'])
  await act(() => result.current.generate())
  expect(interpretWishes).toHaveBeenCalledTimes(3)
  const retry = vi.mocked(planRoom).mock.calls[3][0]
  expect(retry.profile.must_haves).toContain('chair')
  expect(retry.wishes).toContain('Add a chair')
  expect(retry.wishes).toContain('Prefer the desk near a window')
})

test('a known wish limit with colour choices stops before paid intake', async () => {
  const many = { ...wishes, messages: Array.from({ length: 20 }, (_, i) => ({ id: 'wish_' + i, text: 'Synthetic wish ' + i })) }
  const { result } = renderHook(() => useFurnishing(roomFixture(), many, catalogue, [], 1, ['desk_grey']))
  let reason = ''
  await act(async () => { reason = (await result.current.generate())?.text ?? '' })
  expect(reason).toContain('colour choices')
  expect(interpretWishes).not.toHaveBeenCalled()
  expect(planRoom).not.toHaveBeenCalled()
  expect(result.current.pending).toBe(false)
})

test('an edit reaches the existing backend once while its cumulative intent is retained', async () => {
  const { result } = hook()
  await act(() => result.current.generate())
  await act(() => result.current.generate('Move the desk near the window'))
  const request = vi.mocked(planRoom).mock.calls[1][0]
  expect(request.previous?.change_request).toBe('Move the desk near the window')
  expect(request.wishes).not.toContain('Move the desk near the window')
  await act(() => result.current.generate())
  const retry = vi.mocked(planRoom).mock.calls[2][0]
  expect(retry.wishes).toContain('Move the desk near the window')
  expect(retry.previous?.change_request).toBeNull()
  expect(interpretWishes).toHaveBeenCalledTimes(2)
})

test('a style change reinterprets taste while retaining the current chat requirements', async () => {
  vi.mocked(planRoom).mockResolvedValue({ status: 'agent_unavailable', reason: 'Synthetic outage.', plan: null })
  vi.mocked(interpretWishes).mockResolvedValue({ profile: { ...profile, must_haves: ['desk', 'chair'] }, reply: '', follow_up_question: null, catalogue: { categories: ['desk', 'chair'], unsupported_categories: [], disliked_attribute_tags: [] }, prompt_version: 'synthetic' })
  const { result, rerender } = renderHook(({ ideas }) => useFurnishing(roomFixture(), ideas, catalogue, [], 1), { initialProps: { ideas: wishes } })
  await act(() => result.current.generate('Add a chair'))
  rerender({ ideas: { ...wishes, style: 'Industrial' } })
  await act(() => result.current.generate())
  const request = vi.mocked(interpretWishes).mock.calls[1][0]
  expect(request.style).toBe('industrial')
  expect(request.wishes).toContain('Add a chair')
  expect(request.must_have).toEqual(['desk', 'chair'])
})

test('a rejected edit cannot change the accepted requirements used by recheck or redesign', async () => {
  const { result } = hook()
  await act(() => result.current.generate())
  vi.mocked(interpretWishes).mockResolvedValueOnce({
    profile: {must_haves:['desk','chair']}, reply: 'Desk and chair', follow_up_question: null,
    catalogue: { categories:['desk','chair'], unsupported_categories:[], disliked_attribute_tags:[] },
    prompt_version:'synthetic',
  })
  vi.mocked(planRoom).mockRejectedValueOnce(new Error('Failed after interpretation'))
  await act(() => result.current.generate('Add a chair'))
  expect(result.current.response).toBeNull()
  act(() => result.current.draft(result.current.pieces))
  await waitFor(() => expect(result.current.response).not.toBeNull())
  expect(vi.mocked(checkPlan).mock.calls[0][0].request.profile.must_haves).toEqual(['desk'])
  await act(() => result.current.generate(undefined, 'redesign'))
  const retry = vi.mocked(planRoom).mock.calls[2][0]
  expect(retry.wishes).not.toContain('Add a chair')
  expect(retry.profile.must_haves).toEqual(['desk'])
  expect(retry.previous).toBeUndefined()
})
