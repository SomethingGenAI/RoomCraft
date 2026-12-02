import { fireEvent, render, screen } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import IdeasPage from './IdeasPage'
import { emptyWishes } from './wishes'

test('emits stable category IDs when their display labels are selected', () => {
  const onChange = vi.fn()
  const wishes = emptyWishes()
  const { rerender } = render(<IdeasPage wishes={wishes} onChange={onChange} />)
  fireEvent.click(screen.getByRole('button', { name: 'Shelving' }))
  const withShelf = onChange.mock.lastCall![0]
  expect(withShelf.mustHave).toEqual(['shelf'])
  rerender(<IdeasPage wishes={withShelf} onChange={onChange} />)
  fireEvent.click(screen.getByRole('button', { name: 'Lighting' }))
  expect(onChange.mock.lastCall![0].mustHave).toEqual(['shelf', 'lamp'])
  fireEvent.click(screen.getByRole('button', { name: 'Shelving' }))
  expect(onChange.mock.lastCall![0].mustHave).toEqual([])
})
