export const wishCategories = [
  { id: 'bed', label: 'Bed' },
  { id: 'desk', label: 'Desk' },
  { id: 'chair', label: 'Chair' },
  { id: 'wardrobe', label: 'Wardrobe' },
  { id: 'shelf', label: 'Shelving' },
  { id: 'sofa', label: 'Sofa' },
  { id: 'lamp', label: 'Lighting' },
] as const

export type WishCategory = typeof wishCategories[number]['id']

/** Local intake only; map to the shared API contract when wish intake is agreed. */
export interface WishesDraft {
  messages: { id: string; text: string }[]
  message: string
  style: string
  budget: string
  budgetTouched: boolean
  mustHave: WishCategory[]
}

export function emptyWishes(): WishesDraft {
  return { messages: [], message: '', style: '', budget: '', budgetTouched: false, mustHave: [] }
}

export const MAX_WISHES = 20

/** Parse user-entered euros exactly, without floating-point money arithmetic. */
export function budgetCents(value: string): number | null {
  if (!/^\d{1,6}(\.\d{1,2})?$/.test(value)) return null
  const [euros, cents = ''] = value.split('.')
  const amount = Number(euros) * 100 + Number(cents.padEnd(2, '0'))
  return amount <= 10_000_000 ? amount : null
}
