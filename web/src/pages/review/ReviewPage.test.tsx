/// <reference types="node" />
import { webcrypto } from 'node:crypto'
import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import type { Plan } from '../../../../schema/ts/roomcraft'
import { createRoom } from '../plan/model/sample'
import { reviewInputHash, reviewIssue } from './review'
import ReviewPage from './ReviewPage'

const room = createRoom(false)
// Test-only checker output, never installed in the app or claimed as measured evidence.
function fixture(): Plan {
  return {
    schema_version: '1.0', id: 'test_plan', room_id: room.id, room_revision: 1,
    catalogue_snapshot: 'unit-test-only', budget_cents: 50000,
    items: [{ id: 'desk', source: 'catalogue', product_id: 'test_desk', role: 'must_have', priority: 1,
      snapshot: { w_cm: 160, d_cm: 74, height_cm: 75, front_clearance_cm: 0, price_cents: 19999, delivery_fee_cents: 499, price_checked_at: '2026-12-01' } }],
    placements: [{ item: 'desk', x_cm: 20, y_cm: 30, rotation: 90 }],
    verification: { passed: true, checker_version: 'unit-test-only', checked_at: '2026-12-01T10:00:00Z', total_cents: 20498,
      // Produced independently with roomcraft_schema.compute_input_hash (Python).
      input_hash: 'sha256:1372ef13a82333a88de77acfc0f28858a826a53c0b97d1db379a14d9a03c4cc3' },
  }
}

beforeEach(() => vi.stubGlobal('crypto', webcrypto))
afterEach(() => { cleanup(); vi.unstubAllGlobals(); vi.restoreAllMocks() })

test('matches the independent Python schema hash, including omitted defaults', async () => {
  const plan = fixture()
  expect(await reviewInputHash(plan, room)).toBe(plan.verification!.input_hash)
  expect(await reviewIssue(plan, room)).toBe('')
})

test('displays and prints the same snapshot with unrotated product dimensions and exact cents', async () => {
  const print = vi.spyOn(window, 'print').mockImplementation(() => {})
  render(<ReviewPage room={room} plan={fixture()} onBack={vi.fn()} />)
  const button = screen.getByRole('button', { name: 'Export PDF' })
  expect(button).toBeDisabled()
  await waitFor(() => expect(button).toBeEnabled())
  expect(screen.getByText('160 × 74 × 75 cm')).toBeInTheDocument()
  expect(screen.getByText('390 × 325 cm')).toBeInTheDocument()
  expect(screen.getByText('250 cm')).toBeInTheDocument()
  expect(screen.getAllByText('199,99 €')).toHaveLength(2)
  expect(screen.getAllByText('4,99 €')).toHaveLength(2)
  expect(screen.getByText('204,98 €')).toBeInTheDocument()
  expect(screen.getByText('500,00 €')).toBeInTheDocument()
  expect(screen.getByText('x 20, y 30 cm · 90°')).toBeInTheDocument()
  fireEvent.click(button)
  expect(print).toHaveBeenCalledOnce()
})

test.each(['missing', 'failed', 'stale', 'total', 'placement'])('blocks final content and PDF for a %s result', async kind => {
  const plan = fixture()
  if (kind === 'missing') plan.verification = null
  if (kind === 'failed') plan.verification!.passed = false
  if (kind === 'stale') plan.room_revision++
  if (kind === 'total') plan.verification!.total_cents++
  if (kind === 'placement') plan.placements = []
  const back = vi.fn(), print = vi.spyOn(window, 'print').mockImplementation(() => {})
  render(<ReviewPage room={room} plan={plan} onBack={back} />)
  await waitFor(() => expect(screen.getByRole('status')).not.toHaveTextContent('Checking the plan…'))
  expect(screen.getByRole('button', { name: 'Export PDF' })).toBeDisabled()
  expect(screen.queryByRole('table')).not.toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Export PDF' }))
  expect(print).not.toHaveBeenCalled()
  fireEvent.click(screen.getByRole('button', { name: 'Return to Furnish' }))
  expect(back).toHaveBeenCalledOnce()
})

test.each(['room', 'price', 'pin', 'budget', 'catalogue', 'move'])('rejects a changed %s even with the same room revision', async kind => {
  const changedRoom = structuredClone(room), plan = fixture()
  const item = plan.items[0]
  if (item.source !== 'catalogue') throw new Error('Test fixture needs a catalogue item')
  if (kind === 'room') changedRoom.ceiling_height_cm++
  if (kind === 'price') item.snapshot.price_cents++
  if (kind === 'pin') item.pinned = true
  if (kind === 'budget') plan.budget_cents++
  if (kind === 'catalogue') plan.catalogue_snapshot = 'other'
  if (kind === 'move') plan.placements![0].x_cm++
  expect(await reviewIssue(plan, changedRoom)).toContain('has changed')
})

test('removes a previously visible result immediately when the room changes', async () => {
  const plan = fixture(), onBack = vi.fn()
  const { rerender } = render(<ReviewPage room={room} plan={plan} onBack={onBack} />)
  await screen.findByRole('table')
  rerender(<ReviewPage room={{ ...room, ceiling_height_cm: 260 }} plan={plan} onBack={onBack} />)
  expect(screen.queryByRole('table')).not.toBeInTheDocument()
  expect(screen.getByRole('button', { name: 'Export PDF' })).toBeDisabled()
  await waitFor(() => expect(screen.getByRole('status')).toHaveTextContent('has changed'))
})

test('fails closed when the browser cannot calculate freshness', async () => {
  vi.stubGlobal('crypto', { subtle: { digest: () => Promise.reject(new Error('unavailable')) } })
  render(<ReviewPage room={room} plan={fixture()} onBack={vi.fn()} />)
  await waitFor(() => expect(screen.getByRole('status')).toHaveTextContent('could not be checked'))
  expect(screen.queryByRole('table')).not.toBeInTheDocument()
})

test('a late successful check cannot restore an older plan', async () => {
  const plan = fixture()
  const bytes = Uint8Array.from(plan.verification!.input_hash.slice(7).match(/../g)!, pair => parseInt(pair, 16))
  let release = () => {}
  vi.spyOn(webcrypto.subtle, 'digest').mockImplementationOnce(() => new Promise(resolve => { release = () => resolve(bytes.buffer) }))
  const { rerender } = render(<ReviewPage room={room} plan={plan} onBack={vi.fn()} />)
  rerender(<ReviewPage room={{ ...room, revision: 2 }} plan={plan} onBack={vi.fn()} />)
  await waitFor(() => expect(screen.getByRole('status')).toHaveTextContent('has changed'))
  await act(async () => { release() })
  await waitFor(() => expect(screen.getByRole('button', { name: 'Export PDF' })).toBeDisabled())
  expect(screen.queryByRole('table')).not.toBeInTheDocument()
})
