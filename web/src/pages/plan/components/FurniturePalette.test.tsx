import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { FurniturePalette } from './FurniturePalette'

beforeEach(() => {
  vi.stubGlobal('PointerEvent', MouseEvent)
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
  expect(dropped).toHaveBeenCalledExactlyOnceWith({ preset: { name: 'Side table', width: 50, depth: 50, height: 50 }, clientX: 310, clientY: 420 })
  expect(onAdd).not.toHaveBeenCalled()
  fireEvent.pointerDown(button, { button: 0, clientX: 20, clientY: 40 })
  fireEvent.pointerUp(button, { clientX: 20, clientY: 40 })
  fireEvent.click(button)
  expect(onAdd).toHaveBeenCalledOnce()
})
