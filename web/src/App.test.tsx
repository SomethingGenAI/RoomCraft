import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterAll, afterEach, beforeAll, beforeEach, expect, test, vi } from 'vitest'
import App from './App.tsx'

function openSample() {
  fireEvent.click(screen.getByRole('button', { name: 'Create my room' }))
  fireEvent.click(screen.getByRole('button', { name: /^Open 17 m.*example$/ }))
}

// jsdom has no native dialog implementation; browser checks cover the real modal.
beforeAll(() => Object.defineProperty(HTMLDialogElement.prototype, 'showModal', {
  configurable: true, value: function (this: HTMLDialogElement) { this.setAttribute('open', '') },
}))
afterAll(() => { Reflect.deleteProperty(HTMLDialogElement.prototype, 'showModal') })
beforeEach(() => {
  vi.stubGlobal('ResizeObserver', class { observe() {} disconnect() {} })
  vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(null)
})
afterEach(() => { cleanup(); vi.restoreAllMocks(); vi.unstubAllGlobals() })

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
  openSample()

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
  render(<App />)
  openSample()
  fireEvent.click(screen.getByRole('link', { name: 'RoomCraft' }))
  expect(screen.getByRole('heading', { name: 'Make room for the way you live.' })).toHaveFocus()

  fireEvent.click(screen.getByRole('button', { name: 'Create my room' }))
  expect(screen.getByRole('heading', { name: 'Make room for the way you live.' })).toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Cancel' }))
  fireEvent.click(screen.getByRole('button', { name: 'Create my room' }))
  fireEvent.click(screen.getByRole('button', { name: 'Replace room' }))
  expect(screen.getByRole('img', { name: /Floor plan: 390 by 325 cm/ })).toBeInTheDocument()
  expect(screen.queryByText('17 m² example selected.')).not.toBeInTheDocument()
})

test('loads the sample furniture and preserves an edited ceiling across navigation', () => {
  render(<App />)
  openSample()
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

test('places new furniture in free space and rejects moving it into a reserved area', () => {
  render(<App />)
  fireEvent.click(screen.getByRole('button', { name: 'Create my room' }))
  fireEvent.click(screen.getByRole('button', { name: 'Reserved area' }))
  let dialog = screen.getByRole('dialog')
  fireEvent.change(within(dialog).getByLabelText('Name'), { target: { value: 'Fridge space' } })
  fireEvent.click(within(dialog).getByRole('button', { name: 'Add' }))
  fireEvent.click(screen.getByRole('button', { name: 'Continue to photos' }))
  fireEvent.click(screen.getByRole('button', { name: 'Back' }))
  expect(screen.getByRole('button', { name: 'Edit Fridge space' })).toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Make your own piece' }))
  dialog = screen.getByRole('dialog')
  fireEvent.click(within(dialog).getByRole('button', { name: 'Add' }))
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Edit Custom piece' }))
  fireEvent.keyDown(screen.getByRole('img', { name: /Floor plan:/ }), { key: 'ArrowLeft' })
  fireEvent.click(screen.getByRole('button', { name: 'Update' }))
  expect(screen.getAllByRole('alert')[0]).toHaveTextContent('overlaps Fridge space')
})

test('previews furniture measurements immediately, discards Cancel and saves only on Update', () => {
  render(<App />)
  openSample()
  fireEvent.click(screen.getByRole('button', { name: 'Edit Existing bed' }))
  expect(screen.queryByLabelText('From left wall (cm)')).not.toBeInTheDocument()
  expect(screen.queryByRole('combobox', { name: 'Edit measurements' })).not.toBeInTheDocument()
  fireEvent.change(screen.getByLabelText('Width (cm)'), { target: { value: '130' } })
  expect(screen.getByRole('img', { name: /Existing bed: 130 by 209 cm/ })).toBeInTheDocument()
  expect(screen.getByText('Unsaved preview · unverified')).toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Cancel' }))
  fireEvent.click(screen.getByRole('button', { name: 'Edit Existing bed' }))
  expect(screen.getByLabelText('Width (cm)')).toHaveValue(144)
  fireEvent.change(screen.getByLabelText('Width (cm)'), { target: { value: '130' } })
  fireEvent.click(screen.getByRole('button', { name: 'Update' }))
  fireEvent.click(screen.getByRole('button', { name: 'Continue to photos' }))
  fireEvent.click(screen.getByRole('button', { name: 'Back' }))
  fireEvent.click(screen.getByRole('button', { name: 'Edit Existing bed' }))
  expect(screen.getByLabelText('Width (cm)')).toHaveValue(130)
})

test('invalid live previews cannot replace saved measurements', () => {
  render(<App />)
  openSample()
  fireEvent.click(screen.getByRole('button', { name: 'Edit Existing bed' }))
  fireEvent.change(screen.getByLabelText('Depth (cm)'), { target: { value: '250' } })
  expect(screen.getByRole('img', { name: /Existing bed: 144 by 250 cm/ })).toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Update' }))
  expect(screen.getAllByRole('alert')[0]).toHaveTextContent('inside the room')
  fireEvent.click(screen.getByRole('button', { name: 'Cancel' }))
  fireEvent.click(screen.getByRole('button', { name: 'Edit Existing bed' }))
  expect(screen.getByLabelText('Depth (cm)')).toHaveValue(209)
})

test('radiators can be deleted without removing other room elements', () => {
  render(<App />)
  openSample()
  fireEvent.click(screen.getByRole('button', { name: 'Edit Radiator' }))
  fireEvent.click(screen.getByRole('button', { name: 'Remove Radiator' }))
  fireEvent.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Remove' }))
  expect(screen.queryByRole('button', { name: 'Edit Radiator' })).not.toBeInTheDocument()
  expect(screen.getByRole('button', { name: 'Edit Existing bed' })).toBeInTheDocument()
  expect(screen.getByRole('heading', { name: 'Room size' })).toBeInTheDocument()
})

test('requires confirmation before removing owned furniture', () => {
  render(<App />)
  openSample()
  fireEvent.click(screen.getByRole('button', { name: 'Remove Existing bed' }))
  expect(screen.getByRole('button', { name: 'Edit Existing bed' })).toBeInTheDocument()
  fireEvent.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Cancel' }))
  fireEvent.click(screen.getByRole('button', { name: 'Remove Existing bed' }))
  fireEvent.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Remove' }))
  expect(screen.queryByRole('button', { name: 'Edit Existing bed' })).not.toBeInTheDocument()
})

test('palette additions have no Type selector and remain unsaved until Update', () => {
  render(<App />)
  expect(screen.queryByRole('button', { name: /Try the 17/ })).not.toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Create my room' }))
  fireEvent.click(screen.getByRole('button', { name: /Bed.*100/ }))
  expect(screen.getByRole('heading', { name: 'Edit measurements' })).toBeInTheDocument()
  expect(screen.queryByRole('combobox', { name: 'Type' })).not.toBeInTheDocument()
  expect(screen.getByRole('img', { name: /1 owned items/ })).toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Cancel' }))
  expect(screen.getByRole('img', { name: /0 owned items/ })).toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: /Bed.*100/ }))
  fireEvent.click(screen.getByRole('button', { name: 'Add' }))
  fireEvent.click(screen.getByRole('button', { name: 'Continue to photos' }))
  fireEvent.click(screen.getByRole('button', { name: 'Back' }))
  expect(screen.getByRole('button', { name: 'Edit Bed' })).toBeInTheDocument()
})

