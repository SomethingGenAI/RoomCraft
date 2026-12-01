import { useState } from 'react'
import { budgetCents, type WishesDraft } from './wishes'
import './ideas.css'

const styles = ['Scandinavian', 'Minimal', 'Industrial', 'Cosy', 'No preference']
const categories = ['Bed', 'Desk', 'Chair', 'Wardrobe', 'Shelving', 'Sofa', 'Lighting']

// Small line icons from the supplied Ideas reference.
function IdeasIcon({ name }: { name: 'note' | 'close' | 'plus' | 'check' | 'sliders' }) {
  const paths = {
    note: 'M4 3h16v18H4zM8 8h8m-8 4h8m-8 4h5',
    close: 'm6 6 12 12M18 6 6 18',
    plus: 'M12 5v14m-7-7h14',
    check: 'm5 12 4 4L19 6',
    sliders: 'M4 6h16M4 12h16M4 18h16M9 3v6m6 0v6m-4 0v6',
  }
  return <svg className="ideas-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.55" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={paths[name]} /></svg>
}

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
    <div className="ideas-layout" aria-label="Room ideas">
      <section className="ideas-chat" aria-labelledby="ideas-chat-title">
        <div className="ideas-panel-head">
          <strong>Room wishes</strong>
          <span><IdeasIcon name="note" />{wishes.messages.length} {wishes.messages.length === 1 ? 'wish' : 'wishes'}</span>
        </div>
        <div className="ideas-brief">
          <h2 id="ideas-chat-title">What would you like to change?</h2>
          <p>Tell us about your routine, favourite materials or the feeling you want. What matters most to you?</p>
        </div>
        <div className="ideas-messages" role="log" aria-label="Room wishes" aria-live="polite" aria-relevant="additions">
          {!wishes.messages.length && <p className="ideas-empty">No wishes yet. Add what matters to you below.</p>}
          {wishes.messages.map((text, index) => (
            <div className="ideas-message" key={index}>
              <IdeasIcon name="note" /><p>{text}</p>
              <button type="button" className="ideas-remove" aria-label={`Remove wish ${index + 1}`}
                onClick={() => onChange({ ...wishes, messages: wishes.messages.filter((_, position) => position !== index) })}><IdeasIcon name="close" /></button>
            </div>
          ))}
        </div>
        <form className="ideas-composer" onSubmit={addWish}>
          <label htmlFor="room-wish">Your room wish</label>
          <div className="ideas-compose-box">
            <textarea id="room-wish" rows={3} maxLength={2000} value={wishes.message}
              onChange={event => onChange({ ...wishes, message: event.target.value })} placeholder="A calm place to study, warm wood, and room for friends…" />
            <div className="ideas-compose-actions"><span>Describe it in your own words.</span>
              <button type="submit" className="primary" disabled={!wishes.message.trim()}><IdeasIcon name="plus" />Add wish</button>
            </div>
          </div>
        </form>
      </section>

      <section className="ideas-preferences" aria-label="Planning preferences">
        <div className="ideas-panel-head"><strong>Room preferences</strong><IdeasIcon name="sliders" /></div>
        <fieldset>
          <legend>How should it feel? <small>Choose one</small></legend>
          <p>Pick the direction that feels most like you.</p>
          <div className="ideas-options">{styles.map(style => (
            <button type="button" key={style} aria-pressed={wishes.style === style}
              onClick={() => onChange({ ...wishes, style })}><IdeasIcon name="check" />{style}</button>
          ))}</div>
        </fieldset>
        <div className="ideas-budget">
          <label htmlFor="furniture-budget">Furniture budget (€)</label>
          <div className="ideas-money"><span aria-hidden="true">€</span>
            <input id="furniture-budget" type="number" inputMode="decimal" min="0" max="100000" step="0.01" required
              value={wishes.budget} placeholder="e.g. 700" aria-describedby="budget-help"
              aria-invalid={budgetTouched && budgetInvalid}
              onBlur={() => setBudgetTouched(true)}
              onChange={event => { setBudgetTouched(true); onChange({ ...wishes, budget: event.target.value }) }} />
          </div>
          <p id="budget-help" role={budgetTouched && budgetInvalid ? 'alert' : undefined}>
            {budgetTouched && budgetInvalid ? 'Enter €0–€100,000 with up to two decimal places.' : 'Your total limit, including delivery.'}
          </p>
        </div>
        <fieldset>
          <legend>What do you need? <small>{wishes.mustHave.length} selected</small></legend>
          <p>Choose must-haves. Leave empty to keep your options open.</p>
          <div className="ideas-options">{categories.map(category => (
            <button type="button" key={category} aria-pressed={wishes.mustHave.includes(category)}
              onClick={() => toggleCategory(category)}><IdeasIcon name="check" />{category}</button>
          ))}</div>
        </fieldset>
      </section>
    </div>
  )
}
