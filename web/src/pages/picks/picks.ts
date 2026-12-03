export interface PickProduct {
  id: string
  name: string
  image: string
  variants: { id: string; name: string; color: string }[]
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
