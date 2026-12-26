import { act, cleanup, renderHook } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import { createRoom } from '../pages/plan/model/sample'
import { useSheet } from './useSheet'

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

test('fit tracks the available stage through split view, zoom, hiding and restoring the tab', () => {
  const room = createRoom(false)
  const host = document.createElement('div')
  const ref = { current: host }
  let resize: () => void
  vi.stubGlobal('ResizeObserver', class {
    constructor(callback: () => void) { resize = callback }
    observe(target: Element) { expect(target).toBe(host) }
    disconnect() {}
  })
  const {result,rerender} = renderHook(zoom => useSheet(ref, room, zoom, true), { initialProps:1 })
  function bounds(width: number, height: number) {
    Object.defineProperties(host, {
      clientWidth: { configurable:true, value:width },
      clientHeight: { configurable:true, value:height },
    })
    act(() => resize())
  }
  bounds(1037,602)
  const initial = result.current
  expect(initial).toMatchObject({width:1037, height:602})
  bounds(423,411) // A fractional scale used to leave a 1 px scrollable edge.
  const fit = result.current
  expect(fit).toMatchObject({width:423, height:411})
  expect(fit.scale).toBeLessThan(initial.scale)
  rerender(1.6)
  expect(result.current.width).toBeGreaterThan(423)
  rerender(1)
  bounds(0,0)
  expect(result.current).toEqual(fit)
  bounds(1037,602)
  expect(result.current).toEqual(initial)
})
