import type { ComponentProps } from 'react'
import type { Category } from '../../../schema/ts/roomcraft'
import { budgetCents, MAX_WISH_LENGTH, roomStyles, wishCategories, wishCategory, type WishesDraft } from '../pages/ideas/wishes'
import { StyleMatch } from './StyleMatch'

// Soft material, wood and accent from the inspiration palettes in #90.
// The colours illustrate a style. Only votes on products enter Style match.
const colours = {
  Scandinavian: ['#f7f4ee', '#d8b68a', '#9fb6c7'],
  Minimal: ['#ffffff', '#cfc9bf', '#2f2e2b'],
  Industrial: ['#b1a695', '#7a5c42', '#3b3a38'],
  Cosy: ['#f3e7d6', '#b07c4e', '#b4654a'],
}

type Props = ComponentProps<typeof StyleMatch> & {
  update: (next: WishesDraft) => void
  required?: Category[]
  previous?: Category[]
}

export function Wishes({ source, wishes, start, required = [], previous = [], update }: Props) {
  // Let the user see and edit requirements picked up from the last successful chat.
  // An explicit change replaces the set, preserving the other categories.
  const selected = [...new Set([...wishes.mustHave, ...required.map(wishCategory)])]
  // Keep a chat-only category visible while the user is changing the set.
  const options = [...new Set([...wishCategories.map(c => c.id), ...previous.map(wishCategory), ...selected])]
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
          onClick={() => update({...wishes, style})}>
          {name}
          {style && <span aria-hidden="true" className="rc-swatches">
            {colours[style].map(background => <i key={background} style={{background}}/>)}
          </span>}
        </button>
      })}
    </div>
    <StyleMatch source={source} wishes={wishes} start={start}/>
    <h3>Must-haves</h3>
    {selected.some(c => !wishes.mustHave.includes(c)) && <p>Includes your last plan’s requirements.</p>}
    <div className="rc-pairs" role="group" aria-label="Must-haves">
      {options.map(id => {
        const on = selected.includes(id)
        const label = wishCategories.find(c => c.id === id)?.label ?? id[0].toUpperCase()+id.slice(1).replaceAll('_',' ')
        return <button key={id} aria-pressed={on} disabled={!on && selected.length >= 7}
          onClick={() => update({...wishes, requirementsRevision:(wishes.requirementsRevision ?? 0)+1,
            mustHave: on ? selected.filter(x => x !== id) : [...selected, id]})}>
          {on && <span aria-hidden="true">✓</span>}{label}
        </button>
      })}
    </div>
    {selected.length >= 7 && options.length > 7 && <p>Choose up to seven must-haves. Deselect one to choose another.</p>}
    <h3>Additional preferences (optional)</h3>
    <textarea aria-label="Additional preferences" maxLength={MAX_WISH_LENGTH} rows={4} value={wishes.message}
      placeholder="Dark wood, a desk near the window…" onChange={event => {
        const message = event.target.value
        update({...wishes, mustHave: selected,
          message, messages: message.trim() ? [{id:'brief', text:message}] : []})
      }}/>
  </>
}
