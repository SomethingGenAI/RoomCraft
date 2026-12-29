import { capMeasurement } from './measurementInput'

type Props = { name: string; label: string; value: number; min?: number; max?: number }

/** Shared centimetre field with native number steppers. */
export function Measurement({ name, label, value, min = 0, max = 850 }: Props) {
  return (
    <label className="field">
      {label}
      <span className="input-unit">
        <input aria-label={`${label} (cm)`} name={name} type="number"
          onChange={event => capMeasurement(event.currentTarget)} min={min} max={max} step="1" defaultValue={value} required />
        <span>cm</span>
      </span>
    </label>
  )
}
