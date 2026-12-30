/// <reference types="node" />
import { webcrypto } from 'node:crypto'
import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import type { Plan } from '../../../../schema/ts/roomcraft'
import { createRoom } from '../plan/model/sample'
import { reviewInputHash, reviewIssue } from './review'
import ReviewPage from './ReviewPage'
import { createReviewPdf } from './pdf'
const { savePdf } = vi.hoisted(() => ({ savePdf: vi.fn() }))
vi.mock('./pdf', () => ({ createReviewPdf: vi.fn(async () => ({ save: savePdf })) }))
import { studioProducts } from '../furnish/products.fixture'
import { draftItems, floorArea } from './preview'
import type { MockItem } from '../furnish/mocks'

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

beforeEach(() => {
  savePdf.mockClear()
  vi.mocked(createReviewPdf).mockClear()
  vi.spyOn(HTMLCanvasElement.prototype, 'toDataURL').mockReturnValue('data:image/png;base64,test')
  vi.stubGlobal('crypto', webcrypto)
  vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(null)
})
afterEach(() => { cleanup(); vi.unstubAllGlobals(); vi.restoreAllMocks() })

test('matches the independent Python schema hash, including omitted defaults', async () => {
  const plan = fixture()
  expect(await reviewInputHash(plan, room)).toBe(plan.verification!.input_hash)
  expect(await reviewIssue(plan, room)).toBe('')
})

test('downloads the same snapshot with unrotated product dimensions and exact cents', async () => {
  const print = vi.spyOn(window, 'print').mockImplementation(() => {})
  render(<ReviewPage room={room} plan={fixture()} onBack={vi.fn()} />)
  const button = screen.getByRole('button', { name: 'Export PDF' })
  expect(button).toBeDisabled()
  await waitFor(() => expect(button).toBeEnabled())
  expect(screen.getByText('160 × 74 × 75 cm')).toBeInTheDocument()
  expect(screen.getByText('390 × 325 cm')).toBeInTheDocument()
  expect(screen.getByText('250 cm')).toBeInTheDocument()
  expect(screen.getAllByText('199,99 €')).toHaveLength(2)
  expect(screen.getByText('4,99 €')).toBeInTheDocument()
  expect(screen.getAllByText('204,98 €')).toHaveLength(2)
  expect(screen.getByText(/500,00/)).toBeInTheDocument()
  expect(screen.getByText('x 20, y 30 cm · 90°')).toBeInTheDocument()
  fireEvent.click(button)
  await waitFor(() => expect(savePdf).toHaveBeenCalledOnce())
  expect(createReviewPdf).toHaveBeenCalledWith(expect.objectContaining({ total: 20498, budget: 50000, draft: false }))
  expect(print).not.toHaveBeenCalled()
  expect(screen.queryByText('Sample prices, not verified')).not.toBeInTheDocument()
  expect(screen.queryByText('(AI)')).not.toBeInTheDocument()
  expect(screen.getAllByText('(Demo)').length).toBeGreaterThan(0)
})

