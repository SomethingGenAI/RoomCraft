import { useEffect, useRef, useState } from 'react'
import { priceCheckedLabel } from '../../api/priceDate'
import { classroomPhotoCredit } from '../furnish/products'
import { ratePick, type Pick } from './picks'
import './picks.css'

/** How long the like/pass confirmation stays before the next suggestion appears. */
const FEEDBACK_MS = 1500

interface Props {
  picks: Pick[]
  onChange: (picks: Pick[]) => void
  loading?: boolean
  error?: string
  onRetry?: () => void
}

/** Furniture likes: one suggestion at a time, with a brief confirmation before the next. */
export default function PicksPage({ picks, onChange, loading = false, error = '', onRetry }: Props) {
  const [feedback, setFeedback] = useState<{ vote: 'like' | 'pass'; slot: number } | null>(null)
  const latest = useRef(picks)
  useEffect(() => { latest.current = picks }, [picks])
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null)
  useEffect(() => () => { if (timer.current) clearTimeout(timer.current) }, [])

  const likedCount = picks.filter(pick => pick.vote === 'like').length
  const firstUnvoted = picks.findIndex(pick => pick.vote === null)
  const slot = feedback ? feedback.slot : firstUnvoted
  const pick = slot >= 0 ? picks[slot] : undefined

  /** Hold the confirmation, then commit the vote so the next suggestion appears. */
  function vote(value: 'like' | 'pass') {
    if (feedback || slot < 0) return
    setFeedback({ vote: value, slot })
    timer.current = setTimeout(() => {
      onChange(latest.current.map((previous, position) => position === slot ? ratePick(previous, value) : previous))
      setFeedback(null)
    }, FEEDBACK_MS)
  }

  if (loading) return <section className="picks-page" aria-label="Furniture picks">
    <p className="picks-intro">Finding furniture for your ideas…</p>
  </section>
  if (error) return <section className="picks-page" aria-label="Furniture picks">
    <p role="alert">{error} <button type="button" className="secondary" onClick={onRetry}>Try again</button></p>
  </section>
  if (!picks.length) return <section className="picks-page" aria-label="Furniture picks">
    <p>No suggestions available. You can continue without choosing.</p>
  </section>

  return <section className="picks-page" aria-label="Furniture picks">
    <p className="picks-intro" role="status">{likedCount} liked</p>
    {pick
      ? <PickCard pick={pick} feedbackVote={feedback?.vote ?? null} disabled={!!feedback} inputGroup="pick-colour"
          usedVariantIds={picks.filter((_, position) => position !== slot).map(other => other.variantId)}
          onVariant={id => onChange(picks.map((previous, position) => position === slot ? { ...previous, variantId: id } : previous))}
          onVote={vote} />
      : <div className="picks-done">
          <span className="picks-done-mark" aria-hidden="true">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M5 12l5 5L19 7" /></svg>
          </span>
          <p>You’ve been through your furniture suggestions.</p>
          <p role="status">{likedCount} {likedCount === 1 ? 'like' : 'likes'} saved for this room.</p>
        </div>}
    <p className="picks-note">Likes save your colour preference for this room. Nothing is placed or purchased. No furnishing plan has been verified.</p>
  </section>
}

function PickCard({ pick, feedbackVote, disabled, inputGroup, usedVariantIds, onVariant, onVote }: {
  pick: Pick; feedbackVote: 'like' | 'pass' | null; disabled: boolean; inputGroup: string
  usedVariantIds: string[]; onVariant: (id: string) => void; onVote: (value: 'like' | 'pass') => void
}) {
  const [failedPhoto, setFailedPhoto] = useState<string | null>(null)
  const { product } = pick
  const variant = product.variants.find(option => option.id === pick.variantId)
  const record = variant?.record ?? product.record
  const photo = variant && 'image' in variant ? variant.image : product.image
  const imageAvailable = photo && failedPhoto !== photo

  return <article className="pick-card" aria-label={product.name}>
    <div className="pick-art">
      {imageAvailable && <img src={photo} alt={record?.image_alt ?? (product.name + " illustration; colours are selected below")} referrerPolicy="no-referrer" onError={() => setFailedPhoto(photo)} />}
      <span className="pick-demo">{record ? imageAvailable ? classroomPhotoCredit(record) ?? "Photo" : "Photo unavailable" : imageAvailable ? "Illustration" : "Illustration unavailable"}</span>
      {feedbackVote && <div className={`pick-feedback ${feedbackVote}`} aria-hidden="true">
        <span>
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-label={feedbackVote === 'like' ? 'Liked' : 'Passed'}>
            <path d={feedbackVote === 'like' ? 'M5 12l5 5L19 7' : 'M6 6l12 12M18 6L6 18'} />
          </svg>
        </span>
      </div>}
    </div>
    <div className="pick-details">
      <h2>{product.name}</h2>
      <fieldset disabled={disabled}>
        <legend>Colour{variant ? ` · ${variant.name}` : ''}</legend>
        <div className="pick-variants">
          {product.variants.map(option => <label key={option.id}>
            <input type="radio" name={inputGroup} value={option.id} checked={pick.variantId === option.id}
              disabled={disabled || usedVariantIds.includes(option.id)} title={usedVariantIds.includes(option.id) ? 'Already shown in another suggestion.' : undefined}
              onChange={() => onVariant(option.id)} />
            <span className="pick-swatch" style={{ backgroundColor: option.color }} aria-hidden="true" />
            {option.name}
          </label>)}
        </div>
        {!product.variants.length && <p>No colour variants supplied.</p>}
      </fieldset>
      {record && <p>{new Intl.NumberFormat('de-DE', { style: 'currency', currency: 'EUR' }).format(record.facts.merchandise_cents / 100)} · {record.facts.width_cm} × {record.facts.depth_cm} cm</p>}
      {record && <p>{priceCheckedLabel(record.price_checked_at)}</p>}
      <p className="pick-status" role="status">
        {feedbackVote === 'like' ? `${product.name} liked.`
          : feedbackVote === 'pass' ? `${product.name} passed.`
          : record ? 'Like to save it, or pass for another suggestion.' : pick.replacement ? 'One alternative available if you pass.' : 'Last suggestion for this pick.'}
      </p>
      <div className="pick-actions">
        <button type="button" className="secondary" aria-label={`Pass · ${product.name}`} disabled={disabled} onClick={() => onVote('pass')}>Pass</button>
        <button type="button" className="primary" aria-label={`Like · ${product.name}`} disabled={disabled} onClick={() => onVote('like')}>Like</button>
      </div>
    </div>
  </article>
}
