import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { useState } from 'react'
import { afterEach, expect, test, vi } from 'vitest'
import IdeasPage from './IdeasPage'
import { createPicks } from '../picks/picks'
import { emptyWishes, MAX_WISHES, MAX_WISH_LENGTH, type WishesDraft } from './wishes'

afterEach(cleanup)

function Editor({ initial = emptyWishes() }: { initial?: WishesDraft }) {
  const [wishes, setWishes] = useState(initial)
  return <IdeasPage wishes={wishes} onChange={setWishes} />
}

function addWish(text: string) {
  fireEvent.change(screen.getByLabelText('Your room wish'), { target: { value: text } })
  const button = screen.getByRole('button', { name: 'Add wish' })
  button.focus()
  fireEvent.click(button)
}

test('emits stable category IDs when their display labels are selected', () => {
  const onChange = vi.fn()
  const wishes = emptyWishes()
  const { rerender } = render(<IdeasPage wishes={wishes} onChange={onChange} />)
  fireEvent.click(screen.getByRole('button', { name: 'Shelving' }))
  const withShelf = onChange.mock.lastCall![0]
  expect(withShelf.mustHave).toEqual(['shelf'])
  rerender(<IdeasPage wishes={withShelf} onChange={onChange} />)
  fireEvent.click(screen.getByRole('button', { name: 'Lighting' }))
  const withBoth = onChange.mock.lastCall![0]
  expect(withBoth.mustHave).toEqual(['shelf', 'lamp'])
  rerender(<IdeasPage wishes={withBoth} onChange={onChange} />)
  fireEvent.click(screen.getByRole('button', { name: 'Shelving' }))
  expect(onChange.mock.lastCall![0].mustHave).toEqual(['lamp'])
})

test('returns focus to the composer after adding a wish', () => {
  render(<Editor />)
  addWish('A quiet desk')
  expect(screen.getByLabelText('Your room wish')).toHaveFocus()
  expect(screen.getByLabelText('Your room wish')).toHaveValue('')
  expect(screen.getByRole('log')).toHaveTextContent('A quiet desk')
})

test('removing a wish moves focus to a neighbour, or the composer when none remain', () => {
  render(<Editor initial={{ ...emptyWishes(), messages: [
    { id: 'one', text: 'First' }, { id: 'two', text: 'Second' }, { id: 'three', text: 'Third' },
  ] }} />)
  const remove = (name: string) => {
    const button = screen.getByRole('button', { name })
    button.focus()
    fireEvent.click(button)
  }
  remove('Remove wish 2')
  expect(within(screen.getByRole('log')).getByText('Third').parentElement).toContainElement(document.activeElement as HTMLElement)
  remove('Remove wish 2')
  expect(screen.getByRole('button', { name: 'Remove wish 1' })).toHaveFocus()
  remove('Remove wish 1')
  expect(screen.getByLabelText('Your room wish')).toHaveFocus()
})

test('enforces wish length when a form is submitted, not only when typing', () => {
  const initial = { ...emptyWishes(), message: 'x'.repeat(MAX_WISH_LENGTH + 1) }
  render(<Editor initial={initial} />)
  fireEvent.submit(screen.getByRole('button', { name: 'Add wish' }).closest('form')!)
  expect(screen.queryByRole('button', { name: 'Remove wish 1' })).not.toBeInTheDocument()
  expect(screen.getByLabelText('Your room wish')).toHaveValue(initial.message)
  expect(screen.getByRole('status')).toHaveTextContent('Use up to 2000 characters.')
  const boundaryText = 'x'.repeat(MAX_WISH_LENGTH)
  addWish(boundaryText)
  expect(screen.getByRole('log').querySelector('p')?.textContent).toBe(boundaryText)
})

test('a direct form submission cannot bypass the full-list guard', () => {
  const messages = Array.from({ length: MAX_WISHES }, (_, index) => ({ id: String(index), text: `Wish ${index}` }))
  render(<Editor initial={{ ...emptyWishes(), messages, message: 'Keep this draft' }} />)
  fireEvent.submit(screen.getByRole('button', { name: 'Add wish' }).closest('form')!)
  expect(screen.getAllByRole('button', { name: /^Remove wish/ })).toHaveLength(MAX_WISHES)
  expect(screen.getByLabelText('Your room wish')).toHaveValue('Keep this draft')
  fireEvent.click(screen.getByRole('button', { name: 'Remove wish 10' }))
  fireEvent.click(screen.getByRole('button', { name: 'Add wish' }))
  expect(screen.getAllByRole('button', { name: /^Remove wish/ })).toHaveLength(MAX_WISHES)
  expect(screen.getByRole('log')).toHaveTextContent('Keep this draft')
})

