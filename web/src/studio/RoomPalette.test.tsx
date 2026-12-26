import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import { createRoom } from '../pages/plan/model/sample'
import { RoomPalette, type Drop } from './RoomPalette'

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

const pointer = { pointerId: 1, button: 0, isPrimary: true, clientY: 240 }
const carry = () => document.querySelector('.rc-drag-preview')

function setup(name: string) {
  const room = createRoom(false)
  const preview = vi.fn<(drop?: Drop) => void>(), add = vi.fn<(drop: Drop) => void>()
  const viewport = document.createElement('div')
  viewport.className = 'rc-scroll'
  viewport.getBoundingClientRect = () => new DOMRect(0, 0, 900, 740)
  const floor = document.createElementNS('http://www.w3.org/2000/svg', 'svg')
  viewport.append(floor)
  // The floor starts 40 px inside the viewport, at 2 px per cm.
  Object.assign(floor, { getScreenCTM: () => ({ a:2, inverse: () => ({a:.5,e:-20,f:-20}) }) })
  vi.stubGlobal('DOMPoint', class {
    x: number
    y: number
    constructor(x:number,y:number) { this.x=x; this.y=y }
    matrixTransform({a,e,f}: DOMMatrix) { return {x:this.x*a+e, y:this.y*a+f} }
  })
  render(<RoomPalette room={room} scene={room} floor={{current:floor}} slopes={null} preview={preview} add={add}/>)
  const button = screen.getByRole('button', {name})
  button.setPointerCapture = vi.fn()
  fireEvent.pointerDown(button, {...pointer, clientX:1020})
  const move = (clientX:number) => fireEvent.pointerMove(button, {...pointer, clientX})
  const release = (clientX:number) => {
    fireEvent.pointerUp(button, {...pointer, clientX})
    fireEvent.click(button, {detail:1})
  }
  return {button, move, release, preview, add}
}

test.each(['Door','Window','Radiator','Reserved area','Bed','Custom piece'])(
  '%s has one preview across the panel, margin and floor, with no change after an outside drop', name => {
    const {button, move, release, preview, add} = setup(name)
    move(1018)
    expect(carry()).toBeNull()
    move(970)
    expect(carry()).toHaveAttribute('aria-hidden','true')
    move(880)
    expect(carry()).toBeInTheDocument()
    expect(preview).toHaveBeenLastCalledWith(undefined)
    move(570)
    expect(carry()).toBeNull()
    expect(preview).toHaveBeenLastCalledWith(expect.objectContaining({id:expect.any(String)}))
    move(950)
    expect(carry()).toBeInTheDocument()
    expect(preview).toHaveBeenLastCalledWith(undefined)
    release(950)
    expect(carry()).toBeNull()
    expect(add).not.toHaveBeenCalled()
    fireEvent.click(button, {detail:0}) // keyboard activation still works
    expect(add).toHaveBeenCalledTimes(1)
  },
)

test('a drop uses the last pointer position at the current scale and adds exactly once', () => {
  const {move, release, add} = setup('Custom piece')
  move(970)
  move(360)
  release(440)
  expect(carry()).toBeNull()
  expect(add).toHaveBeenCalledTimes(1)
  expect(add.mock.calls[0][0].room.owned_items[0].placement).toMatchObject({x_cm:170, y_cm:70})
})

test('release can be the first event after a fast drag, while a short click still auto-places', () => {
  const {button, release, add} = setup('Custom piece')
  release(440)
  expect(add.mock.calls[0][0].room.owned_items[0].placement).toMatchObject({x_cm:170, y_cm:70})
  fireEvent.pointerDown(button, {...pointer, clientX:1020})
  release(1019)
  expect(add).toHaveBeenCalledTimes(2)
})

test('Escape before the first movement cancels the pending click', () => {
  const {release, add} = setup('Chair')
  fireEvent.keyDown(window,{key:'Escape'})
  release(1020)
  expect(add).not.toHaveBeenCalled()
})

test.each(['Escape','blur','pointercancel','lostpointercapture'])('%s cancels even if released over the room', reason => {
  const {button, move, release, add} = setup('Chair')
  move(965)
  expect(carry()).toBeInTheDocument()
  if (reason === 'Escape') fireEvent.keyDown(window,{key:reason})
  else if (reason === 'blur') fireEvent.blur(window)
  else fireEvent(button,new PointerEvent(reason,{...pointer,bubbles:true}))
  expect(carry()).toBeNull()
  release(420)
  expect(add).not.toHaveBeenCalled()
})
