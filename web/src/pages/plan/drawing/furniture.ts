import type { PieceShape } from '../model/room'
import { artworkByProduct, artworkByLabel, localCatalogueEnabled } from '../../../local-catalogue/catalogue'

export type FurnitureKind = 'bed' | 'desk' | 'wardrobe' | 'shelf' | 'chair' | 'armchair' | 'plant' | 'side table' | 'cabinet'
const artwork = new Map<FurnitureKind, HTMLImageElement>()
const productImages = new Map<string, HTMLImageElement>()

/** Load the reference SVGs once; the palette and canvas share the exact same art. */
export function loadFurniture(): Promise<void[]> {
  const standard = ((['bed', 'desk', 'wardrobe', 'shelf', 'armchair', 'chair', 'plant', 'side table'] as const).map(kind => {
    let image = artwork.get(kind)
    if (!image) {
      image = new Image()
      image.src = `/furniture/${kind.replaceAll(' ', '-')}.svg`
      artwork.set(kind, image)
    }
    return image.decode?.().catch(() => {}) ?? Promise.resolve()
  }))
  const products = Object.entries(localCatalogueEnabled ? { ...artworkByLabel, ...artworkByProduct } : {}).map(([id, url]) => {
    let image = productImages.get(id)
    if (!image) { image = new Image(); image.src = url; productImages.set(id, image) }
    return image.decode?.().catch(() => {}) ?? Promise.resolve()
  })
  return Promise.all([...standard, ...products])
}

/** A name chooses an illustration, never a footprint. */
export function furnitureKind(label: string): FurnitureKind {
  return (['bed', 'wardrobe', 'shelf', 'armchair', 'chair', 'desk', 'plant', 'side table'] as const).find(kind => label.toLowerCase().replaceAll('_', ' ').includes(kind)) ?? 'cabinet'
}

export function drawFurniture(ctx: CanvasRenderingContext2D, kind: FurnitureKind, w: number, d: number, shape?: PieceShape) {
  const image = artwork.get(kind)
  if (!shape && image?.complete && image.naturalWidth) { ctx.drawImage(image, 0, 0, w, d); return }
  ctx.fillStyle = '#e6dfd3'; ctx.strokeStyle = '#a29480'
  ctx.beginPath()
  if (shape === 'oval') ctx.ellipse(w / 2, d / 2, w / 2, d / 2, 0, 0, Math.PI * 2)
  else ctx.roundRect(0, 0, w, d, shape === 'rounded' ? Math.min(w, d) * .15 : 1)
  ctx.fill(); ctx.stroke()
  const inset = Math.min(2.4, w * .08, d * .08)
  ctx.strokeStyle = '#c6bcad'; ctx.beginPath()
  if (shape === 'oval') ctx.ellipse(w / 2, d / 2, w / 2 - inset, d / 2 - inset, 0, 0, Math.PI * 2)
  else ctx.roundRect(inset, inset, w - inset * 2, d - inset * 2, shape === 'rounded' ? Math.min(w, d) * .12 : 0)
  ctx.stroke()
}

/** Exact local product artwork affects rendering only, never dimensions or verification. */
export function drawProductFurniture(ctx: CanvasRenderingContext2D, id: string, w: number, d: number): boolean {
  const image = productImages.get(id)
  if (!image?.complete || !image.naturalWidth) return false
  ctx.drawImage(image, 0, 0, w, d); return true
}
