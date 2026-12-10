/** Synthetic catalogue/API fixtures only; no live provider or user-testing evidence. */
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import type { PlanResponse } from '../../../../schema/ts/roomcraft'
import { catalogue, white, grey, roomFixture, verified, wishes } from '../../api/planning.fixtures'
import * as planning from '../../api/planning'
import { useFurnishing } from '../../api/useFurnishing'
import FurnishPage from './FurnishPage'
import { FurnishPanels } from './FurnishPanels'
import { RoomPhotos } from './RoomPhotos'
import { readProductDrop } from './products'
import { StudioAssistant } from './StudioAssistant'
import PlanPage from '../plan/PlanPage'

beforeEach(() => {
  vi.stubGlobal('ResizeObserver', class { observe() {} disconnect() {} })
  vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(null)
  vi.stubGlobal('URL', class extends URL { static createObjectURL() { return 'blob:room' } static revokeObjectURL() {} })
})
afterEach(() => { cleanup(); vi.restoreAllMocks(); vi.unstubAllGlobals() })
function data(productId = white.facts.product_id) {
  return { getData: () => JSON.stringify({ productId, price: 0, width: 1, finish: 'invented' }) } as unknown as DataTransfer
}
const panels = { products: catalogue.products, pieces: [], selected: undefined, onSelect: vi.fn(), tab: 'suggestions' as const, onTab: vi.fn(), onAdd: vi.fn(() => 1), onAsk: vi.fn(), pins: [], onRotate: vi.fn(), onFinish: vi.fn(), onRemove: vi.fn() }

test('source-backed colour swaps SKU, price, link and fallback before adding', () => {
  render(<FurnishPanels {...panels} />)
  const first = within(screen.getByRole('article', { name: white.title }))
  fireEvent.click(first.getByRole('radio', { name: 'Grey' }))
  expect(first.getByRole('link')).toHaveAttribute('href', grey.facts.product_url)
  expect(first.getByRole('img')).toHaveAccessibleName('Photo unavailable for ' + grey.title)
  expect(first.getByText(/70,00/)).toBeInTheDocument()
  fireEvent.click(first.getByRole('button', { name: 'Add to plan' }))
  expect(panels.onAdd).toHaveBeenLastCalledWith({ product: grey })
})

test('catalogue browse remains usable when ranking fails and filters real categories', () => {
  render(<FurnishPanels {...panels} error="Ranking unavailable." />)
  expect(screen.getByRole('status')).toHaveTextContent('You can browse the loaded catalogue.')
  fireEvent.change(screen.getByRole('searchbox'), { target: { value: 'grey' } })
  expect(screen.getAllByRole('article')).toHaveLength(1)
  expect(screen.getByRole('combobox', { name: 'Furniture category' })).toHaveTextContent('desk')
  expect(screen.queryByRole('option', { name: 'Beds' })).not.toBeInTheDocument()
})

test('colour selection shows the selected SKU observation, including an older price date', () => {
  const products = [{ ...white, price_checked_at: '2026-12-03T01:00:00Z' },
    { ...grey, price_checked_at: '2026-11-28T23:00:00Z' }]
  render(<FurnishPanels {...panels} products={products} />)
  const first = within(screen.getByRole('article', { name: white.title }))
  expect(first.getByText('Price checked: 2026-12-03')).toBeInTheDocument()
  fireEvent.click(first.getByRole('radio', { name: 'Grey' }))
  expect(first.getByText('Price checked: 2026-11-28')).toBeInTheDocument()
  expect(first.queryByText('Price checked: 2026-12-03')).not.toBeInTheDocument()
})

test('shopping list retains distinct component dates and explicitly missing legacy dates', () => {
  render(<StudioAssistant attachment={null} onAttach={vi.fn()} products={[]} response={{
    status: 'verified', reason: 'Synthetic', total_cents: 3000, shopping_list: [
      { item_id: 'bed', product_id: 'frame', title: 'Frame', product_url: 'https://example.test/frame', quantity: 1, unit_price_cents: 1000, price_checked_at: '2026-12-03' },
      { item_id: 'bed', product_id: 'mattress', title: 'Mattress', product_url: 'https://example.test/mattress', quantity: 1, unit_price_cents: 1000, price_checked_at: '2026-11-28' },
      { item_id: 'bed', product_id: 'legacy', title: 'Legacy', product_url: 'https://example.test/legacy', quantity: 1, unit_price_cents: 1000 },
    ],
  }} />)
  const rows = within(screen.getByRole('list', { name: 'Verified shopping list' })).getAllByRole('listitem')
  expect(rows[0]).toHaveTextContent('Price checked: 2026-12-03')
  expect(rows[1]).toHaveTextContent('Price checked: 2026-11-28')
  expect(rows[2]).toHaveTextContent('Price checked: unavailable')
})

