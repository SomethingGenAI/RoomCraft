import type { Category } from '../../../../schema/ts/roomcraft'

export const roomStyles = ['Scandinavian', 'Minimal', 'Industrial', 'Cosy', 'No preference'] as const

export const wishCategories = [
  { id: 'bed', label: 'Bed' },
  { id: 'desk', label: 'Desk' },
  { id: 'chair', label: 'Chair' },
  { id: 'wardrobe', label: 'Wardrobe' },
  { id: 'shelf', label: 'Shelving' },
  { id: 'sofa', label: 'Sofa' },
  { id: 'lamp', label: 'Lighting' },
] as const

// Chat also accepts categories beyond the seven common quick picks.
export type WishCategory = Exclude<Category, 'shelving' | 'lighting'> | 'shelf' | 'lamp'

export function intakeCategory(id: WishCategory): Category {
  return id === 'shelf' ? 'shelving' : id === 'lamp' ? 'lighting' : id
}

export function wishCategory(category: Category): WishCategory {
  return category === 'shelving' ? 'shelf' : category === 'lighting' ? 'lamp' : category
}

/** Local intake only; map to the shared API contract when wish intake is agreed. */
export interface WishesDraft {
  messages: { id: string; text: string }[]
  message: string
  style: string
  budget: string
  budgetTouched: boolean
  mustHave: WishCategory[]
  /** Deselecting the only chat-inferred requirement can leave the same empty
   * button list we started with. The new choice must still supersede chat. */
  requirementsRevision?: number
}

export function emptyWishes(): WishesDraft {
  return { messages: [], message: '', style: '', budget: '', budgetTouched: false, mustHave: [] }
}

export const MAX_WISHES = 20
export const MAX_WISH_LENGTH = 2000

/** Accept whole euros from the user; domain money remains integer cents. */
export function budgetCents(value: string): number | null {
  if (!/^\d{1,6}$/.test(value)) return null
  const amount = Number(value) * 100
  return amount <= 10_000_000 ? amount : null
}
