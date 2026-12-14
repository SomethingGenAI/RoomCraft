import type { CatalogueProductView } from '../../../../schema/ts/roomcraft'

export interface PickProduct {
  id: string
  name: string
  image: string | null
  variants: { id: string; name: string; color?: string; image?: string | null; record?: CatalogueProductView }[]
  record?: CatalogueProductView
}

/** Colour choices retain their exact SKU, price and photo; missing colours are not invented. */
export function cataloguePickProduct(record: CatalogueProductView, variants: CatalogueProductView[]): PickProduct {
  return {
    id: record.facts.product_id, name: record.title, image: record.image_url, record,
    variants: variants.map(option => ({ id: option.facts.product_id, name: option.colour_label ?? 'Original',
      image: option.image_url, record: option })),
  }
}

export interface Pick {
  product: PickProduct
  replacement?: PickProduct
  variantId: string
  vote: 'like' | 'pass' | null
}

/** Local UI examples only; these are not catalogue or solver input. */
const demoProducts: PickProduct[] = [
  { id: 'demo-armchair', name: 'Lounge chair', image: '/furniture/armchair.svg', variants: [
    { id: 'off-white', name: 'Off-white', color: '#eee9de' },
    { id: 'charcoal', name: 'Charcoal', color: '#454545' },
    { id: 'sage', name: 'Sage', color: '#8b9680' },
  ] },
  { id: 'demo-shelf', name: 'Open shelf', image: '/furniture/shelf.svg', variants: [
    { id: 'oak', name: 'Oak', color: '#c4a579' },
    { id: 'off-white', name: 'Off-white', color: '#eee9de' },
    { id: 'charcoal', name: 'Charcoal', color: '#454545' },
  ] },
  { id: 'demo-chair', name: 'Dining chair', image: '/furniture/chair.svg', variants: [
    { id: 'oak', name: 'Oak', color: '#c4a579' },
    { id: 'charcoal', name: 'Charcoal', color: '#454545' },
  ] },
  { id: 'demo-side-table', name: 'Side table', image: '/furniture/side-table.svg', variants: [
    { id: 'off-white', name: 'Off-white', color: '#eee9de' },
    { id: 'oak', name: 'Oak', color: '#c4a579' },
  ] },
]

export function createPicks(): Pick[] {
  return demoProducts.slice(0, 2).map((product, index) => ({
    product, replacement: demoProducts[index + 2], variantId: product.variants[0]?.id ?? '', vote: null,
  }))
}

/** Consume a replacement once. Liking records a preference, never a placement. */
export function ratePick(pick: Pick, vote: 'like' | 'pass'): Pick {
  if (pick.vote) return pick
  if (vote === 'pass' && pick.replacement) {
    const product = pick.replacement
    return { product, variantId: product.variants[0]?.id ?? '', vote: null }
  }
  return { ...pick, vote }
}
