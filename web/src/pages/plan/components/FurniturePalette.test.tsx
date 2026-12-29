import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { FurniturePalette } from './FurniturePalette'
import { PlanLibrary } from './PlanLibrary'
import { roomFixture } from '../../../api/planning.fixtures'

beforeEach(() => {
  vi.stubGlobal('PointerEvent', class extends MouseEvent {
    readonly pointerId: number
    constructor(type: string, init: PointerEventInit = {}) { super(type, init); this.pointerId = init.pointerId ?? 1 }
  })
  vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(null)
  HTMLElement.prototype.setPointerCapture = vi.fn()
})
afterEach(() => { cleanup(); vi.restoreAllMocks(); vi.unstubAllGlobals() })

test('palette drag sends exact release coordinates once without also adding by click', () => {
  const onAdd = vi.fn(), dropped = vi.fn()
  render(<div className="canvas-workspace"><FurniturePalette onAdd={onAdd} /><div className="surface"><canvas role="img" aria-label="Plan" /></div></div>)
  const canvas = screen.getByRole('img', { name: 'Plan' })
  canvas.addEventListener('roomcraft:furniture-drop', event => dropped((event as CustomEvent).detail))
  document.elementFromPoint = vi.fn(() => canvas)
  const button = screen.getByRole('button', { name: /^Side table/ })
  fireEvent.pointerDown(button, { button: 0, clientX: 20, clientY: 40 })
  fireEvent.pointerMove(button, { clientX: 300, clientY: 400 })
  expect(document.querySelector('[data-furniture-drag-preview] canvas')).not.toBeNull()
  fireEvent.pointerUp(button, { clientX: 310, clientY: 420 })
  expect(document.querySelector('[data-furniture-drag-preview]')).toBeNull()
  fireEvent.click(button)
  expect(dropped).toHaveBeenCalledExactlyOnceWith({ preset: { name: 'Side table', category: 'side_table', width: 50, depth: 50, height: 50 }, clientX: 310, clientY: 420 })
  expect(onAdd).not.toHaveBeenCalled()
  fireEvent.pointerDown(button, { button: 0, clientX: 20, clientY: 40 })
  fireEvent.pointerUp(button, { clientX: 20, clientY: 40 })
  fireEvent.click(button)
  expect(onAdd).toHaveBeenCalledOnce()
})

for (const library of ['furniture', 'architecture'] as const) {
  test.each(['pointerCancel', 'lostPointerCapture', 'blur', 'visibilitychange', 'outside'])(`${library} drag cleans up on %s and allows a new drop`, reason => {
    const onAdd = vi.fn(), onElement = vi.fn(), dropped = vi.fn()
    render(<div className="canvas-workspace">{library === 'furniture' ? <FurniturePalette onAdd={onAdd} /> : <PlanLibrary room={roomFixture()} onFurniture={onAdd} onElement={onElement} />}<div className="surface"><canvas role="img" aria-label="Plan" data-floor-scale="1" data-floor-left="0" data-floor-top="0" /></div></div>)
    const canvas = screen.getByRole('img', { name: 'Plan' })
    Object.defineProperties(canvas, { clientWidth: { value: 500 }, clientHeight: { value: 500 } })
    vi.spyOn(canvas, 'getBoundingClientRect').mockReturnValue({ left: 0, top: 0, width: 500, height: 500 } as DOMRect)
    canvas.addEventListener('roomcraft:furniture-drop', dropped)
    document.elementFromPoint = vi.fn(() => canvas)
    const button = screen.getByRole('button', { name: library === 'furniture' ? /^Side table/ : 'Window' })
    const selector = library === 'furniture' ? '[data-furniture-drag-preview]' : '[data-architecture-drag-preview]'
    const start = () => {
      fireEvent.pointerDown(button, { button: 0, clientX: 20, clientY: 40 })
      expect(button).toHaveAttribute('draggable', 'false')
      fireEvent.pointerMove(button, { clientX: 300, clientY: 400 })
      expect(document.querySelector(selector)).not.toBeNull()
    }
    start()
    if (reason === 'outside') {
      document.elementFromPoint = vi.fn(() => null)
      fireEvent.pointerUp(button, { clientX: 800, clientY: 800 })
    } else if (reason === 'blur') fireEvent(window, new Event('blur'))
    else if (reason === 'visibilitychange') {
      vi.spyOn(document, 'hidden', 'get').mockReturnValue(true)
      fireEvent(document, new Event('visibilitychange'))
    } else if (reason === 'pointerCancel') fireEvent.pointerCancel(button)
    else fireEvent.lostPointerCapture(button)
    expect(document.querySelector(selector)).toBeNull()
    expect(button).toHaveAttribute('draggable', 'true')
    fireEvent.pointerUp(button, { clientX: 300, clientY: 400 })
    fireEvent.click(button)
    expect(onAdd).not.toHaveBeenCalled()
    expect(onElement).not.toHaveBeenCalled()
    expect(dropped).not.toHaveBeenCalled()
    document.elementFromPoint = vi.fn(() => canvas)
    start()
    fireEvent.pointerUp(button, { clientX: 310, clientY: 420 })
    fireEvent.click(button)
    expect(document.querySelector(selector)).toBeNull()
    if (library === 'furniture') expect(dropped).toHaveBeenCalledOnce()
    else expect(onElement).toHaveBeenCalledExactlyOnceWith('window', { x: 310, y: 420 })
  })
}

test('native drag is blocked in 2D and retained when the 2D canvas is hidden', () => {
  render(<div className="canvas-workspace"><FurniturePalette onAdd={vi.fn()} /><canvas role="img" aria-label="Plan" /></div>)
  const button = screen.getByRole('button', { name: /^Side table/ })
  const dataTransfer = { setData: vi.fn(), setDragImage: vi.fn() }
  expect(fireEvent.dragStart(button, { dataTransfer })).toBe(false)
  expect(dataTransfer.setData).not.toHaveBeenCalled()
  const canvas = screen.getByRole('img', { name: 'Plan' }) as HTMLCanvasElement
  canvas.hidden = true
  expect(fireEvent.dragStart(button, { dataTransfer })).toBe(true)
  expect(dataTransfer.setData).toHaveBeenCalledWith('application/roomcraft-furniture', 'Side table')
})

test('another pointer cannot take over or complete an active drag', () => {
  const dropped = vi.fn()
  render(<div className="canvas-workspace"><FurniturePalette onAdd={vi.fn()} /><div className="surface"><canvas role="img" aria-label="Plan" /></div></div>)
  const canvas = screen.getByRole('img', { name: 'Plan' })
  canvas.addEventListener('roomcraft:furniture-drop', dropped)
  document.elementFromPoint = vi.fn(() => canvas)
  const button = screen.getByRole('button', { name: /^Side table/ })
  fireEvent.pointerDown(button, { pointerId: 1, button: 0, clientX: 20, clientY: 40 })
  fireEvent.pointerMove(button, { pointerId: 1, clientX: 300, clientY: 400 })
  fireEvent.pointerDown(button, { pointerId: 2, button: 0, clientX: 10, clientY: 10 })
  fireEvent.pointerUp(button, { pointerId: 2, clientX: 10, clientY: 10 })
  expect(dropped).not.toHaveBeenCalled()
  expect(document.querySelector('[data-furniture-drag-preview]')).not.toBeNull()
  fireEvent.pointerUp(button, { pointerId: 1, clientX: 310, clientY: 420 })
  expect(dropped).toHaveBeenCalledOnce()
  expect(document.querySelector('[data-furniture-drag-preview]')).toBeNull()
})
