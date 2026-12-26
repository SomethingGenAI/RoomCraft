import { act, cleanup, renderHook } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import { createRoom } from '../pages/plan/model/sample'
import { useSheet } from './useSheet'

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

function sheet(room = createRoom(false)) {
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
    return result.current
  }
  return {bounds, result, rerender}
}

test('fit tracks the available stage through split view, zoom, hiding and restoring the tab', () => {
  const {bounds, result, rerender} = sheet()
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

test.each(['width','height'])('increasing the %s one pixel at a time never shrinks the floor as labels change', axis => {
  const {bounds} = sheet()
  const horizontal = axis === 'width'
  const measure = (n: number) => horizontal ? bounds(n,600) : bounds(900,n)
  const start = horizontal ? 420 : 310
  let last = measure(start)
  expect(last.compact).toBe(true)
  for (let length = start+1; length <= start+160; length++) {
    const next = measure(length)
    const growth = (next.scale-last.scale)*(horizontal ? 390 : 325)
    expect(growth).toBeGreaterThanOrEqual(0)
    expect(growth).toBeLessThanOrEqual(1.001)
    last = next
  }
  expect(last.compact).toBe(false)
})

test('an outward door has room to swing on every wall without covering the size controls', () => {
  const room = createRoom(false)
  room.openings.push({id:'door', kind:'door', wall:0, offset_cm:10, width_cm:80, swing:'outward', hinge:'start'})
  const {bounds} = sheet(room)
  for (const [width,height] of [[255,180],[423,411],[780,515],[1090,440]]) {
    const {scale,top,left,compact} = bounds(width,height)
    expect(left).toBeGreaterThan(80*scale)
    expect(top-80*scale).toBeGreaterThan(compact ? 26 : 0)
    expect(top+(325+80)*scale).toBeLessThan(height)
  }
})
