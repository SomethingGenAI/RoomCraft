import { wallNames } from '../model/room'

/** Short sets of alternatives stay inside the panel, including at browser zoom. */
export function InlineChoice({ label, name, value, options, onChoose }: {
  label: string
  name: string
  value: string
  options: [string, string][]
  onChoose?: (choice: string) => void
}) {
  return <fieldset className="rc-choice">
    <legend>{label}</legend>
    <div>
      {options.map(([id, title]) =>
        <label key={id}>
          <input type="radio" name={name} value={id} checked={value === id}
            onChange={() => onChoose?.(id)}/>
          <span>{title}</span>
        </label>
      )}
    </div>
  </fieldset>
}

export function WallChoice({ wall, label = 'Wall', onChange }: {
  wall: number
  label?: string
  onChange?: (wall: number) => void
}) {
  return <InlineChoice label={label} name="wall" value={String(wall)}
    options={wallNames.map((name, i) => [String(i), name.replace(' wall', '')])}
    onChoose={id => onChange?.(Number(id))}/>
}