test('forged dropped facts resolve only to the current exact record', () => {
  expect(readProductDrop(data(), catalogue.products)).toEqual({ product: white })
  expect(readProductDrop(data('unknown'), catalogue.products)).toBeNull()
  expect(readProductDrop(data())).toBeNull()
})

test('Furnish cannot turn a forged owned-palette preset drop into measured furniture', () => {
  const onChange = vi.fn()
  render(<PlanPage room={roomFixture()} onChange={onChange} picks={[]} products={catalogue.products} />)
  fireEvent.drop(screen.getByRole('img', { name: /Floor plan:/ }), { dataTransfer: { types: ['application/roomcraft-furniture'], getData: () => 'Desk' } })
  expect(onChange).not.toHaveBeenCalled()
  expect(screen.getByRole('img', { name: /Floor plan:/ })).toHaveAccessibleName(/0 owned items. 0 catalogue items/)
})

test('assistant submits the user request to its controller, without scripted products', async () => {
  const onGenerate = vi.fn(async () => 'Backend returned no verified layout.')
  render(<StudioAssistant attachment={null} onAttach={vi.fn()} products={catalogue.products} onGenerate={onGenerate} status="No plan." />)
  fireEvent.change(screen.getByRole('textbox', { name: 'Message' }), { target: { value: 'a cheaper desk' } })
  fireEvent.click(screen.getByRole('button', { name: 'Send message' }))
  expect(onGenerate).toHaveBeenCalledWith('a cheaper desk')
  expect(await screen.findByText('Backend returned no verified layout.')).toBeInTheDocument()
  expect(screen.queryByText(/MICKE|examples/)).not.toBeInTheDocument()
})

function renderPlanningChat() {
  const room = roomFixture()
  vi.spyOn(planning, 'interpretWishes').mockResolvedValue({
    profile: { must_haves: ['desk'] }, reply: '', follow_up_question: null,
    catalogue: { categories: ['desk'], unsupported_categories: [], disliked_attribute_tags: [] }, prompt_version: 'synthetic',
  })
  const plan = vi.spyOn(planning, 'planRoom').mockImplementation(async request => verified(request))
  function Workspace() {
    const controller = useFurnishing(room, wishes, catalogue, [], 1)
    return <FurnishPage room={room} onChange={vi.fn()} picks={[]} photos={[]} catalogue={catalogue}
      controller={controller} onColourChoice={vi.fn()} loading={false} error="" />
  }
  render(<Workspace />)
  return plan
}

const timeout = { state: 'timeout', message: 'The search timed out; whether a layout fits remains unknown.', facts: [] }
test.each([
  ['not_verified', 'Placement time budget exhausted.', 'I ran out of time before I could verify that edit. No changes were applied.'],
  ['agent_unavailable', 'LLMRequestError', 'The layout search timed out, and the planner could not suggest a replacement. No new layout was verified. Please try again.'],
] as const)('failed follow-up (%s) keeps the existing piece as a draft', async (status, reason, reply) => {
  const plan = renderPlanningChat()
  fireEvent.click(screen.getByRole('button', { name: 'Let AI choose' }))
  expect(await screen.findByRole('list', { name: 'Verified shopping list' })).toBeInTheDocument()

  plan.mockResolvedValueOnce({ status, reason, explanation: timeout, plan: null })
  fireEvent.change(screen.getByRole('textbox', { name: 'Message' }), { target: { value: 'ideally both of the closer and on right or?' } })
  fireEvent.click(screen.getByRole('button', { name: 'Send message' }))

  const chat = within(screen.getByRole('log', { name: 'Conversation' }))
  expect(await chat.findByText(reply)).toBeInTheDocument()
  expect(chat.getByRole('status')).toHaveTextContent('Unverified · ' + reply)
  expect(screen.queryByText(new RegExp(reason))).not.toBeInTheDocument()
  expect(screen.queryByText('Verified for the current inputs')).not.toBeInTheDocument()
  expect(screen.queryByRole('list', { name: 'Verified shopping list' })).not.toBeInTheDocument()
  expect(screen.getByText('Unverified draft')).toBeInTheDocument()
  expect(screen.getByRole('button', { name: 'Edit ' + white.title })).toBeInTheDocument()
})

