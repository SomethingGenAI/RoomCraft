import { useEffect, useRef, useState } from 'react'
import { roomStyles } from '../ideas/wishes'
import { priceCheckedLabel } from '../../api/priceDate'
import { classroomPhotoCredit } from '../furnish/products'
import { ratePick, type Pick } from './picks'
import './picks.css'

interface Props {
  picks: Pick[]
  onChange: (picks: Pick[]) => void
  loading?: boolean
  error?: string
  onRetry?: () => void
  style?: string
  onStyle?: (style: string) => void
}

const modes = [
  { id: 'style', label: 'Style pills' },
  { id: 'rooms', label: 'Room styles' },
  { id: 'furniture', label: 'Furniture likes' },
] as const

type Mode = typeof modes[number]['id']

export default function PicksPage({ picks, onChange, loading = false, error = '', onRetry, style = '', onStyle }: Props) {
  // Furniture likes is the existing Picks view, so it stays the default.
  const [mode, setMode] = useState<Mode>('furniture')
  return <section className="picks-page" aria-label="Furniture picks">
    <div role="group" aria-label="Picks mode" className="picks-modes">
      {modes.map(({ id, label }) => <button key={id} type="button" aria-pressed={mode === id} onClick={() => setMode(id)}>{label}</button>)}
    </div>
    {mode === 'style' && <div className="picks-styles" role="group" aria-label="Room style">
      {roomStyles.map(option => <button key={option} type="button" aria-pressed={style === option} onClick={() => onStyle?.(option)}>{option}</button>)}
    </div>}
    {mode === 'rooms' && <p className="picks-empty">Room style inspiration photos are not available yet.</p>}
    {mode === 'furniture' && <>
    <div className="picks-intro">
      <p>{loading ? 'Finding furniture for your ideas…' : error ? 'Furniture suggestions unavailable.'
        : picks.length ? 'Furniture selected for your ideas.' : 'No furniture suggestions for these preferences.'}</p>
      {error && <p role="alert">{error} <button type="button" className="secondary" onClick={onRetry}>Try again</button></p>}
      <p role="status">{picks.filter(pick => pick.vote === 'like').length} of {picks.length} liked</p>
    </div>
    <div className="picks-grid">
      {picks.map((pick, index) => <PickCard key={index} pick={pick} disabled={loading}
        inputGroup={`pick-colour-${index}`} usedVariantIds={picks.filter((_, position) => position !== index).map(other => other.variantId)} onChange={next => {
        onChange(picks.map((previous, position) => position === index ? next : previous))
      }} />)}
    </div>
    {!picks.length && !loading && <p>No suggestions available. You can continue without choosing.</p>}
    </>}
    <p className="picks-note">Likes save your colour preference for this room. Nothing is placed or purchased. No furnishing plan has been verified.</p>
  </section>
}

function PickCard({ pick, onChange, disabled, inputGroup, usedVariantIds }: { pick: Pick; onChange: (pick: Pick) => void; disabled: boolean; inputGroup: string; usedVariantIds: string[] }) {
  const [feedback, setFeedback] = useState<{ vote: 'like' | 'pass'; previous: Pick } | null>(null)
  const [failedPhoto, setFailedPhoto] = useState<string | null>(null)
  const locked = useRef(false)
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null)
  const shown = feedback?.previous ?? pick
  const displayedVote = feedback?.vote ?? pick.vote
  const { product } = shown
  const variant = product.variants.find(option => option.id === shown.variantId)
  const record = variant?.record ?? product.record
  const photo = variant && 'image' in variant ? variant.image : product.image
  const imageAvailable = photo && failedPhoto !== photo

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
      {imageAvailable && <img src={photo} alt={record?.image_alt ?? (product.name + " illustration; colours are selected below")} referrerPolicy="no-referrer" onError={() => setFailedPhoto(photo)} />}
      <span className="pick-demo">{record ? imageAvailable ? classroomPhotoCredit(record) ?? "Photo" : "Photo unavailable" : imageAvailable ? "Illustration" : "Illustration unavailable"}</span>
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
      <fieldset disabled={disabled || !!feedback || pick.vote === 'pass'}>
        <legend>Colour{variant ? ` · ${variant.name}` : ''}</legend>
        <div className="pick-variants">
          {product.variants.map(option => <label key={option.id}>
            <input type="radio" name={inputGroup} value={option.id} checked={shown.variantId === option.id}
              disabled={usedVariantIds.includes(option.id)} title={usedVariantIds.includes(option.id) ? 'Already shown in the other suggestion.' : undefined}
              onChange={() => onChange({ ...pick, variantId: option.id })} />
            <span className="pick-swatch" style={{ backgroundColor: option.color }} aria-hidden="true" />
            {option.name}
          </label>)}
        </div>
        {!product.variants.length && <p>No colour variants supplied.</p>}
      </fieldset>
      {record && <p>{new Intl.NumberFormat('de-DE', { style: 'currency', currency: 'EUR' }).format(record.facts.merchandise_cents / 100)} · {record.facts.width_cm} × {record.facts.depth_cm} cm</p>}
      {record && <p>{priceCheckedLabel(record.price_checked_at)}</p>}
      <p className="pick-status" role="status">
        {feedback ? feedback.vote === 'like' ? `${product.name} liked.` : `${product.name} passed.`
          : pick.vote === 'like' ? `Added to your picks · ${variant?.name ?? 'No colour selected'}`
          : pick.vote === 'pass' ? 'Passed. No more suggestions for this pick.'
          : record ? 'Pass to look for another suggestion.' : pick.replacement ? 'One alternative available if you pass.' : 'Last suggestion for this pick.'}
      </p>
      <div className="pick-actions">
        <button type="button" className="secondary" aria-label={`Pass · ${product.name}`} disabled={disabled || !!feedback || !!pick.vote} onClick={() => vote('pass')}>Pass</button>
        <button type="button" className="primary" aria-label={`Like · ${product.name}`} disabled={disabled || !!feedback || !!pick.vote} onClick={() => vote('like')}>Like</button>
      </div>
    </div>
  </article>
}
