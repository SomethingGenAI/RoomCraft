import { expect, test } from 'vitest'
import { budgetCents } from './wishes'

test('converts valid euro amounts to exact cents and rejects invalid budgets', () => {
  for (const [input, cents] of [['0', 0], ['0.01', 1], ['19.9', 1990], ['700.29', 70029], ['100000', 10000000]] as const) {
    expect(budgetCents(input)).toBe(cents)
  }
  for (const input of ['', '-1', '1.001', '100000.01', 'Infinity', '1e3', 'abc']) {
    expect(budgetCents(input)).toBeNull()
  }
})
