import type { FurniturePreset } from '../plan/model/furniture'

export type StudioProduct = { id: string; name: string; description: string; store: string; url: string; image: string; category: string; demoPriceCents: number; preset: FurniturePreset }
export type ProductChoice = { product: StudioProduct; finish: string }
export const productDragType = 'application/roomcraft-product'
export const finishes = [{ id: 'white', name: 'White', color: '#eeeae1' }, { id: 'oak', name: 'Oak', color: '#c4a579' }, { id: 'charcoal', name: 'Charcoal', color: '#494846' }]

// Prices are fictional EUR demo values, not retailer quotes.
// Unverified fixtures from Dennis's HTML reference. Never catalogue or solver input.
export const studioProducts: StudioProduct[] = [
  { id: 'linnmon', name: "LINNMON / ADILS", description: "White table",
    store: 'IKEA', url: 'https://www.ikea.com/de/de/p/linnmon-adils-tisch-weiss-s29932181/', image: '/furniture/studio/linnmon.webp', category: 'Desks',
    demoPriceCents: 3990, preset: { name: 'Desk', width: 100, depth: 60, height: 74 } },
  { id: 'trappedal-shelf', name: "TRAPPEDAL", description: "Oak-effect shelving with a black frame",
    store: 'JYSK', url: 'https://jysk.de/aufbewahrung/bucherregale-und-raumteiler/regal-trappedal-5-regale-schwarz-eiche-warm', image: '/furniture/studio/trappedal-shelf.webp', category: 'Storage',
    demoPriceCents: 6990, preset: { name: 'Shelf', width: 70, depth: 30, height: 109 } },
  { id: 'felia', name: "FELIA", description: "Light-grey upholstered chair",
    store: 'mömax', url: 'https://www.moemax.de/p/bessagi-home-sessel-felia-ca-71x92-5x79cm-samt-hellgrau-001130000201', image: '/furniture/studio/felia.webp', category: 'Seating',
    demoPriceCents: 12900, preset: { name: 'Armchair', width: 71, depth: 79, height: 93 } },
  { id: 'neiden', name: "NEIDEN", description: "Pine bed frame",
    store: 'IKEA', url: 'https://www.ikea.com/de/de/p/neiden-bettgestell-kiefer-40395245/', image: '/furniture/studio/neiden.webp', category: 'Beds',
    demoPriceCents: 5990, preset: { name: 'Bed', width: 94, depth: 205, height: 65 } },
  { id: 'vihals', name: "VIHALS", description: "White bed frame",
    store: 'IKEA', url: 'https://www.ikea.com/de/de/p/vihals-bettgestell-weiss-40602424/', image: '/furniture/studio/vihals.webp', category: 'Beds',
    demoPriceCents: 8990, preset: { name: 'Bed', width: 96, depth: 206, height: 66 } },
  { id: 'lagkapten', name: "LAGKAPTEN / ADILS", description: "Oak-effect desk",
    store: 'IKEA', url: 'https://www.ikea.com/de/de/p/lagkapten-adils-schreibtisch-eicheneff-wlas-schwarz-s69416884/', image: '/furniture/studio/lagkapten.webp', category: 'Desks',
    demoPriceCents: 6990, preset: { name: 'Desk', width: 120, depth: 60, height: 73 } },
  { id: 'micke', name: "MICKE", description: "Compact white desk",
    store: 'IKEA', url: 'https://www.ikea.com/de/de/p/micke-schreibtisch-weiss-30213076/', image: '/furniture/studio/micke.webp', category: 'Desks',
    demoPriceCents: 7990, preset: { name: 'Desk', width: 73, depth: 50, height: 75 } },
  { id: 'kleppstad', name: "KLEPPSTAD", description: "White two-door wardrobe",
    store: 'IKEA', url: 'https://www.ikea.com/de/de/p/kleppstad-schrank-mit-2-tueren-weiss-80437234/', image: '/furniture/studio/kleppstad.webp', category: 'Storage',
    demoPriceCents: 9990, preset: { name: 'Wardrobe', width: 79, depth: 55, height: 176 } },
  { id: 'brimnes', name: "BRIMNES", description: "Slim white wardrobe",
    store: 'IKEA', url: 'https://www.ikea.com/de/de/p/brimnes-kleiderschrank-2-tuerig-weiss-40400478/', image: '/furniture/studio/brimnes.webp', category: 'Storage',
    demoPriceCents: 11900, preset: { name: 'Wardrobe', width: 78, depth: 50, height: 190 } },
  { id: 'billy', name: "BILLY", description: "White bookcase",
    store: 'IKEA', url: 'https://www.ikea.com/de/de/p/billy-buecherregal-weiss-80263832/', image: '/furniture/studio/billy.webp', category: 'Storage',
    demoPriceCents: 4990, preset: { name: 'Shelf', width: 40, depth: 28, height: 106 } },
  { id: 'kallax', name: "KALLAX", description: "White cube shelf",
    store: 'IKEA', url: 'https://www.ikea.com/de/de/p/kallax-regal-weiss-20275814/', image: '/furniture/studio/kallax.webp', category: 'Storage',
    demoPriceCents: 5990, preset: { name: 'Shelf', width: 77, depth: 39, height: 77 } },
  { id: 'poang', name: "POÄNG", description: "Birch and beige armchair",
    store: 'IKEA', url: 'https://www.ikea.com/de/de/p/poaeng-sessel-birkenfurnier-knisa-hellbeige-s39240787/', image: '/furniture/studio/poang.webp', category: 'Seating',
    demoPriceCents: 9900, preset: { name: 'Armchair', width: 68, depth: 82, height: 100 } },
  { id: 'tamholt', name: "TAMHOLT", description: "White desk with natural wood legs",
    store: 'JYSK', url: 'https://jysk.de/buro/schreibtische/schreibtisch-tamholt-50x100-weiss-natur', image: '/furniture/studio/tamholt.webp', category: 'Desks',
    demoPriceCents: 8900, preset: { name: 'Desk', width: 100, depth: 50, height: 77 } },
  { id: 'vadehavet', name: "VADEHAVET", description: "Oak lounge chair with oatmeal upholstery",
    store: 'JYSK', url: 'https://jysk.de/wohnzimmer/sessel/sessel-vadehavet-natur-eiche-natur', image: '/furniture/studio/vadehavet.webp', category: 'Seating',
    demoPriceCents: 14900, preset: { name: 'Armchair', width: 70, depth: 76, height: 76 } },
  { id: 'ellinge', name: "ELLINGE", description: "Oak-effect storage bed",
    store: 'JYSK', url: 'https://jysk.de/schlafzimmer/betten/bettgestelle-lattenroste/bettgestelle/bettgestell-ellinge-90x200-m-stauraum', image: '/furniture/studio/ellinge.webp', category: 'Beds',
    demoPriceCents: 17900, preset: { name: 'Bed', width: 94, depth: 204, height: 35 } },
  { id: 'billund', name: "BILLUND", description: "White and oak-effect wardrobe",
    store: 'JYSK', url: 'https://jysk.de/aufbewahrung/kleiderschranke/kleiderschrank-billund-80x193-2-t-2-s-weiss-natur-eichefarben', image: '/furniture/studio/billund.webp', category: 'Storage',
    demoPriceCents: 15900, preset: { name: 'Wardrobe', width: 80, depth: 51, height: 193 } },
]

/** Accept only known fixture IDs and finishes, including external drops. */
export function readProductDrop(data: DataTransfer): ProductChoice | null {
  try {
    const choice = JSON.parse(data.getData(productDragType))
    const product = studioProducts.find(product => product.id === choice.productId)
    return product && finishes.some(finish => finish.id === choice.finish) ? { product, finish: choice.finish } : null
  } catch { return null }
}
