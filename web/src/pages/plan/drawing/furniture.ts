import type { PieceShape } from '../model/room'

export type FurnitureKind = 'bed' | 'desk' | 'wardrobe' | 'shelf' | 'chair' | 'armchair' | 'plant' | 'side table' | 'cabinet'
const artwork = new Map<FurnitureKind | 'desk-plant' | 'radiator', HTMLImageElement>()

export function furnitureIcon(label: string) {
  const kind = furnitureKind(label)
  return kind === 'cabinet' ? undefined : `/furniture/${kind.replaceAll(' ', '-')}.svg`
}

/** Load the reference SVGs once; the palette and canvas share the exact same art. */
export function loadFurniture(): Promise<void[]> {
  return Promise.all((['bed', 'desk', 'wardrobe', 'shelf', 'armchair', 'chair', 'plant', 'side table', 'cabinet', 'desk-plant', 'radiator'] as const).map(kind => {
    let image = artwork.get(kind)
    if (!image) {
      image = new Image()
      image.src = `/furniture/${kind.replaceAll(' ', '-')}.svg`
      artwork.set(kind, image)
    }
    return image.decode?.().catch(() => {}) ?? Promise.resolve()
  }))
}

/** Orient the framed ivory radiator along its longest side without changing its footprint. */
export function drawRadiator(ctx: CanvasRenderingContext2D, width: number, depth: number) {
  const image = artwork.get('radiator')
  ctx.save()
  if (depth > width) { ctx.translate(width, 0); ctx.rotate(Math.PI / 2) }
  const length = Math.max(width, depth), thickness = Math.min(width, depth)
  const inset = thickness * .15, bodyDepth = thickness * .7
  if (image?.complete && image.naturalWidth) ctx.drawImage(image, 0, inset, length, bodyDepth)
  else { ctx.fillStyle = '#eceeea'; ctx.fillRect(0, inset, length, bodyDepth) }
  ctx.restore()
}

/** A name chooses an illustration, never a footprint. */
export function furnitureKind(label: string): FurnitureKind {
  const name = label.toLowerCase().replaceAll('_', ' ')
  if (/nightstand|bedside|side table/.test(name)) return 'side table'
  if (/bookcase|bookshelf|shelving/.test(name)) return 'shelf'
  // A desk chair is seating, and a bedside table is not a bed.
  return (['armchair', 'chair', 'bed', 'wardrobe', 'shelf', 'desk', 'plant'] as const).find(kind => name.includes(kind)) ?? 'cabinet'
}

export function drawFurniture(ctx: CanvasRenderingContext2D, kind: FurnitureKind, w: number, d: number, shape?: PieceShape) {
  const image = artwork.get(kind)
  if (!shape && image?.complete && image.naturalWidth) {
    ctx.drawImage(image, 0, 0, w, d)
    const plant = artwork.get('desk-plant')
    if (kind === 'desk' && plant?.complete && plant.naturalWidth) {
      // Accessories retain their proportions even on a narrow or deep desktop.
      const size = Math.min(w, d) * .42
      ctx.drawImage(plant, Math.max(w * .02, w * .14 - size / 2), d * .26 - size / 2, size, size)
    }
    return
  }
  const surface = ctx.createLinearGradient(0, 0, w * .4, d)
  surface.addColorStop(0, '#ecd4ae'); surface.addColorStop(.45, '#d9b786'); surface.addColorStop(1, '#bf9462')
  ctx.fillStyle = surface; ctx.strokeStyle = '#96734d'
  ctx.beginPath()
  if (shape === 'oval') ctx.ellipse(w / 2, d / 2, w / 2, d / 2, 0, 0, Math.PI * 2)
  else ctx.roundRect(0, 0, w, d, shape === 'rounded' ? Math.min(w, d) * .15 : 1)
  ctx.fill(); ctx.stroke()
  ctx.save(); ctx.clip(); ctx.lineWidth = .35
  for (let grain = 3; grain < w; grain += 3.2) {
    ctx.strokeStyle = Math.round(grain) % 2 ? '#fff1d239' : '#8d5f3230'
    ctx.beginPath(); ctx.moveTo(grain, 0)
    ctx.bezierCurveTo(grain + 1.2, d * .3, grain - .8, d * .7, grain + .4, d)
    ctx.stroke()
  }
  ctx.restore()
  const inset = Math.min(2.4, w * .08, d * .08)
  ctx.strokeStyle = '#fff1d2b8'; ctx.beginPath()
  if (shape === 'oval') ctx.ellipse(w / 2, d / 2, w / 2 - inset, d / 2 - inset, 0, 0, Math.PI * 2)
  else ctx.roundRect(inset, inset, w - inset * 2, d - inset * 2, shape === 'rounded' ? Math.min(w, d) * .12 : 0)
  ctx.stroke()
}
