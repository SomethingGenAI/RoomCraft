import { useEffect, useRef } from 'react'
import { budgetCents, MAX_WISHES, wishCategories, type WishCategory, type WishesDraft } from './wishes'
import './ideas.css'

const styles = ['Scandinavian', 'Minimal', 'Industrial', 'Cosy', 'No preference']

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
  const wishList = useRef<HTMLDivElement>(null)
  const previousWishCount = useRef(wishes.messages.length)
  const budgetInvalid = budgetCents(wishes.budget) === null
  const showBudgetError = wishes.budgetTouched && budgetInvalid
  const wishLimit = wishes.messages.length >= MAX_WISHES

  useEffect(() => {
    const list = wishList.current
    if (list && wishes.messages.length > previousWishCount.current) list.scrollTop = list.scrollHeight
    previousWishCount.current = wishes.messages.length
  }, [wishes.messages.length])

  function addWish(event: React.SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    const text = wishes.message.trim()
    if (!text || wishLimit) return
    onChange({ ...wishes, messages: [...wishes.messages, { id: crypto.randomUUID(), text }], message: '' })
  }

  function toggleCategory(category: WishCategory) {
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
        <div ref={wishList} className="ideas-messages" role="log" tabIndex={0} aria-label="Room wishes" aria-live="polite" aria-relevant="additions">
          {!wishes.messages.length && <p className="ideas-empty">No wishes yet. Add what matters to you below.</p>}
          {wishes.messages.map(({ id, text }, index) => (
            <div className="ideas-message" key={id}>
              <IdeasIcon name="note" /><p>{text}</p>
              <button type="button" className="ideas-remove" aria-label={`Remove wish ${index + 1}`}
                onClick={() => onChange({ ...wishes, messages: wishes.messages.filter(wish => wish.id !== id) })}><IdeasIcon name="close" /></button>
            </div>
          ))}
        </div>
        <form className="ideas-composer" onSubmit={addWish}>
          <label htmlFor="room-wish">Your room wish</label>
          <div className="ideas-compose-box">
            <textarea id="room-wish" rows={3} maxLength={2000} value={wishes.message}
              onChange={event => onChange({ ...wishes, message: event.target.value })} placeholder="A calm place to study, warm wood, and room for friends…" />
            <div className="ideas-compose-actions"><span role="status">{wishLimit ? `Limit of ${MAX_WISHES} wishes reached. Remove one to add another.` : 'Describe it in your own words.'}</span>
              <button type="submit" className="primary" disabled={!wishes.message.trim() || wishLimit}><IdeasIcon name="plus" />Add wish</button>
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
              aria-invalid={showBudgetError}
              onBlur={() => onChange({ ...wishes, budgetTouched: true })}
              onChange={event => onChange({ ...wishes, budgetTouched: true, budget: event.target.value })} />
          </div>
          <p id="budget-help">
            <span role="alert" aria-atomic="true">{showBudgetError ? 'Enter €0–€100,000 with up to two decimal places.' : ''}</span>
            {!showBudgetError && 'Your total limit, including delivery.'}
          </p>
        </div>
        <fieldset>
          <legend>What do you need? <small>{wishes.mustHave.length} selected</small></legend>
          <p>Choose must-haves. Leave empty to keep your options open.</p>
          <div className="ideas-options">{wishCategories.map(({ id, label }) => (
            <button type="button" key={id} aria-pressed={wishes.mustHave.includes(id)}
              onClick={() => toggleCategory(id)}><IdeasIcon name="check" />{label}</button>
          ))}</div>
        </fieldset>
      </section>
    </div>
  )
}
