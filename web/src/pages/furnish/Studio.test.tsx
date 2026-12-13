/** Synthetic catalogue/API fixtures only; no live provider or user-testing evidence. */
import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { catalogue, white, grey } from '../../api/planning.fixtures'
import { FurnishPanels } from './FurnishPanels'
import { RoomPhotos } from './RoomPhotos'
import { readProductDrop } from './products'
import { StudioAssistant } from './StudioAssistant'
import PlanPage from '../plan/PlanPage'
import { roomFixture } from '../../api/planning.fixtures'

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
  let resolveReply: (reply: string) => void = () => {}
  const onGenerate = vi.fn(() => new Promise<string>(resolve => { resolveReply = resolve }))
  render(<StudioAssistant attachment={null} onAttach={vi.fn()} products={catalogue.products} onGenerate={onGenerate} status="No plan." />)
  fireEvent.change(screen.getByRole('textbox', { name: 'Message' }), { target: { value: 'a cheaper desk' } })
  vi.useFakeTimers()
  try {
    fireEvent.click(screen.getByRole('button', { name: 'Send message' }))
    expect(screen.getByText('Planning your room…')).toBeInTheDocument()
    expect(screen.getByText('0:00')).toBeInTheDocument()
    for (const message of ['Putting your room together…', 'Putting your layout together…', 'Working on your request…', 'One moment…', 'Planning your room…']) {
      act(() => { vi.advanceTimersByTime(3_000) })
      expect(screen.getByText(message, { selector: 'p' })).toBeInTheDocument()
    }
    expect(screen.getByText('0:15')).toBeInTheDocument()
  } finally {
    vi.useRealTimers()
  }
  expect(onGenerate).toHaveBeenCalledWith('a cheaper desk')
  resolveReply('Backend returned no verified layout.')
  expect(await screen.findByText('Backend returned no verified layout.')).toBeInTheDocument()
  expect(screen.queryByText('Planning your room…')).not.toBeInTheDocument()
  expect(screen.queryByText('0:15')).not.toBeInTheDocument()
  expect(screen.queryByText(/MICKE|examples/)).not.toBeInTheDocument()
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
