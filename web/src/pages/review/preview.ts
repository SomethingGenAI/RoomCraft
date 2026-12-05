import type { MockItem } from '../furnish/mocks'
import { studioProducts } from '../furnish/products.fixture'
import type { RoomDraft } from '../plan/model/room'
import type { reviewItems } from './review'

export type ReviewRow = ReturnType<typeof reviewItems>[number] & { drawingName?: string }

// Review-only sample delivery estimates. Prices reuse Furnish's fictional demo values.
// Neither the mock prices nor delivery estimates are production catalogue/solver input.
const deliveryEstimates: Record<string, number> = {
  lagkapten: 990, vadehavet: 900, 'trappedal-shelf': 600,
  linnmon: 990, micke: 990, felia: 900, neiden: 990, vihals: 990, kleppstad: 990,
  brimnes: 990, billy: 990, kallax: 990, poang: 990, tamholt: 900, ellinge: 900, billund: 900,
}

/** Use the saved furnishings, including their edited measurements; owned items cost nothing. */
export function draftItems(room: RoomDraft, mocks: MockItem[]): ReviewRow[] {
  return [...room.owned_items.filter(item => item.mode !== 'replace'), ...mocks].map(item => {
    const mock = mocks.includes(item)
    const product = mock ? studioProducts.find(product => product.id === (item as MockItem).product_id) : undefined
    const delivery = product && deliveryEstimates[product.id]
    return { id: item.id, name: item.label, owned: !mock, w_cm: item.w_cm, d_cm: item.d_cm, height_cm: item.height_cm,
      placement: { item: item.id, ...(item.placement ?? { x_cm: 0, y_cm: 0, rotation: 0 as const }) },
      price: product?.demoPriceCents ?? 0, delivery: delivery ?? 0,
      image: product?.image ?? '', description: product?.description ?? '', store: product?.store ?? '', url: product?.url ?? '',
      drawingName: product?.preset.name ?? item.label,
      unpriced: mock && !product, checked: null,
    }
  })
}

/** Polygon area for presentation, also correct for an L-shaped measured outline. */
export function floorArea(room: RoomDraft): number {
  return Math.abs(room.outline.reduce((sum, point, index) => {
    const next = room.outline[(index + 1) % room.outline.length]
    return sum + point.x_cm * next.y_cm - next.x_cm * point.y_cm
  }, 0)) / 20000
}
