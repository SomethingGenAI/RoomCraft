import { drawFurniture, furnitureKind } from '../drawing/furniture'
import type { FurniturePreset } from '../model/furniture'

/** Use just the furniture silhouette as the native drag image, never the whole card. */
export function floorDragScale(source: HTMLElement): number {
  const floor = source.closest('.canvas-workspace')?.querySelector<HTMLCanvasElement>('canvas[data-floor-scale]:not([hidden])')
  const scale = Number(floor?.dataset.floorScale)
  return floor && scale > 0 ? scale * floor.getBoundingClientRect().width / floor.clientWidth : 1
}

export function setFurnitureDragImage(data: DataTransfer, preset: FurniturePreset, source: HTMLElement) {
  const canvas = document.createElement('canvas')
  const scale = floorDragScale(source)
  canvas.width = Math.max(1, Math.round(preset.width * scale))
  canvas.height = Math.max(1, Math.round(preset.depth * scale))
  const ctx = canvas.getContext('2d')
  if (!ctx) return
  ctx.lineWidth = 1.8
  drawFurniture(ctx, furnitureKind(preset.name), canvas.width, canvas.height)
  data.setDragImage?.(canvas, canvas.width / 2, canvas.height / 2)
}
