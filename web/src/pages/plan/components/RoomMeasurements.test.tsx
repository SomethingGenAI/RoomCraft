import { fireEvent, render, screen, cleanup } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import { RoomMeasurements } from './RoomMeasurements'
import { createRoom } from '../model/sample'

afterEach(cleanup)

test.each(['Top wall', 'Bottom wall', 'Left wall', 'Right wall', 'Room height'])('%s accepts 150 million km and ignores values above the limit', label => {
  const onSave = vi.fn()
  render(<RoomMeasurements room={createRoom(false)} onSave={onSave} />)
  const input = screen.getByRole('spinbutton', { name: `${label} (cm)` })
  expect(input).toHaveAttribute('max', '15000000000000')
  fireEvent.change(input, { target: { value: '15000000000000' } })
  expect(onSave).toHaveBeenCalledTimes(1)
  if (label === 'Room height') expect(onSave.mock.calls[0][0].ceiling_height_cm).toBe(15_000_000_000_000)
  else expect(onSave.mock.calls[0][0].outline.some((p: { x_cm: number; y_cm: number }) => p.x_cm === 15_000_000_000_000 || p.y_cm === 15_000_000_000_000)).toBe(true)
  fireEvent.change(input, { target: { value: '15000000000001' } })
  expect(onSave).toHaveBeenCalledTimes(1)
})
