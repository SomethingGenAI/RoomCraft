import type { MockItem } from '../furnish/mocks'
import { studioProducts } from '../furnish/products'
import type { RoomDraft } from '../plan/model/room'
import type { reviewItems } from './review'

export type ReviewRow = ReturnType<typeof reviewItems>[number] & { drawingName?: string }

// Review-only sample estimates, explicitly requested by Dennis. Never catalogue facts.
// The three reference products retain the supplied HTML's prices and total delivery.
const estimates: Record<string, [number, number]> = {
  lagkapten: [3999, 990], vadehavet: [17900, 900], 'trappedal-shelf': [5000, 600],
  linnmon: [2999, 990], micke: [4999, 990], felia: [9999, 900], neiden: [5999, 990],
  vihals: [9999, 990], kleppstad: [9999, 990], brimnes: [14999, 990], billy: [3999, 990],
  kallax: [4999, 990], poang: [7999, 990], tamholt: [6999, 900], ellinge: [19999, 900], billund: [17999, 900],
}

/** Use the saved furnishings, including their edited measurements; owned items cost nothing. */
export function draftItems(room: RoomDraft, mocks: MockItem[]): ReviewRow[] {
  return [...room.owned_items.filter(item => item.mode !== 'replace'), ...mocks].map(item => {
    const mock = mocks.includes(item)
    const product = mock ? studioProducts.find(product => product.id === (item as MockItem).product_id) : undefined
    const estimate = product && estimates[product.id]
    return { id: item.id, name: item.label, owned: !mock, w_cm: item.w_cm, d_cm: item.d_cm, height_cm: item.height_cm,
      placement: { item: item.id, ...(item.placement ?? { x_cm: 0, y_cm: 0, rotation: 0 as const }) },
      price: mock && estimate ? estimate[0] : 0, delivery: mock && estimate ? estimate[1] : 0,
      image: product?.image ?? '', description: product?.description ?? '', store: product?.store ?? '', url: product?.url ?? '',
      drawingName: product?.preset.name ?? item.label,
      unpriced: mock && !estimate, checked: null,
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