test('style choice is exclusive while must-haves toggle independently', () => {
  render(<Editor />)
  fireEvent.click(screen.getByRole('button', { name: 'Minimal' }))
  fireEvent.click(screen.getByRole('button', { name: 'Cosy' }))
  expect(screen.getByRole('button', { name: 'Minimal' })).toHaveAttribute('aria-pressed', 'false')
  expect(screen.getByRole('button', { name: 'Cosy' })).toHaveAttribute('aria-pressed', 'true')
  fireEvent.click(screen.getByRole('button', { name: 'Shelving' }))
  fireEvent.click(screen.getByRole('button', { name: 'Lighting' }))
  fireEvent.click(screen.getByRole('button', { name: 'Shelving' }))
  expect(screen.getByRole('button', { name: 'Shelving' })).toHaveAttribute('aria-pressed', 'false')
  expect(screen.getByRole('button', { name: 'Lighting' })).toHaveAttribute('aria-pressed', 'true')
  expect(screen.getByRole('button', { name: 'Cosy' })).toHaveAttribute('aria-pressed', 'true')
})

test('ignores whitespace-only wishes and keeps text literal, including markup and line breaks', () => {
  render(<Editor />)
  const input = screen.getByLabelText('Your room wish')
  fireEvent.change(input, { target: { value: ' \n\t ' } })
  fireEvent.submit(screen.getByRole('button', { name: 'Add wish' }).closest('form')!)
  expect(screen.queryByRole('button', { name: 'Remove wish 1' })).not.toBeInTheDocument()
  addWish('  <img src=x onerror=alert(1)>\nWarm wood  ')
  const log = screen.getByRole('log')
  expect(log.querySelector('img')).toBeNull()
  expect(log.querySelector('p')?.textContent).toBe('<img src=x onerror=alert(1)>\nWarm wood')
})

test('switches the Room preferences view between style pills, room styles and furniture likes', () => {
  const onChange = vi.fn()
  render(<IdeasPage wishes={{ ...emptyWishes(), budget: '700', style: 'Minimal' }} onChange={onChange} picks={createPicks()} onPicksChange={vi.fn()} />)
  const modes = screen.getByRole('tablist', { name: 'Preferences view' })
  expect(within(modes).getByRole('tab', { name: 'Style pills' })).toHaveAttribute('aria-selected', 'true')
  expect(screen.queryByRole('article', { name: 'Lounge chair' })).not.toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Industrial' }))
  expect(onChange).toHaveBeenCalledWith(expect.objectContaining({ style: 'Industrial' }))

  fireEvent.click(within(modes).getByRole('tab', { name: 'Furniture likes' }))
  expect(screen.getByRole('article', { name: 'Lounge chair' })).toBeInTheDocument()
  expect(screen.getByLabelText('Furniture budget (€)')).toHaveValue(700)

  fireEvent.click(within(modes).getByRole('tab', { name: 'Room styles' }))
  expect(screen.getAllByRole('button', { name: /^Like / }).length).toBeGreaterThan(10)
  expect(screen.queryByRole('article', { name: 'Lounge chair' })).not.toBeInTheDocument()
})

test('likes a room-style inspiration, records the vote and sets the style', () => {
  function Host() {
    const [wishes, setWishes] = useState(emptyWishes())
    return <IdeasPage wishes={wishes} onChange={setWishes} />
  }
  render(<Host />)
  fireEvent.click(screen.getByRole('tab', { name: 'Room styles' }))
  const first = screen.getAllByRole('article')[0]
  fireEvent.click(within(first).getByRole('button', { name: /^Like / }))
  expect(within(first).getByRole('button', { name: /^Like / })).toHaveTextContent('Liked')
  expect(screen.getByText('1 liked')).toBeInTheDocument()
  // Liking a Scandinavian inspiration selects that style for the furniture pipeline.
  fireEvent.click(screen.getByRole('tab', { name: 'Style pills' }))
  expect(screen.getByRole('button', { name: 'Scandinavian' })).toHaveAttribute('aria-pressed', 'true')
})

test('dislikes an inspiration and can undo it', () => {
  function Host() {
    const [wishes, setWishes] = useState(emptyWishes())
    return <IdeasPage wishes={wishes} onChange={setWishes} />
  }
  render(<Host />)
  fireEvent.click(screen.getByRole('tab', { name: 'Room styles' }))
  const first = screen.getAllByRole('article')[0]
  const dislike = within(first).getByRole('button', { name: /^Dislike / })
  fireEvent.click(dislike)
  expect(within(first).getByRole('button', { name: /^Dislike / })).toHaveTextContent('Hidden')
  fireEvent.click(within(first).getByRole('button', { name: /^Dislike / }))
  expect(within(first).getByRole('button', { name: /^Dislike / })).toHaveTextContent('Dislike')
})

test('asks for a budget before showing furniture likes', () => {
  render(<IdeasPage wishes={emptyWishes()} onChange={vi.fn()} picks={createPicks()} />)
  fireEvent.click(screen.getByRole('tab', { name: 'Furniture likes' }))
  expect(screen.getByText('Enter a furniture budget below to see suggestions.')).toBeInTheDocument()
  expect(screen.queryByRole('article', { name: 'Lounge chair' })).not.toBeInTheDocument()
})
