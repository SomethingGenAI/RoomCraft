/** Local intake only; map to the shared API contract when wish intake is agreed. */
export interface WishesDraft {
  messages: string[]
  message: string
  style: string
  budget: string
  mustHave: string[]
}

export function emptyWishes(): WishesDraft {
  return { messages: [], message: '', style: '', budget: '', mustHave: [] }
}

/** Parse user-entered euros exactly, without floating-point money arithmetic. */
export function budgetCents(value: string): number | null {
  if (!/^\d{1,6}(\.\d{1,2})?$/.test(value)) return null
  const [euros, cents = ''] = value.split('.')
  const amount = Number(euros) * 100 + Number(cents.padEnd(2, '0'))
  return amount <= 10_000_000 ? amount : null
}
