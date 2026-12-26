import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import { RoomMeasurements } from './RoomMeasurements'
import { createRoom } from '../model/sample'
import { roomSize } from '../model/room'

afterEach(cleanup)

test.each(['Top wall', 'Bottom wall', 'Left wall', 'Right wall'])('%s caps oversized values at 30 m before saving', label => {
  const onSave = vi.fn(), onValidityChange = vi.fn()
  render(<RoomMeasurements room={createRoom(false)} onSave={onSave} onValidityChange={onValidityChange} />)
  const input = screen.getByLabelText(`${label} (cm)`)
  fireEvent.change(input, { target: { value: '3000' } })
  expect(onSave).toHaveBeenCalledTimes(1)
  const size = roomSize(onSave.mock.calls[0][0])
  expect(size[label === 'Top wall' || label === 'Bottom wall' ? 0 : 1]).toBe(3000)
  fireEvent.change(input, { target: { value: '3001' } })
  expect(input).toHaveValue(3000)
  expect(roomSize(onSave.mock.lastCall![0])[label === 'Top wall' || label === 'Bottom wall' ? 0 : 1]).toBe(3000)
  expect(onValidityChange).toHaveBeenLastCalledWith(true)
  expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  expect(onSave).toHaveBeenCalledTimes(2)
})

test('ceiling height caps at its existing maximum', () => {
  const onSave = vi.fn()
  render(<RoomMeasurements room={createRoom(false)} onSave={onSave} />)
  fireEvent.change(screen.getByLabelText('Room height (cm)'), { target: { value: '851' } })
  expect(screen.getByLabelText('Room height (cm)')).toHaveValue(850)
  expect(onSave.mock.lastCall![0].ceiling_height_cm).toBe(850)
})

test('empty and fractional measurements remain invalid and can be corrected', () => {
  const onSave = vi.fn(), onValidityChange = vi.fn()
  render(<RoomMeasurements room={createRoom(false)} onSave={onSave} onValidityChange={onValidityChange} />)
  const input = screen.getByLabelText('Top wall (cm)')
  for (const value of ['', '30.5']) {
    fireEvent.change(input, { target: { value } })
    expect(onValidityChange).toHaveBeenLastCalledWith(false)
    expect(screen.getByRole('alert')).toBeInTheDocument()
  }
  expect(onSave).not.toHaveBeenCalled()
  fireEvent.change(input, { target: { value: '5000' } })
  expect(input).toHaveValue(3000)
  expect(onValidityChange).toHaveBeenLastCalledWith(true)
  expect(screen.queryByRole('alert')).not.toBeInTheDocument()
})
