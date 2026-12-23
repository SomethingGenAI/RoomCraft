import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import { RoomMeasurements } from './RoomMeasurements'
import { createRoom } from '../model/sample'
import { roomSize } from '../model/room'

afterEach(cleanup)

test.each(['Top wall', 'Bottom wall', 'Left wall', 'Right wall'])('%s accepts 30 m and blocks values beyond it', label => {
  const onSave = vi.fn()
  render(<RoomMeasurements room={createRoom(false)} onSave={onSave} />)
  const input = screen.getByLabelText(`${label} (cm)`)
  fireEvent.change(input, { target: { value: '3000' } })
  expect(onSave).toHaveBeenCalledTimes(1)
  const size = roomSize(onSave.mock.calls[0][0])
  expect(size[label === 'Top wall' || label === 'Bottom wall' ? 0 : 1]).toBe(3000)
  fireEvent.change(input, { target: { value: '3001' } })
  expect(onSave).toHaveBeenCalledTimes(1)
  expect((input as HTMLInputElement).validity.rangeOverflow).toBe(true)
})

test('ceiling height retains its existing bound', () => {
  const onSave = vi.fn()
  render(<RoomMeasurements room={createRoom(false)} onSave={onSave} />)
  fireEvent.change(screen.getByLabelText('Room height (cm)'), { target: { value: '851' } })
  expect(onSave).not.toHaveBeenCalled()
})
