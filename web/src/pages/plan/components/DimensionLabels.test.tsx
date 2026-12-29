import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import { DimensionLabels } from './DimensionLabels'
import { floorLayout } from '../drawing/floor'
import { createRoom } from '../model/sample'
import { roomSize } from '../model/room'

afterEach(() => { cleanup(); vi.restoreAllMocks() })

test.each(['Top wall', 'Bottom wall', 'Left wall', 'Right wall'])('%s canvas editor caps oversized values before saving', label => {
  vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(null)
  const room = createRoom(false), onSave = vi.fn()
  render(<DimensionLabels room={room} layout={floorLayout(room, 900, 700)} onSave={onSave} />)
  fireEvent.click(screen.getByRole('button', { name: `Edit ${label} length` }))
  const input = screen.getByLabelText(`${label} length (cm)`)
  fireEvent.change(input, { target: { value: '5000' } })
  expect(input).toHaveValue(3000)
  expect(roomSize(onSave.mock.lastCall![0])[label === 'Top wall' || label === 'Bottom wall' ? 0 : 1]).toBe(3000)
})
