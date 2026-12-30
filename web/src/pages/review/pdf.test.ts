import { expect, test } from 'vitest'
import { createRoom } from '../plan/model/sample'
import { createReviewPdf } from './pdf'
import type { ReviewRow } from './preview'

const room = createRoom(false)
const planImage = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGP4//8/AAX+Av4N70a4AAAAAElFTkSuQmCC'
const row: ReviewRow = {
  id: 'desk', name: 'LAGKAPTEN / ADILS', description: 'Oak-effect desk', image: '',
  owned: false, w_cm: 120, d_cm: 60, height_cm: 73, price: 3999, delivery: 990,
  store: 'IKEA', url: '', checked: null, unpriced: false,
  placement: { item: 'desk', x_cm: 0, y_cm: 0, rotation: 0 },
}

test('the room gets its own A4 page before furniture and costs', async () => {
  const pdf = await createReviewPdf({ room, planImage, rows: [row, row, row], total: 29389, budget: 45000, draft: true })
  expect(pdf.getNumberOfPages()).toBe(2)
  expect(pdf.internal.pageSize.getWidth()).toBeCloseTo(210)
  expect(pdf.output().startsWith('%PDF-')).toBe(true)
})

test('long shopping lists paginate instead of clipping the remaining rows', async () => {
  const pdf = await createReviewPdf({ room, planImage, rows: Array.from({ length: 24 }, (_, i) => ({ ...row, id: String(i) })), total: 119736, budget: 45000, draft: true })
  expect(pdf.getNumberOfPages()).toBeGreaterThan(2)
})

test.each([true, false])('visible demo and sample-price labels respect draft=%s', async draft => {
  const pdf = await createReviewPdf({ room, planImage, rows: [row], total: 4989, budget: 45000, draft })
  const pages = pdf.internal.pages.flat().join('\n')
  expect(pages).toContain('Demo')
  expect(pages).not.toContain('\\(AI\\)')
  expect(pages).not.toContain('Estimated delivery')
  if (draft) expect(pages).toContain('Sample prices, not verified')
  else expect(pages).not.toContain('Sample prices, not verified')
})
