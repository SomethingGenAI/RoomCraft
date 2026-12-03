import { expect, test } from 'vitest'
import { budgetCents } from './wishes'

test('converts whole euros to cents and rejects fractional or invalid budgets', () => {
  for (const [input, cents] of [['0', 0], ['1', 100], ['700', 70000], ['100000', 10000000]] as const) {
    expect(budgetCents(input)).toBe(cents)
  }
  for (const input of ['', '-1', '0.01', '19.9', '700.29', '1.001', '100001', '100000.01', 'Infinity', '1e3', 'abc']) {
    expect(budgetCents(input)).toBeNull()
  }
})
