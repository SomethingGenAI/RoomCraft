import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, expect, test } from 'vitest'
import App from './App.tsx'

afterEach(cleanup)

test('starts with an empty room and returns focus to Welcome on Back', () => {
  render(<App />)
  fireEvent.click(screen.getByRole('button', { name: 'Create my room' }))
  expect(screen.getByText('Empty room selected.')).toBeInTheDocument()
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
  expect(screen.getByText('17 m² example selected.')).toBeInTheDocument()
})

test('returns home through the brand and allows choosing an empty room instead', () => {
  render(<App />)
  fireEvent.click(screen.getByRole('button', { name: 'Try the 17 m² example' }))
  fireEvent.click(screen.getByRole('link', { name: 'RoomCraft' }))
  expect(screen.getByRole('heading', { name: 'Make room for the way you live.' })).toHaveFocus()

  fireEvent.click(screen.getByRole('button', { name: 'Create my room' }))
  expect(screen.getByText('Empty room selected.')).toBeInTheDocument()
  expect(screen.queryByText('17 m² example selected.')).not.toBeInTheDocument()
})
