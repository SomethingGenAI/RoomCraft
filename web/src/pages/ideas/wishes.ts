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
  styleVotes: Record<string, 'like' | 'pass'>
}

export function emptyWishes(): WishesDraft {
  return { messages: [], message: '', style: '', budget: '', budgetTouched: false, mustHave: [], styleVotes: {} }
}

/** Room style options offered in Ideas and as style pills in Picks. */
export const roomStyles = ['Scandinavian', 'Minimal', 'Industrial', 'Cosy', 'No preference'] as const

export const MAX_WISHES = 20
export const MAX_WISH_LENGTH = 2000

/** Accept whole euros from the user; domain money remains integer cents. */
export function budgetCents(value: string): number | null {
  if (!/^\d{1,6}$/.test(value)) return null
  const amount = Number(value) * 100
  return amount <= 10_000_000 ? amount : null
}
