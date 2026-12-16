import { useEffect, useRef, useState } from 'react'
import PicksPage from '../picks/PicksPage'
import InspirationBoard from './InspirationBoard'
import type { Pick } from '../picks/picks'
import { budgetCents, MAX_WISHES, MAX_WISH_LENGTH, roomStyles, wishCategories, type WishCategory, type WishesDraft } from './wishes'
import './ideas.css'

// Small line icons from the supplied Ideas reference.
const icons = {
  note: 'M4 3h16v18H4zM8 8h8m-8 4h8m-8 4h5',
  close: 'm6 6 12 12M18 6 6 18',
  plus: 'M12 5v14m-7-7h14',
  check: 'm5 12 4 4L19 6',
}

function IdeasIcon({ name }: { name: keyof typeof icons }) {
  return <svg className="ideas-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.55" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={icons[name]} /></svg>
}

const modes = [
  { id: 'style', label: 'Style pills' },
  { id: 'rooms', label: 'Room styles' },
  { id: 'furniture', label: 'Furniture likes' },
] as const

type Mode = typeof modes[number]['id']

export default function IdeasPage({ wishes, onChange, picks = [], onPicksChange, loading = false, error = '', onRetry }: {
  wishes: WishesDraft
  onChange: (wishes: WishesDraft) => void
  picks?: Pick[]
  onPicksChange?: (picks: Pick[]) => void
  loading?: boolean
  error?: string
  onRetry?: () => void
}) {
  // Style pills stay the default view; furniture likes are one tap away.
  const [mode, setMode] = useState<Mode>('style')
  const wishList = useRef<HTMLDivElement>(null)
  const composer = useRef<HTMLTextAreaElement>(null)
  const previousWishCount = useRef(wishes.messages.length)
  const showBudgetError = wishes.budgetTouched && budgetCents(wishes.budget) === null
  const text = wishes.message.trim()
  const wishLimit = wishes.messages.length >= MAX_WISHES
  const wishTooLong = text.length > MAX_WISH_LENGTH
  const canAddWish = !!text && !wishLimit && !wishTooLong
  const budgetMissing = budgetCents(wishes.budget) === null

  let wishHelp = 'Describe it in your own words.'
  if (wishLimit) wishHelp = `Limit of ${MAX_WISHES} wishes reached. Remove one to add another.`
  if (wishTooLong) wishHelp = `Use up to ${MAX_WISH_LENGTH} characters.`

  useEffect(() => {
    const list = wishList.current
    if (list && wishes.messages.length > previousWishCount.current) list.scrollTop = list.scrollHeight
    previousWishCount.current = wishes.messages.length
  }, [wishes.messages.length])

  function addWish(event: React.SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!canAddWish) return
    onChange({ ...wishes, messages: [...wishes.messages, { id: crypto.randomUUID(), text }], message: '' })
    composer.current?.focus()
  }

  /** Keep keyboard focus near the removed row, or return to the composer. */
  function removeWish(id: string, index: number) {
    const buttons = wishList.current?.querySelectorAll<HTMLButtonElement>('button')
    const nextFocus = buttons?.[index + 1] ?? buttons?.[index - 1] ?? composer.current
    nextFocus?.focus()
    onChange({ ...wishes, messages: wishes.messages.filter(wish => wish.id !== id) })
  }

  function toggleCategory(category: WishCategory) {
    const mustHave = wishes.mustHave.includes(category)
      ? wishes.mustHave.filter(item => item !== category)
      : [...wishes.mustHave, category]
    onChange({ ...wishes, mustHave })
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
                onClick={() => removeWish(id, index)}><IdeasIcon name="close" /></button>
            </div>
          ))}
        </div>
        <form className="ideas-composer" onSubmit={addWish}>
          <label htmlFor="room-wish">Your room wish</label>
          <div className="ideas-compose-box">
            <textarea ref={composer} id="room-wish" rows={3} maxLength={MAX_WISH_LENGTH} value={wishes.message}
              aria-invalid={wishTooLong} aria-describedby="wish-help"
              onChange={event => onChange({ ...wishes, message: event.target.value })} placeholder="A calm place to study, warm wood, and room for friends…" />
            <div className="ideas-compose-actions"><span id="wish-help" role="status">{wishHelp}</span>
              <button type="submit" className="primary" disabled={!canAddWish}><IdeasIcon name="plus" />Add wish</button>
            </div>
          </div>
        </form>
      </section>

      <section className="ideas-preferences" aria-label="Planning preferences">
        <div className="ideas-panel-head"><strong>Room preferences</strong></div>
        <div role="tablist" aria-label="Preferences view" className="ideas-modes">
          {modes.map(({ id, label }) => <button key={id} type="button" role="tab" aria-selected={mode === id} aria-pressed={mode === id} onClick={() => setMode(id)}>{label}</button>)}
        </div>
        <div className="ideas-mode-panel">
          {mode === 'style' && <fieldset>
            <legend>How should it feel? <small>Choose one</small></legend>
            <p>Pick the direction that feels most like you.</p>
            <div className="ideas-options">{roomStyles.map(style => (
              <button type="button" key={style} aria-pressed={wishes.style === style}
                onClick={() => onChange({ ...wishes, style })}><IdeasIcon name="check" />{style}</button>
            ))}</div>
          </fieldset>}
          {mode === 'rooms' && <InspirationBoard votes={wishes.styleVotes}
            onVote={(id, vote, style) => {
              const styleVotes = { ...wishes.styleVotes }
              if (vote) styleVotes[id] = vote
              else delete styleVotes[id]
              // Liking a room also picks its style, so it feeds the furniture suggestions.
              onChange(vote === 'like' ? { ...wishes, styleVotes, style } : { ...wishes, styleVotes })
            }} />}
          {mode === 'furniture' && (budgetMissing
            ? <p className="ideas-mode-note">Enter a furniture budget below to see suggestions.</p>
            : <PicksPage picks={picks} onChange={onPicksChange ?? (() => {})} loading={loading} error={error} onRetry={onRetry} />)}
        </div>
        <div className="ideas-budget">
          <label htmlFor="furniture-budget">Furniture budget (€)</label>
          <div className="ideas-money"><span aria-hidden="true">€</span>
            <input id="furniture-budget" type="number" inputMode="numeric" min="0" max="100000" step="1" required
              value={wishes.budget} placeholder="e.g. 700" aria-describedby="budget-help"
              aria-invalid={showBudgetError}
              onBlur={() => onChange({ ...wishes, budgetTouched: true })}
              onChange={event => onChange({ ...wishes, budgetTouched: true, budget: event.target.value })} />
          </div>
          <p id="budget-help">
            <span role="alert" aria-atomic="true">{showBudgetError ? 'Enter €0–€100,000 in whole euros.' : ''}</span>
            {!showBudgetError && 'Your total limit.'}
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