test('offers a top-right Back to Room Planning button that returns to the planning steps', () => {
  const back = vi.fn()
  render(<ReviewPage room={room} plan={fixture()} onBack={back} />)
  const button = screen.getByRole('button', { name: 'Back to Room Planning' })
  expect(button).toBeEnabled()
  fireEvent.click(button)
  expect(back).toHaveBeenCalledOnce()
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

function mockItem(productId: string, index = 0): MockItem {
  const product = studioProducts.find(product => product.id === productId)!
  return { id: `mock_${productId}`, product_id: productId, label: product.name, mode: 'place_anywhere',
    w_cm: product.preset.width, d_cm: product.preset.depth, height_cm: product.preset.height,
    placement: { x_cm: index * 100, y_cm: 0, rotation: 0 } }
}

test('adapts the requested draft, shopping list and over-budget total to current furniture', () => {
  const items = ['lagkapten', 'vadehavet', 'trappedal-shelf'].map(mockItem)
  const { rerender } = render(<ReviewPage room={room} mocks={{ items, pins: [] }} budgetCents={20000} onBack={vi.fn()} />)
  expect(screen.getByText('Sample prices, not verified')).toBeInTheDocument()
  expect(screen.queryByText('(AI)')).not.toBeInTheDocument()
  expect(screen.getAllByText('(Demo)').length).toBeGreaterThan(0)
  expect(screen.getAllByText('313,70 €')).toHaveLength(2)
  expect(screen.getByText('113,70 € over budget')).toBeInTheDocument()
  expect(screen.getByText('157% of budget')).toBeInTheDocument()
  expect(screen.getByText('12.68 m²')).toBeInTheDocument()
  expect(screen.queryByText(/new pieces to buy/)).not.toBeInTheDocument()
  expect(screen.getAllByRole('row')).toHaveLength(4)
  expect(screen.getAllByRole('link', { name: /View product/ })).toHaveLength(3)
  expect(screen.getAllByRole('button', { name: 'Export PDF' }).every(button => !button.hasAttribute('disabled'))).toBe(true)
  expect(screen.queryByText(/Checks passed/)).not.toBeInTheDocument()
  rerender(<ReviewPage room={room} mocks={{ items: [items[0]], pins: [] }} budgetCents={50000} onBack={vi.fn()} />)
  expect(screen.getAllByRole('row')).toHaveLength(2)
  expect(screen.queryByText('VADEHAVET')).not.toBeInTheDocument()
  expect(screen.getAllByText('79,80 €')).toHaveLength(2)
  rerender(<ReviewPage room={room} mocks={{ items: ['brimnes', 'vadehavet', 'ellinge'].map(mockItem), pins: [] }} budgetCents={45000} onBack={vi.fn()} />)
  expect(screen.getAllByText('474,90 €')).toHaveLength(2)
  expect(screen.getByText('24,90 € over budget')).toBeInTheDocument()
})

test('shows a plain budget and a valid meter for zero budget', () => {
  render(<ReviewPage room={room} mocks={{ items: [mockItem('lagkapten')], pins: [] }} budgetCents={0} onBack={vi.fn()} />)
  expect(screen.getByRole('meter')).toHaveAttribute('aria-valuemax', '7980')
  expect(screen.getByText('No budget set')).toBeInTheDocument()
  expect(screen.queryByRole('spinbutton')).not.toBeInTheDocument()
  expect(screen.getByRole('columnheader', { name: 'Seller' })).toBeInTheDocument()
  expect(screen.queryByText('Before you order')).not.toBeInTheDocument()
  expect(screen.queryByRole('button', { name: 'Back to Furnish' })).not.toBeInTheDocument()
})

test('both PDF buttons download directly, and a failed export can be retried', async () => {
  const print = vi.spyOn(window, 'print').mockImplementation(() => {})
  render(<ReviewPage room={room} mocks={{ items: [mockItem('lagkapten')], pins: [] }} onBack={vi.fn()} />)
  const buttons = screen.getAllByRole('button', { name: 'Export PDF' })
  expect(buttons).toHaveLength(2)
  vi.mocked(createReviewPdf).mockRejectedValueOnce(new Error('failed'))
  fireEvent.click(buttons[1])
  await screen.findByRole('alert')
  expect(savePdf).not.toHaveBeenCalled()
  fireEvent.click(buttons[1])
  await waitFor(() => expect(savePdf).toHaveBeenCalledOnce())
  fireEvent.click(buttons[0])
  await waitFor(() => expect(savePdf).toHaveBeenCalledTimes(2))
  expect(print).not.toHaveBeenCalled()
})

test('draft access never bypasses a supplied failed verification', async () => {
  const plan = fixture(); plan.verification!.passed = false
  render(<ReviewPage room={room} plan={plan} mocks={{ items: [mockItem('lagkapten')], pins: [] }} onBack={vi.fn()} />)
  await waitFor(() => expect(screen.getByRole('status')).toHaveTextContent('did not pass'))
  expect(screen.queryByRole('table')).not.toBeInTheDocument()
  expect(screen.getByRole('button', { name: 'Export PDF' })).toBeDisabled()
})

test('changing the selection during PDF generation prevents saving the old snapshot', async () => {
  let release = () => {}
  vi.mocked(createReviewPdf).mockImplementationOnce(() => new Promise(resolve => {
    release = () => resolve({ save: savePdf } as unknown as Awaited<ReturnType<typeof createReviewPdf>>)
  }))
  const props = { room, onBack: vi.fn(), mocks: { items: [mockItem('lagkapten')], pins: [] } }
  const { rerender } = render(<ReviewPage {...props} />)
  fireEvent.click(screen.getAllByRole('button', { name: 'Export PDF' })[0])
  await waitFor(() => expect(createReviewPdf).toHaveBeenCalledOnce())
  rerender(<ReviewPage {...props} mocks={{ items: [], pins: [] }} />)
  await act(async () => { release() })
  expect(savePdf).not.toHaveBeenCalled()
  expect(screen.getByRole('alert')).toHaveTextContent('could not be downloaded')
})

test('unknown mock prices stay unknown and owned furniture stays out of shopping totals', () => {
  const owned = createRoom(true)
  const unknown = { ...mockItem('micke'), product_id: 'unknown', w_cm: 160, d_cm: 74 }
  const rows = draftItems(owned, [unknown])
  expect(rows.filter(item => !item.owned)).toHaveLength(1)
  expect(rows.find(item => item.id === unknown.id)).toMatchObject({ unpriced: true, w_cm: 160, d_cm: 74 })
  expect(rows.filter(item => item.owned).every(item => item.price === 0)).toBe(true)
  expect(floorArea({ ...room, outline: [{x_cm:0,y_cm:0},{x_cm:400,y_cm:0},{x_cm:400,y_cm:200},{x_cm:200,y_cm:200},{x_cm:200,y_cm:400},{x_cm:0,y_cm:400}] })).toBe(12)
})

test('photo browsing and 3D placeholder leave the printable floor plan available', () => {
  vi.stubGlobal('URL', class extends URL {
    static createObjectURL(file: Blob) { return `blob:${(file as File).name}` }
    static revokeObjectURL() {}
  })
  render(<ReviewPage room={room} mocks={{ items: [], pins: [] }} photos={[new File(['a'], 'first.jpg'), new File(['b'], 'second.jpg')]} onBack={vi.fn()} />)
  fireEvent.click(screen.getByRole('button', { name: 'Photos' }))
  expect(screen.getByRole('img', { name: /Room photo 1/ })).toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Next room photo' }))
  expect(screen.getByRole('img', { name: /Room photo 2/ })).toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: '3D' }))
  expect(screen.getByRole('status')).toHaveTextContent('3D view will appear')
  expect(screen.getByRole('img', { name: /Room plan with 0/ })).toBeInTheDocument()
})
