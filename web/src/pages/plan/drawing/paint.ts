import type { RoomDraft } from '../model/room'
import { drawFloor, type floorLayout } from './floor'
import { drawMeasurements } from './measurements'

/** Use the display's pixel density without changing room coordinates. */
export function paint(canvas: HTMLCanvasElement, room: RoomDraft, selected: string | undefined, measurements: boolean, grid: boolean, layout: ReturnType<typeof floorLayout>, furnitureOnly: boolean, layers?: Parameters<typeof drawFloor>[7]) {
  const width = Math.max(120, canvas.clientWidth)
  const { height } = layout
  // At high zoom, bound the backing store on memory-constrained phones.
  const native = window.devicePixelRatio || 1
  const dpr = layers ? Math.min(Math.max(2, native), Math.sqrt(16_000_000 / (width * height))) : native
  canvas.width = width * dpr
  canvas.height = height * dpr
  canvas.style.height = `${height}px`
  const ctx = canvas.getContext('2d')
  if (ctx) {
    ctx.scale(dpr, dpr)
    drawFloor(ctx, room, width, selected, layout, grid, furnitureOnly, layers)
    if (measurements) drawMeasurements(ctx, room, selected, layout)
  }
}
