/** Cap the displayed value before the parent form reads and saves it. */
export function capMeasurement(input: HTMLInputElement): void {
  if (input.max && input.valueAsNumber > Number(input.max)) input.value = input.max
}

