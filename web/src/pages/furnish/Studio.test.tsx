import { useState } from 'react'
/** Synthetic catalogue/API fixtures only; no live provider or user-testing evidence. */
import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { catalogue, white, grey, roomFixture, verified, wishes } from '../../api/planning.fixtures'
import * as planning from '../../api/planning'
import { useFurnishing, type Reply } from '../../api/useFurnishing'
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
  const onGenerate = vi.fn(async () => ({ kind: 'system' as const, text: 'Backend returned no verified layout.' }))
  render(<StudioAssistant attachment={null} onAttach={vi.fn()} products={catalogue.products} onGenerate={onGenerate} status="No plan." />)
  fireEvent.change(screen.getByRole('textbox', { name: 'Message' }), { target: { value: 'a cheaper desk' } })
  fireEvent.click(screen.getByRole('button', { name: 'Send message' }))
  expect(onGenerate).toHaveBeenCalledWith('a cheaper desk')
  expect(await screen.findByText('Backend returned no verified layout.')).toBeInTheDocument()
  expect(screen.queryByText(/MICKE|examples/)).not.toBeInTheDocument()
})

test('progress follows the latest message and blocks duplicate requests until the reply', async () => {
  let finish!: (reply: Reply) => void
  const onGenerate = vi.fn(() => new Promise<Reply>(resolve => { finish = resolve }))
  render(<StudioAssistant attachment={null} onAttach={vi.fn()} products={[]} onGenerate={onGenerate} />)
  const choose = screen.getByRole('button', { name: 'Let AI choose' })
  const log = screen.getByRole('log', { name: 'Conversation' })
  const input = screen.getByRole('textbox', { name: 'Message' })
  const send = screen.getByRole('button', { name: 'Send message' })
  fireEvent.click(choose)
  expect(log).toHaveAttribute('aria-busy', 'true')
  expect(log.lastElementChild).toHaveTextContent('Planning your room…')
  expect(log.lastElementChild).toHaveAttribute('aria-hidden', 'true')
  const announcement = screen.getByText('Thinking…')
  expect(announcement).toHaveAttribute('role', 'status')
  expect(log).not.toContainElement(announcement)
  expect(choose).toBeDisabled()
  fireEvent.change(input, { target: { value: 'add a lamp' } })
  expect(send).toBeDisabled()
  fireEvent.keyDown(input, { key: 'Enter' })
  expect(onGenerate).toHaveBeenCalledTimes(1)
  await act(async () => { finish({ kind: 'assistant', text: 'Layout ready.' }) })
  expect(log.lastElementChild).toHaveTextContent('Layout ready.')
  expect(log).toHaveAttribute('aria-busy', 'false')
  expect(announcement).toBeEmptyDOMElement()
  expect(screen.queryByText('Planning your room…')).not.toBeInTheDocument()
  expect(input).toHaveValue('add a lamp')
  expect(send).toBeEnabled()
})

test('a rejected chat request clears progress and allows a retry after a System notice', async () => {
  const onGenerate = vi.fn().mockRejectedValueOnce(new Error('private details')).mockResolvedValueOnce(null)
  render(<StudioAssistant attachment={null} onAttach={vi.fn()} products={[]} onGenerate={onGenerate} />)
  const input = screen.getByRole('textbox', { name: 'Message' })
  fireEvent.change(input, { target: { value: 'move the desk' } })
  fireEvent.keyDown(input, { key: 'Enter' })
  const notice = await screen.findByText('The assistant is unavailable. Please try again.')
  expect(notice.closest('.studio-notice')).toHaveTextContent(/^System/)
  expect(screen.queryByText('private details')).not.toBeInTheDocument()
  expect(screen.queryByText('Thinking…')).not.toBeInTheDocument()
  const choose = screen.getByRole('button', { name: 'Let AI choose' })
  expect(choose).toBeEnabled()
  await act(async () => { fireEvent.click(choose) })
  expect(onGenerate).toHaveBeenCalledTimes(2)
  expect(screen.getByRole('log')).toHaveAttribute('aria-busy', 'false')
  expect(screen.queryByText('Planning your room…')).not.toBeInTheDocument()
})

test('manual draft checks disable requests without announcing chat progress', () => {
  render(<StudioAssistant attachment={null} onAttach={vi.fn()} products={[]} onGenerate={vi.fn()} pending status="Checking this draft…" />)
  expect(screen.getByRole('button', { name: 'Let AI choose' })).toBeDisabled()
  expect(screen.getByRole('log')).toHaveAttribute('aria-busy', 'false')
  expect(screen.queryByText('Thinking…')).not.toBeInTheDocument()
  expect(screen.queryByText('Planning your room…')).not.toBeInTheDocument()
})

