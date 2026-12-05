/** ISO source dates stay in UTC; displaying them never implies a current price. */
export function priceCheckedLabel(sourceDate?: string | null): string {
  return `Price checked: ${sourceDate ? sourceDate.slice(0, 10) : 'unavailable'}`
}