test('rotation previews can be cancelled or saved; measurement display toggles independently', () => {
  render(<App />)
  openSample()
  fireEvent.click(screen.getByRole('button', { name: 'Edit Existing desk chair' }))
  fireEvent.click(screen.getByRole('button', { name: 'Rotate left 90 degrees' }))
  expect(screen.getByText('270°')).toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Cancel' }))
  fireEvent.click(screen.getByRole('button', { name: 'Edit Existing desk chair' }))
  expect(screen.getByText('0°')).toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Rotate right 90 degrees' }))
  fireEvent.click(screen.getByRole('button', { name: 'Update' }))
  fireEvent.click(screen.getByRole('button', { name: 'Continue to photos' }))
  fireEvent.click(screen.getByRole('button', { name: 'Back' }))
  fireEvent.click(screen.getByRole('button', { name: 'Edit Existing desk chair' }))
  expect(screen.getByText('90°')).toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Edit Existing bed' }))
  fireEvent.click(screen.getByRole('button', { name: 'Measurements' }))
  expect(screen.getByRole('button', { name: 'Measurements' })).toHaveAttribute('aria-pressed', 'true')
  expect(screen.getByText(/Left: 2 cm/)).toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Measurements' }))
  expect(screen.queryByText(/Left: 2 cm/)).not.toBeInTheDocument()
})

test.each(['Radiator', 'Window · 310 cm', 'Door · 86 cm'])('confirms removal of %s just like furniture', name => {
  render(<App />)
  openSample()
  fireEvent.click(screen.getByRole('button', { name: `Remove ${name}` }))
  fireEvent.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Cancel' }))
  expect(screen.getByRole('button', { name: `Edit ${name}` })).toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: `Remove ${name}` }))
  fireEvent.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Remove' }))
  expect(screen.queryByRole('button', { name: `Edit ${name}` })).not.toBeInTheDocument()
})
