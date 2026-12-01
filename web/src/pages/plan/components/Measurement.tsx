type Props = { name: string; label: string; value: number; min?: number }

/** Shared centimetre field with native number steppers. */
export function Measurement({ name, label, value, min = 0 }: Props) {
  return (
    <label className="field">
      {label}
      <span className="input-unit">
        <input aria-label={`${label} (cm)`} name={name} type="number"
          min={min} max="850" step="1" defaultValue={value} required />
        <span>cm</span>
      </span>
    </label>
  )
}
