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

test('shows one suggestion at a time, records a colour, and advances after a like', () => {
  render(<Demo />)
  const card = within(screen.getByRole('article', { name: 'Lounge chair' }))
  expect(screen.queryByRole('article', { name: 'Open shelf' })).not.toBeInTheDocument()
  fireEvent.click(card.getByRole('radio', { name: 'Charcoal' }))
  expect(card.getByRole('radio', { name: 'Charcoal' })).toBeChecked()
  fireEvent.click(card.getByRole('button', { name: 'Like · Lounge chair' }))
  // The confirmation shows and blocks a second vote.
  fireEvent.click(card.getByRole('button', { name: 'Like · Lounge chair' }))
  expect(card.getByLabelText('Liked')).toBeInTheDocument()
  expect(card.getByRole('button', { name: 'Like · Lounge chair' })).toBeDisabled()
  act(() => vi.advanceTimersByTime(1500))
  expect(screen.getByRole('article', { name: 'Open shelf' })).toBeInTheDocument()
  expect(screen.queryByRole('article', { name: 'Lounge chair' })).not.toBeInTheDocument()
  expect(screen.getByText('1 liked')).toBeInTheDocument()
})

test('a dislike shows the replacement in place, then advances when none remain', () => {
  render(<Demo />)
  let card = within(screen.getByRole('article', { name: 'Lounge chair' }))
  fireEvent.click(card.getByRole('button', { name: 'Pass · Lounge chair' }))
  expect(card.getByLabelText('Passed')).toBeInTheDocument()
  act(() => vi.advanceTimersByTime(1499))
  expect(screen.queryByRole('article', { name: 'Dining chair' })).not.toBeInTheDocument()
  act(() => vi.advanceTimersByTime(1))
  card = within(screen.getByRole('article', { name: 'Dining chair' }))
  expect(screen.queryByRole('article', { name: 'Open shelf' })).not.toBeInTheDocument()
  fireEvent.click(card.getByRole('button', { name: 'Pass · Dining chair' }))
  act(() => vi.advanceTimersByTime(1500))
  expect(screen.getByRole('article', { name: 'Open shelf' })).toBeInTheDocument()
  expect(screen.getByText('0 liked')).toBeInTheDocument()
})

test('shows a done summary after voting on every suggestion', () => {
  render(<Demo />)
  fireEvent.click(screen.getByRole('button', { name: 'Like · Lounge chair' }))
  act(() => vi.advanceTimersByTime(1500))
  fireEvent.click(screen.getByRole('button', { name: 'Like · Open shelf' }))
  act(() => vi.advanceTimersByTime(1500))
  expect(screen.getByText(/been through your furniture suggestions/i)).toBeInTheDocument()
  expect(screen.getByText('2 likes saved for this room.')).toBeInTheDocument()
})

test('handles no variants, no replacement and an empty source', () => {
  const pick = createPicks()[0]
  pick.replacement = undefined
  pick.product = { ...pick.product, variants: [] }
  const { unmount } = render(<Demo initial={[pick]} />)
  expect(screen.getByText('No colour variants supplied.')).toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Pass · Lounge chair' }))
  act(() => vi.advanceTimersByTime(1500))
  expect(screen.getByText(/been through your furniture suggestions/i)).toBeInTheDocument()
  unmount()
  render(<Demo initial={[]} />)
  expect(screen.getByText('No suggestions available. You can continue without choosing.')).toBeInTheDocument()
})

test('cleans up the feedback timer when leaving during a vote', () => {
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
