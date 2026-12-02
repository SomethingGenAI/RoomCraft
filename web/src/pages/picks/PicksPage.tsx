import { useEffect, useRef, useState } from 'react'
import { ratePick, type Pick } from './picks'
import './picks.css'

interface Props {
  picks: Pick[]
  onChange: (picks: Pick[]) => void
}

export default function PicksPage({ picks, onChange }: Props) {
  return <section className="picks-page" aria-label="Furniture picks">
    <div className="picks-intro">
      <p>Demo picks · Try the choices below. Catalogue recommendations are not connected yet.</p>
      <p role="status">{picks.filter(pick => pick.vote === 'like').length} of {picks.length} liked</p>
    </div>
    <div className="picks-grid">
      {picks.map((pick, index) => <PickCard key={index} pick={pick} onChange={next => {
        onChange(picks.map((previous, position) => position === index ? next : previous))
      }} />)}
    </div>
    {!picks.length && <p>No suggestions available. You can continue without choosing.</p>}
    <p className="picks-note">Likes save your colour preference for this room. Nothing is placed or purchased. No furnishing plan has been verified.</p>
  </section>
}

function PickCard({ pick, onChange }: { pick: Pick; onChange: (pick: Pick) => void }) {
  const [feedback, setFeedback] = useState<{ vote: 'like' | 'pass'; previous: Pick } | null>(null)
  const locked = useRef(false)
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null)
  const shown = feedback?.previous ?? pick
  const displayedVote = feedback?.vote ?? pick.vote
  const { product } = shown
  const variant = product.variants.find(option => option.id === shown.variantId)

  useEffect(() => () => { if (timer.current) clearTimeout(timer.current) }, [])

  /** Save the choice immediately; keep its card visible during feedback. */
  function vote(value: 'like' | 'pass') {
    if (locked.current || pick.vote) return
    locked.current = true
    setFeedback({ vote: value, previous: pick })
    onChange(ratePick(pick, value))
    timer.current = setTimeout(() => { setFeedback(null); locked.current = false }, value === 'pass' ? 1500 : 800)
  }

  return <article className="pick-card" aria-label={product.name}>
    <div className="pick-art">
      <img src={product.image} alt={`${product.name} illustration; colours are selected below`} />
      <span className="pick-demo">Illustration</span>
      {displayedVote && <div className={`pick-feedback ${displayedVote}`} aria-hidden="true">
        <span>
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-label={displayedVote === 'like' ? 'Liked' : 'Passed'}>
            <path d={displayedVote === 'like' ? 'M5 12l5 5L19 7' : 'M6 6l12 12M18 6L6 18'} />
          </svg>
        </span>
      </div>}
    </div>
    <div className="pick-details">
      <h2>{product.name}</h2>
      <fieldset disabled={!!feedback || pick.vote === 'pass'}>
        <legend>Colour{variant ? ` · ${variant.name}` : ''}</legend>
        <div className="pick-variants">
          {product.variants.map(option => <label key={option.id}>
            <input type="radio" name={`colour-${product.id}`} value={option.id} checked={shown.variantId === option.id}
              onChange={() => onChange({ ...pick, variantId: option.id })} />
            <span className="pick-swatch" style={{ backgroundColor: option.color }} aria-hidden="true" />
            {option.name}
          </label>)}
        </div>
        {!product.variants.length && <p>No colour variants supplied.</p>}
      </fieldset>
      <p className="pick-status" role="status">
        {feedback ? feedback.vote === 'like' ? `${product.name} liked.` : `${product.name} passed.`
          : pick.vote === 'like' ? `Added to your picks · ${variant?.name ?? 'No colour selected'}`
          : pick.vote === 'pass' ? 'Passed. No more suggestions for this pick.'
          : pick.replacement ? 'One alternative available if you pass.' : 'Last suggestion for this pick.'}
      </p>
      <div className="pick-actions">
        <button type="button" className="secondary" aria-label={`Pass · ${product.name}`} disabled={!!feedback || !!pick.vote} onClick={() => vote('pass')}>Pass</button>
        <button type="button" className="primary" aria-label={`Like · ${product.name}`} disabled={!!feedback || !!pick.vote} onClick={() => vote('like')}>Like</button>
      </div>
    </div>
  </article>
}