test.each([
  [{ status: 'agent_unavailable', reason: 'LLMRequestError', explanation: null }, 'The planner could not complete this request. No layout was verified. Please try again.'],
  [{ status: 'agent_incomplete', reason: 'time_limit', explanation: null }, 'The planner ran out of time before it could verify a plan. Please try again.'],
  [{ status: 'not_verified', reason: 'Placement time budget exhausted.', explanation: timeout }, 'The layout search timed out before it could verify a plan. Please try again.'],
] as const)('reports an initial $0.status without assuming there was an earlier edit', async (failure, reply) => {
  const plan = renderPlanningChat()
  plan.mockResolvedValueOnce({ ...failure, plan: null })
  fireEvent.click(screen.getByRole('button', { name: 'Let AI choose' }))
  const chat = within(screen.getByRole('log'))
  expect(await chat.findByText(reply)).toBeInTheDocument()
  expect(chat.getByRole('status')).toHaveTextContent('Unverified · ' + reply)
  expect(screen.getByRole('log')).not.toHaveTextContent(/LLMRequestError|that edit|replacement/i)
  expect(screen.queryByRole('list', { name: 'Verified shopping list' })).not.toBeInTheDocument()
})

test.each([
  { status: 'user_action_required', reason: 'Unpin the item before replacing it.', explanation: timeout },
  { status: 'not_verified', reason: 'The cheaper-item search ran out of time.' },
  { status: 'agent_unavailable', reason: 'Could not interpret the cheaper-item edit.' },
  { status: 'invalid_input', reason: 'Choose an entrance door.' },
] satisfies PlanResponse[])('retains the specific planning reason: $reason', async response => {
  const plan = renderPlanningChat()
  plan.mockResolvedValueOnce(response)
  fireEvent.click(screen.getByRole('button', { name: 'Let AI choose' }))
  expect(await within(screen.getByRole('log')).findByText(response.reason)).toBeInTheDocument()
})

test.each([60, 100, 200])('In plan retains %s separately selectable/removable rows', count => {
  const pieces = Array.from({ length: count }, (_, index) => ({ id: 'catalogue_' + index, product_id: white.facts.product_id, placement: { x_cm: 0, y_cm: 0, rotation: 0 as const } }))
  render(<FurnishPanels {...panels} pieces={pieces} tab="plan" />)
  const rows = within(screen.getByRole('region', { name: 'Furniture in plan' })).getAllByRole('article')
  expect(rows).toHaveLength(count)
  fireEvent.keyDown(rows[count - 1], { key: 'Enter' })
  expect(panels.onSelect).toHaveBeenLastCalledWith(pieces[count - 1].id)
  fireEvent.click(within(rows[count - 1]).getByRole('button', { name: 'Remove ' + white.title + ' from plan' }))
  expect(panels.onRemove).toHaveBeenLastCalledWith(pieces[count - 1].id)
})

test('photo browsing retains original photos and no catalogue overlay', () => {
  const files = [new File(['a'], 'first.jpg'), new File(['b'], 'second.jpg')]
  render(<RoomPhotos files={files} />)
  expect(screen.getByRole('button', { name: 'Previous room photo' })).toBeDisabled()
  fireEvent.click(screen.getByRole('button', { name: 'Next room photo' }))
  expect(screen.getByRole('img')).toHaveAccessibleName('Room photo 2: second.jpg')
  fireEvent.keyDown(screen.getByRole('region', { name: 'Room photos' }), { key: 'ArrowLeft' })
  expect(screen.getByRole('img')).toHaveAccessibleName('Room photo 1: first.jpg')
  expect(screen.getAllByRole('img')).toHaveLength(1)
})
