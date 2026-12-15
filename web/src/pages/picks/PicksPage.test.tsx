import { useState } from 'react'
import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import PicksPage from './PicksPage'
import { createPicks, type Pick } from './picks'

function Demo({ initial = createPicks() }: { initial?: Pick[] }) {
  const [picks, setPicks] = useState(initial)
  return <PicksPage picks={picks} onChange={setPicks} />
}

beforeEach(() => vi.useFakeTimers())
afterEach(() => { cleanup(); vi.useRealTimers() })

test('offers every supplied colour, records the chosen variant and likes only once', () => {
  const picks = createPicks()
  picks[0].product = { ...picks[0].product, variants: [
    ...picks[0].product.variants, { id: 'blue', name: 'Blue', color: '#335577' },
  ] }
  render(<Demo initial={picks} />)
  const card = within(screen.getByRole('article', { name: 'Lounge chair' }))
  expect(card.getAllByRole('radio')).toHaveLength(4)
  fireEvent.click(card.getByRole('radio', { name: 'Blue' }))
  fireEvent.click(card.getByRole('button', { name: 'Like · Lounge chair' }))
  fireEvent.click(card.getByRole('button', { name: 'Like · Lounge chair' }))
  expect(card.getByRole('status')).toHaveTextContent('Lounge chair liked.')
  expect(screen.getByText('1 of 2 liked')).toBeInTheDocument()
  act(() => vi.advanceTimersByTime(800))
  expect(card.getByRole('status')).toHaveTextContent('Added to your picks · Blue')
  expect(card.getByLabelText('Liked')).toBeInTheDocument()
  expect(card.getByRole('radio', { name: 'Blue' })).toBeChecked()
})

test('keeps Pass feedback for 1.5 seconds, resists rapid votes and replaces only once', () => {
  render(<Demo />)
  let card = within(screen.getByRole('article', { name: 'Lounge chair' }))
  const pass = card.getByRole('button', { name: 'Pass · Lounge chair' })
  fireEvent.click(pass)
  fireEvent.click(pass)
  expect(pass).toBeDisabled()
  expect(card.getByRole('button', { name: 'Like · Lounge chair' })).toBeDisabled()
  act(() => vi.advanceTimersByTime(1499))
  expect(screen.queryByRole('article', { name: 'Dining chair' })).not.toBeInTheDocument()
  act(() => vi.advanceTimersByTime(1))
  card = within(screen.getByRole('article', { name: 'Dining chair' }))
  expect(card.queryByLabelText('Passed')).not.toBeInTheDocument()
  expect(card.getByRole('radio', { name: 'Oak' })).toBeChecked()
  expect(card.getAllByRole('radio')).toHaveLength(2)
  fireEvent.click(card.getByRole('button', { name: 'Pass · Dining chair' }))
  act(() => vi.advanceTimersByTime(1500))
  expect(card.getByRole('status')).toHaveTextContent('No more suggestions')
  expect(card.getByLabelText('Passed')).toBeInTheDocument()
  expect(card.getByRole('button', { name: 'Like · Dining chair' })).toBeDisabled()
  expect(screen.getByRole('article', { name: 'Open shelf' })).toBeInTheDocument()
  expect(screen.getByText('0 of 2 liked')).toBeInTheDocument()
})

test('handles unavailable replacements, no variants and an empty source', () => {
  const pick = createPicks()[0]
  pick.replacement = undefined
  pick.product = { ...pick.product, variants: [] }
  const { unmount } = render(<Demo initial={[pick]} />)
  expect(screen.getByText('No colour variants supplied.')).toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Pass · Lounge chair' }))
  act(() => vi.advanceTimersByTime(1500))
  expect(screen.getByText('Passed. No more suggestions for this pick.')).toBeInTheDocument()
  unmount()
  render(<Demo initial={[]} />)
  expect(screen.getByText('No suggestions available. You can continue without choosing.')).toBeInTheDocument()
})

test('cleans up feedback timers when leaving during a vote', () => {
  const { unmount } = render(<Demo />)
  fireEvent.click(screen.getByRole('button', { name: 'Pass · Lounge chair' }))
  unmount()
  expect(vi.getTimerCount()).toBe(0)
})

test('keeps choices usable with a failed image and tries a different variant image', () => {
  const pick = createPicks()[0]
  pick.product = { ...pick.product, variants: pick.product.variants.map((variant, index) =>
    index === 1 ? { ...variant, image: '/different-source.jpg' } : variant) }
  render(<Demo initial={[pick]} />)
  fireEvent.error(screen.getByRole('img'))
  expect(screen.queryByRole('img')).not.toBeInTheDocument()
  expect(screen.getByText('Illustration unavailable')).toBeInTheDocument()
  fireEvent.click(screen.getByRole('radio', { name: 'Charcoal' }))
  expect(screen.getByRole('img')).toHaveAttribute('src', '/different-source.jpg')
  expect(screen.getByRole('button', { name: 'Like · Lounge chair' })).toBeEnabled()
})

test('switches between style pills, room styles and furniture likes', () => {
  const onStyle = vi.fn()
  render(<PicksPage picks={createPicks()} onChange={vi.fn()} style="Minimal" onStyle={onStyle} />)
  const modes = screen.getByRole('group', { name: 'Picks mode' })
  expect(within(modes).getByRole('button', { name: 'Furniture likes' })).toHaveAttribute('aria-pressed', 'true')
  expect(screen.getByRole('article', { name: 'Lounge chair' })).toBeInTheDocument()

  fireEvent.click(within(modes).getByRole('button', { name: 'Style pills' }))
  expect(screen.queryByRole('article', { name: 'Lounge chair' })).not.toBeInTheDocument()
  const styles = screen.getByRole('group', { name: 'Room style' })
  expect(within(styles).getByRole('button', { name: 'Minimal' })).toHaveAttribute('aria-pressed', 'true')
  fireEvent.click(within(styles).getByRole('button', { name: 'Industrial' }))
  expect(onStyle).toHaveBeenCalledWith('Industrial')

  fireEvent.click(within(modes).getByRole('button', { name: 'Room styles' }))
  expect(screen.getByText('Room style inspiration photos are not available yet.')).toBeInTheDocument()
  expect(screen.queryByRole('group', { name: 'Room style' })).not.toBeInTheDocument()
})