test('a failed request appears as a System notice with collapsed technical details', async () => {
  const onGenerate = vi.fn(async () => ({ kind: 'system' as const, text: 'The assistant is unavailable right now. Try again later.', details: 'HTTP 503 · reading wishes · The language model is not configured.' }))
  render(<StudioAssistant attachment={null} onAttach={vi.fn()} products={catalogue.products} onGenerate={onGenerate} status="No plan." />)
  fireEvent.change(screen.getByRole('textbox', { name: 'Message' }), { target: { value: 'hey' } })
  fireEvent.click(screen.getByRole('button', { name: 'Send message' }))
  const notice = (await screen.findByText('The assistant is unavailable right now. Try again later.')).closest('.studio-notice')!
  expect(notice).toHaveTextContent(/^System/)
  expect(within(notice as HTMLElement).getByText('Technical details')).toBeInTheDocument()
  expect(notice.querySelector('details')).not.toHaveAttribute('open')
  expect(notice).toHaveTextContent('HTTP 503 · reading wishes · The language model is not configured.')
  expect(screen.getAllByText('RoomCraft')).toHaveLength(1)
})

test('a timed-out edit keeps the last verified plan, whose inputs are unchanged', async () => {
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
  fireEvent.click(screen.getByRole('button', { name: 'Let AI choose' }))
  expect(await screen.findByRole('list', { name: 'Verified shopping list' })).toBeInTheDocument()

  plan.mockResolvedValueOnce({ status: 'not_verified', reason: 'Placement time budget exhausted.',
    explanation: { state: 'timeout', message: 'Fit remains unknown.', facts: [] }, plan: null })
  fireEvent.change(screen.getByRole('textbox', { name: 'Message' }), { target: { value: 'Move the desk to the right.' } })
  fireEvent.click(screen.getByRole('button', { name: 'Send message' }))
  expect(screen.getByText('Verification pending')).toBeInTheDocument()
  expect(screen.queryByRole('list', { name: 'Verified shopping list' })).not.toBeInTheDocument()

  const chat = within(screen.getByRole('log', { name: 'Conversation' }))
  const reply = await chat.findByText(/^The planner ran out of time before it could verify your edit.*furniture hasn’t changed/i)
  expect(chat.getByRole('status')).toHaveTextContent('Verified for the current inputs · ' + reply.textContent)
  // ROO-138 review: a failure is a System notice, not an answer in an assistant bubble.
  expect(reply.closest('.studio-notice')).toHaveTextContent(/^System/)
  expect(reply.closest('.studio-message')).toBeNull()
  expect(screen.getByRole('list', { name: 'Verified shopping list' })).toBeInTheDocument()
  expect(screen.queryByText('Unverified draft')).not.toBeInTheDocument()
  expect(screen.getByRole('button', { name: 'Edit ' + white.title })).toBeInTheDocument()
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


test('catalogue draft history works without changing the measured revision and respects current pins', () => {
  function Editor() {
    const [room, setRoom] = useState(() => ({ ...roomFixture(), owned_items: [{
      id: 'catalogue_piece', product_id: white.facts.product_id, label: white.title,
      w_cm: 40, d_cm: 40, height_cm: 60, mode: 'fixed' as const,
      placement: { x_cm: 100, y_cm: 100, rotation: 0 as const },
    }] }))
    const [pins, setPins] = useState<string[]>([])
    return <PlanPage room={room} onChange={next => setRoom({ ...next, revision: room.revision } as typeof room)} picks={[]}
      products={catalogue.products} pieces={[{ id: 'catalogue_piece', product_id: white.facts.product_id }]}
      pins={pins} onPin={id => setPins(pins.length ? [] : [id])} />
  }
  render(<Editor />)
  fireEvent.click(screen.getByRole('button', { name: 'Edit ' + white.title }))
  const canvas = screen.getByRole('img', { name: /Floor plan:/ })
  fireEvent.keyDown(canvas, { key: 'ArrowRight' })
  expect(screen.getByRole('button', { name: 'Undo' })).toBeEnabled()
  fireEvent.click(screen.getByRole('button', { name: 'Undo' }))
  expect(screen.getByRole('button', { name: 'Redo' })).toBeEnabled()
  fireEvent.click(screen.getByRole('button', { name: 'Keep in place' }))
  fireEvent.click(screen.getByRole('button', { name: 'Redo' }))
  expect(screen.getByRole('alert')).toHaveTextContent('Allow moving')
})

test('assistant keeps the last verified rationale after a manual edit', () => {
  const design_rationale = 'The desk uses daylight from the window.'
  const response = { status: 'verified' as const, reason: 'Verified.', total_cents: 0, shopping_list: [], design_rationale }
  const props = { attachment: null, onAttach: vi.fn(), products: catalogue.products }
  const { rerender } = render(<StudioAssistant {...props} response={{ ...response, status: 'not_verified' }} />)
  const chat = within(screen.getByRole('log', { name: 'Conversation' }))
  expect(chat.queryByText(design_rationale)).not.toBeInTheDocument()

  rerender(<StudioAssistant {...props} response={response} />)
  expect(chat.getByText('Design rationale')).toBeInTheDocument()
  expect(chat.getByText(design_rationale)).toBeInTheDocument()

  rerender(<StudioAssistant {...props} response={{ ...response, design_rationale: null }} />)
  expect(chat.getByText('Previous design rationale')).toBeInTheDocument()
  expect(chat.getByText(design_rationale)).toBeInTheDocument()
})
