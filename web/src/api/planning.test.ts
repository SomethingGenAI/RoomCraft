/** Offline HTTP-boundary tests, with authored responses only. */
import { afterEach, expect, test, vi } from 'vitest'
import { checkPlan, interpretWishes, planRoom } from './planning'
import { roomFixture, verified } from './planning.fixtures'
import type { PlanRequest } from '../../../schema/ts/roomcraft'
const request: PlanRequest = { room: roomFixture(), profile: { must_haves: ['desk'] }, wishes: ['A desk'], budget_cents: 50000, destination: { postal_code: '80331' } }
afterEach(() => vi.unstubAllGlobals())
test('uses the shared intake and plan routes with JSON user input', async () => {
  const fetch = vi.fn().mockResolvedValue({ ok: true, json: async () => verified(request) })
  vi.stubGlobal('fetch', fetch)
  await interpretWishes({ wishes: ['A desk'], must_have: ['desk'] })
  await planRoom(request)
  expect(fetch.mock.calls.map(call => call[0])).toEqual(['/api/intake/messages', '/api/plans'])
  const body = JSON.parse(fetch.mock.calls[1][1].body)
  expect(body).toEqual(request)
  expect(body.room.owned_items).toEqual([])
})
test('manual check uses the deterministic route and sends IDs/positions only', async () => {
  const fetch = vi.fn().mockResolvedValue({ ok: true, json: async () => verified(request) })
  vi.stubGlobal('fetch', fetch)
  const candidate = { id: 'plan', room_id: request.room.id, room_revision: request.room.revision, items: [], placements: [] }
  await checkPlan({ request, candidate })
  expect(fetch.mock.calls[0][0]).toBe('/api/plans/check')
  expect(JSON.parse(fetch.mock.calls[0][1].body)).toEqual({ request, candidate })
})
test.each([503, 429, 422])('HTTP %s cannot become a synthetic success', async status => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false, status, json: async () => ({ detail: 'Synthetic backend refusal.' }) }))
  await expect(planRoom(request)).rejects.toThrow('Synthetic backend refusal.')
})

test('network failures show the user that the planning server could not be reached', async () => {
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('NetworkError')))
  await expect(planRoom(request)).rejects.toThrow('RoomCraft could not reach the planning server')
})
