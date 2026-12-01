import { useState } from 'react'
import { budgetCents, type WishesDraft } from './wishes'
import './ideas.css'

const styles = ['Scandinavian', 'Minimal', 'Industrial', 'Cosy', 'No preference']
const categories = ['Bed', 'Desk', 'Chair', 'Wardrobe', 'Shelving', 'Sofa', 'Lighting']

export default function IdeasPage({ wishes, onChange }: {
  wishes: WishesDraft
  onChange: (wishes: WishesDraft) => void
}) {
  const [budgetTouched, setBudgetTouched] = useState(false)
  const budgetInvalid = budgetCents(wishes.budget) === null

  function addWish(event: React.SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    const text = wishes.message.trim()
    if (!text) return
    onChange({ ...wishes, messages: [...wishes.messages, text], message: '' })
  }

  function toggleCategory(category: string) {
    const selected = wishes.mustHave.includes(category)
    onChange({ ...wishes, mustHave: selected
      ? wishes.mustHave.filter(item => item !== category)
      : [...wishes.mustHave, category] })
  }

  return (
    <div className="ideas-layout">
      <section className="ideas-chat" aria-labelledby="ideas-chat-title">
        <div className="ideas-heading">
          <h2 id="ideas-chat-title">What would you like to change?</h2>
          <span>Room wishes</span>
        </div>
        <div className="ideas-messages" role="log" aria-label="Room wishes" aria-live="polite" aria-relevant="additions">
          <p className="ideas-prompt">Tell us about your routine, favourite materials or the feeling you want. What matters most to you?</p>
          {wishes.messages.map((text, index) => <p className="ideas-message" key={index}><span className="sr-only">You: </span>{text}</p>)}
        </div>
        <form className="ideas-composer" onSubmit={addWish}>
          <label className="sr-only" htmlFor="room-wish">Your room wish</label>
          <textarea id="room-wish" rows={2} maxLength={2000} value={wishes.message}
            onChange={event => onChange({ ...wishes, message: event.target.value })} placeholder="A calm place to study, warm wood, and room for friends…" />
          <button type="submit" className="primary" disabled={!wishes.message.trim()}>Add wish</button>
        </form>
        <p className="ideas-note">Wishes stay in this session. AI replies and furniture planning are not connected yet.</p>
      </section>

      <section className="ideas-preferences" aria-label="Planning preferences">
        <fieldset>
          <legend>How should it feel?</legend>
          <div className="ideas-options">{styles.map(style => (
            <button type="button" key={style} aria-pressed={wishes.style === style}
              onClick={() => onChange({ ...wishes, style })}>{style}</button>
          ))}</div>
        </fieldset>
        <div className="ideas-budget">
          <label htmlFor="furniture-budget">Furniture budget (€)</label>
          <input id="furniture-budget" type="number" min="0" max="100000" step="0.01" required
            value={wishes.budget} placeholder="e.g. 700" aria-describedby="budget-help"
            aria-invalid={budgetTouched && budgetInvalid}
            onBlur={() => setBudgetTouched(true)}
            onChange={event => { setBudgetTouched(true); onChange({ ...wishes, budget: event.target.value }) }} />
          <p id="budget-help" role={budgetTouched && budgetInvalid ? 'alert' : undefined}>
            {budgetTouched && budgetInvalid ? 'Enter €0–€100,000 with up to two decimal places.' : 'Your total limit, including delivery.'}
          </p>
        </div>
        <fieldset>
          <legend>What do you need?</legend>
          <p>Choose must-haves. Leave empty to keep your options open.</p>
          <div className="ideas-options">{categories.map(category => (
            <button type="button" key={category} aria-pressed={wishes.mustHave.includes(category)}
              onClick={() => toggleCategory(category)}>{category}</button>
          ))}</div>
        </fieldset>
      </section>
    </div>
  )
}
