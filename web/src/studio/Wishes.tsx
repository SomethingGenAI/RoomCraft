import type { ComponentProps } from 'react'
import { budgetCents, MAX_WISH_LENGTH, roomStyles, wishCategories, type WishesDraft } from '../pages/ideas/wishes'
import { StyleMatch } from './StyleMatch'

type Props = ComponentProps<typeof StyleMatch> & {
  update: (next: WishesDraft) => void
  required?: string[]
}

export function Wishes({ source, wishes, start, required, update }: Props) {
  // Let the user see and edit requirements picked up from the last successful chat.
  // An explicit change replaces the set, preserving the other categories.
  const selected = wishCategories.map(c => c.id).filter(id =>
    wishes.mustHave.includes(id) ||
    required?.includes(id === 'shelf' ? 'shelving' : id === 'lamp' ? 'lighting' : id))
  return <>
    <h3>Furniture budget</h3>
    <label>Maximum spend in euros
      <input type="number" min={1} max={100000} value={wishes.budget} aria-invalid={!budgetCents(wishes.budget)}
        onChange={event => update({...wishes, budget: event.target.value})}/>
    </label>
    {!budgetCents(wishes.budget) && <p className="field-error" role="alert">Enter a whole amount from €1 to €100,000.</p>}
    <h3>Room style</h3>
    <div className="rc-pairs rc-styles" role="group" aria-label="Room style">
      {roomStyles.map(name => {
        const style = name === 'No preference' ? '' : name
        return <button key={name} aria-pressed={wishes.style === style}
          onClick={() => update({...wishes, style})}>{name}</button>
      })}
    </div>
    <StyleMatch key={JSON.stringify([wishes.style, wishes.budget, wishes.message])}
      source={source} wishes={wishes} start={start}/>
    <h3>Must-haves</h3>
    {selected.some(c => !wishes.mustHave.includes(c)) && <p>Includes your last plan’s requirements.</p>}
    <div className="rc-pairs" role="group" aria-label="Must-haves">
      {wishCategories.map(({id, label}) => {
        const on = selected.includes(id)
        return <button key={id} aria-pressed={on}
          onClick={() => update({...wishes, mustHave: on ? selected.filter(x => x !== id) : [...selected, id]})}>
          {on && <span aria-hidden="true">✓</span>}{label}
        </button>
      })}
    </div>
    <h3>Additional preferences (optional)</h3>
    <textarea aria-label="Additional preferences" maxLength={MAX_WISH_LENGTH} rows={4} value={wishes.message}
      placeholder="Dark wood, a desk near the window…" onChange={event => {
        const message = event.target.value
        update({...wishes, mustHave: selected,
          message, messages: message.trim() ? [{id:'brief', text:message}] : []})
      }}/>
  </>
}
