import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import { SavedDesigns } from './SavedDesigns'
import { designPresets } from './designPresets'

afterEach(() => { cleanup(); localStorage.clear(); vi.restoreAllMocks() })

test('stores multiple complete designs locally, restores after remount and deletes a chosen card', () => {
  const current = { colors: { ...designPresets[0].colors }, overrides: { 'h1': { color: '#112233' } }, base: 'main' as const, design: designPresets[0].id }
  const onChoose = vi.fn()
  const view = render(<SavedDesigns current={current} onChoose={onChoose} />)
  fireEvent.change(screen.getByLabelText('Design name (optional)'), { target: { value: 'My oak room' } })
  fireEvent.click(screen.getByRole('button', { name: 'Save current design' }))
  fireEvent.click(screen.getByRole('button', { name: 'Save current design' }))
  view.unmount()
  render(<SavedDesigns current={current} onChoose={onChoose} />)
  fireEvent.click(screen.getByRole('button', { name: 'Load My oak room' }))
  expect(onChoose).toHaveBeenCalledWith(current)
  expect(screen.getByRole('button', { name: 'Load Your design 2' })).toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Delete My oak room' }))
  expect(screen.queryByRole('button', { name: 'Load My oak room' })).not.toBeInTheDocument()
  expect(screen.getByRole('button', { name: 'Load Your design 2' })).toBeInTheDocument()
})

test('reports storage failure without claiming the design was saved', () => {
  vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => { throw new Error('Full') })
  render(<SavedDesigns current={{ colors: designPresets[0].colors, overrides: {}, base: 'pr80' }} onChoose={vi.fn()} />)
  fireEvent.click(screen.getByRole('button', { name: 'Save current design' }))
  expect(screen.getByRole('status')).toHaveTextContent('Could not save')
  expect(screen.queryByRole('button', { name: 'Load Your design 1' })).not.toBeInTheDocument()
})
