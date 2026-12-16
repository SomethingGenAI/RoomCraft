import { useState } from 'react'
import { inspirations, type Inspiration, type InspirationPalette } from './inspirations'

export type StyleVotes = Record<string, 'like' | 'pass'>

/**
 * Shows a real room photo from /public/inspirations/<id>.jpg when present, and
 * falls back to the generated scene otherwise. Add royalty-free photos (e.g.
 * Unsplash/Pexels) under web/public/inspirations/ to replace the generated art;
 * no code change is needed. See web/public/inspirations/README.md.
 */
function InspirationScene({ item }: { item: Inspiration }) {
  const [failed, setFailed] = useState(false)
  if (failed) return <InspirationArt palette={item.palette} layout={item.layout} />
  return <img className="inspo-photo" src={`/inspirations/${item.id}.jpg`}
    alt={`A ${item.style.toLowerCase()} room: ${item.title.toLowerCase()}`} loading="lazy"
    onError={() => setFailed(true)} />
}

/** Original, generated room scenes (not stock photos) so each style reads at a glance. */
function InspirationArt({ palette, layout }: { palette: InspirationPalette; layout: number }) {
  const { wall, floor, wood, accent, soft } = palette
  const shade = '#00000022'
  const scenes = [
    // Sofa, rug, plant and framed art.
    <g key="0">
      <rect x="104" y="20" width="34" height="26" fill={soft} stroke={shade} />
      <ellipse cx="40" cy="104" rx="50" ry="9" fill={soft} />
      <rect x="18" y="68" width="68" height="26" rx="7" fill={accent} />
      <rect x="14" y="74" width="12" height="22" rx="5" fill={accent} />
      <rect x="78" y="74" width="12" height="22" rx="5" fill={accent} />
      <rect x="30" y="62" width="20" height="12" rx="4" fill={soft} />
      <rect x="54" y="62" width="20" height="12" rx="4" fill={soft} />
      <rect x="120" y="70" width="10" height="26" fill={wood} />
      <ellipse cx="125" cy="62" rx="18" ry="16" fill={accent} opacity="0.85" />
    </g>,
    // Bed, headboard, rug and a lamp.
    <g key="1">
      <rect x="112" y="16" width="30" height="40" fill={soft} stroke={shade} />
      <rect x="18" y="98" width="96" height="14" rx="3" fill={soft} />
      <rect x="20" y="58" width="78" height="40" rx="5" fill={accent} />
      <rect x="20" y="46" width="78" height="16" rx="5" fill={wood} />
      <rect x="26" y="56" width="26" height="14" rx="3" fill={soft} />
      <rect x="120" y="60" width="6" height="36" fill={wood} />
      <ellipse cx="123" cy="52" rx="13" ry="10" fill={accent} opacity="0.85" />
    </g>,
    // Shelving, desk and chair.
    <g key="2">
      <rect x="16" y="40" width="44" height="56" fill={wood} />
      <rect x="20" y="46" width="36" height="2" fill={shade} />
      <rect x="20" y="62" width="36" height="2" fill={shade} />
      <rect x="20" y="78" width="36" height="2" fill={shade} />
      <rect x="24" y="48" width="9" height="12" fill={accent} />
      <rect x="40" y="66" width="12" height="10" fill={soft} />
      <rect x="84" y="72" width="56" height="7" rx="2" fill={wood} />
      <rect x="88" y="79" width="5" height="18" fill={wood} />
      <rect x="131" y="79" width="5" height="18" fill={wood} />
      <rect x="96" y="74" width="26" height="22" rx="4" fill={accent} />
    </g>,
    // Round table, two chairs and a pendant lamp.
    <g key="3">
      <rect x="77" y="14" width="4" height="22" fill={shade} />
      <path d="M68 36h22l-4 8H72z" fill={accent} />
      <ellipse cx="79" cy="86" rx="34" ry="11" fill={wood} />
      <rect x="77" y="72" width="4" height="16" fill={shade} />
      <rect x="40" y="74" width="20" height="18" rx="4" fill={accent} />
      <rect x="40" y="62" width="20" height="14" rx="4" fill={accent} opacity="0.85" />
      <rect x="100" y="74" width="20" height="18" rx="4" fill={accent} />
      <rect x="100" y="62" width="20" height="14" rx="4" fill={accent} opacity="0.85" />
    </g>,
  ]
  return (
    <svg className="inspo-art" viewBox="0 0 160 118" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
      <rect width="160" height="118" fill={wall} />
      <rect y="92" width="160" height="26" fill={floor} />
      <line x1="0" y1="92" x2="160" y2="92" stroke={shade} />
      {scenes[layout % scenes.length]}
    </svg>
  )
}

function InspirationCard({ item, vote, onVote }: {
  item: Inspiration
  vote: 'like' | 'pass' | undefined
  onVote: (next: 'like' | 'pass' | null) => void
}) {
  const disliked = vote === 'pass'
  return (
    <article className={`inspo-card${vote ? ` inspo-${vote}` : ''}`} aria-label={`${item.title}, ${item.style}`}>
      <div className="inspo-art-frame">
        <InspirationScene item={item} />
        <span className="inspo-tag">{item.style}</span>
      </div>
      <div className="inspo-body">
        <p className="inspo-title">{item.title}</p>
        <div className="inspo-actions">
          <button type="button" className="secondary" aria-pressed={disliked}
            aria-label={`Dislike ${item.title}`} onClick={() => onVote(disliked ? null : 'pass')}>
            {disliked ? 'Hidden' : 'Dislike'}
          </button>
          <button type="button" className="primary" aria-pressed={vote === 'like'}
            aria-label={`Like ${item.title}`} onClick={() => onVote(vote === 'like' ? null : 'like')}>
            {vote === 'like' ? 'Liked' : 'Like'}
          </button>
        </div>
      </div>
    </article>
  )
}

export default function InspirationBoard({ votes, onVote }: {
  votes: StyleVotes
  /** Reports the vote and the inspiration's style, so the parent updates wishes once. */
  onVote: (id: string, vote: 'like' | 'pass' | null, style: string) => void
}) {
  const liked = inspirations.filter(item => votes[item.id] === 'like')
  return (
    <div className="inspo-board">
      <div className="inspo-head">
        <p>Like the rooms that feel like you. We use your likes to steer the furniture suggestions.</p>
        <p role="status" className="inspo-count">{liked.length} liked</p>
      </div>
      <div className="inspo-grid">
        {inspirations.map(item => (
          <InspirationCard key={item.id} item={item} vote={votes[item.id]}
            onVote={next => onVote(item.id, next, item.style)} />
        ))}
      </div>
    </div>
  )
}
