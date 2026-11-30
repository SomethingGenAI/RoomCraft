import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterAll, afterEach, beforeAll, beforeEach, expect, test, vi } from 'vitest'
import App from './App.tsx'

// jsdom has no native dialog implementation; browser checks cover the real modal.
beforeAll(() => Object.defineProperty(HTMLDialogElement.prototype, 'showModal', {
  configurable: true, value: function (this: HTMLDialogElement) { this.setAttribute('open', '') },
}))
afterAll(() => { Reflect.deleteProperty(HTMLDialogElement.prototype, 'showModal') })
beforeEach(() => {
  vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(null)
})
afterEach(() => { cleanup(); vi.restoreAllMocks() })

test('starts with an empty room and returns focus to Welcome on Back', () => {
  render(<App />)
  fireEvent.click(screen.getByRole('button', { name: 'Create my room' }))
  expect(screen.getByRole('img', { name: /Floor plan: 390 by 325 cm/ })).toBeInTheDocument()
  expect(screen.getByRole('heading', { name: 'Create your room' })).toHaveFocus()
  expect(screen.getByRole('button', { name: '2 Photos' })).toBeDisabled()

  fireEvent.click(screen.getByRole('button', { name: 'Back' }))
  expect(screen.getByRole('heading', { name: 'Make room for the way you live.' })).toHaveFocus()
  expect(screen.queryByRole('navigation')).not.toBeInTheDocument()
})

test('keeps the example choice through every step and revisits steps from navigation', () => {
  render(<App />)
  fireEvent.click(screen.getByRole('button', { name: 'Try the 17 m² example' }))

  for (const next of ['Continue to photos', 'Continue to ideas', 'See furniture picks', 'Start furnishing', 'Review my room']) {
    fireEvent.click(screen.getByRole('button', { name: next }))
    expect(screen.getByRole('heading', { level: 1 })).toHaveFocus()
    expect(screen.getByText('17 m² example selected.')).toBeInTheDocument()
  }

  expect(screen.getByRole('button', { name: '6 Review' })).toHaveAttribute('aria-current', 'step')
  expect(within(screen.getByRole('region', { name: 'Review preview' })).getByText(/not available yet/)).toBeInTheDocument()
  expect(screen.getByText('No furnishing plan has been verified.')).toBeInTheDocument()
  expect(screen.queryByRole('button', { name: 'Review my room' })).not.toBeInTheDocument()

  fireEvent.click(screen.getByRole('button', { name: 'Back' }))
  expect(screen.getByRole('heading', { name: 'Furnish your room' })).toHaveFocus()
  fireEvent.click(screen.getByRole('button', { name: '1 Plan' }))
  expect(screen.getByRole('heading', { name: 'Create your room' })).toHaveFocus()
  expect(screen.getByRole('button', { name: '6 Review' })).toBeEnabled()
  expect(screen.getByRole('img', { name: /Floor plan: 340 by 500 cm/ })).toBeInTheDocument()
})

test('returns home through the brand and allows choosing an empty room instead', () => {
  const confirm = vi.spyOn(window, 'confirm').mockReturnValue(false)
  render(<App />)
  fireEvent.click(screen.getByRole('button', { name: 'Try the 17 m² example' }))
  fireEvent.click(screen.getByRole('link', { name: 'RoomCraft' }))
  expect(screen.getByRole('heading', { name: 'Make room for the way you live.' })).toHaveFocus()

  fireEvent.click(screen.getByRole('button', { name: 'Create my room' }))
  expect(screen.getByRole('heading', { name: 'Make room for the way you live.' })).toBeInTheDocument()
  confirm.mockReturnValue(true)
  fireEvent.click(screen.getByRole('button', { name: 'Create my room' }))
  expect(screen.getByRole('img', { name: /Floor plan: 390 by 325 cm/ })).toBeInTheDocument()
  expect(screen.queryByText('17 m² example selected.')).not.toBeInTheDocument()
})

test('loads the sample furniture and preserves an edited ceiling across navigation', () => {
  render(<App />)
  fireEvent.click(screen.getByRole('button', { name: 'Try the 17 m² example' }))
  expect(screen.getByRole('img', { name: /340 by 500 cm, ceiling 250 cm, 6 owned items/ })).toBeInTheDocument()
  expect(screen.getByRole('button', { name: 'Edit Existing bed' })).toBeInTheDocument()
  expect(screen.queryByRole('button', { name: 'Room preview' })).not.toBeInTheDocument()
  fireEvent.change(screen.getByLabelText('Room height (cm)'), { target: { value: '270' } })
  fireEvent.click(screen.getByRole('button', { name: 'Update room' }))
  fireEvent.click(screen.getByRole('button', { name: 'Continue to photos' }))
  fireEvent.click(screen.getByRole('button', { name: 'Back' }))
  expect(screen.getByLabelText('Room height (cm)')).toHaveValue(270)
  expect(screen.getByRole('img', { name: /ceiling 270 cm, 6 owned items/ })).toBeInTheDocument()
})

test('adds a reserved area, retains it across steps and rejects furniture inside it', () => {
  render(<App />)
  fireEvent.click(screen.getByRole('button', { name: 'Create my room' }))
  fireEvent.click(screen.getByRole('button', { name: 'Reserved area' }))
  let dialog = screen.getByRole('dialog')
  fireEvent.change(within(dialog).getByLabelText('Name'), { target: { value: 'Fridge space' } })
  fireEvent.click(within(dialog).getByRole('button', { name: 'Add to the room' }))
  fireEvent.click(screen.getByRole('button', { name: 'Continue to photos' }))
  fireEvent.click(screen.getByRole('button', { name: 'Back' }))
  expect(screen.getByRole('button', { name: 'Edit Fridge space' })).toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Make your own piece' }))
  dialog = screen.getByRole('dialog')
  fireEvent.click(within(dialog).getByRole('button', { name: 'Add to the room' }))
  expect(within(dialog).getByRole('alert')).toHaveTextContent('overlaps a blocked area')
  fireEvent.keyDown(dialog, { key: 'Escape' })
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
})

test('requires confirmation before removing owned furniture', () => {
  const confirm = vi.spyOn(window, 'confirm').mockReturnValue(false)
  render(<App />)
  fireEvent.click(screen.getByRole('button', { name: 'Try the 17 m² example' }))
  fireEvent.click(screen.getByRole('button', { name: 'Remove Existing bed' }))
  expect(screen.getByRole('button', { name: 'Edit Existing bed' })).toBeInTheDocument()
  confirm.mockReturnValue(true)
  fireEvent.click(screen.getByRole('button', { name: 'Remove Existing bed' }))
  expect(screen.queryByRole('button', { name: 'Edit Existing bed' })).not.toBeInTheDocument()
})
