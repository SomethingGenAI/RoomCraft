import type { CSSProperties } from 'react'
import { designPresets, type DesignId } from './designPresets'

export function DesignSamples({ active, onChoose }: { active?: DesignId; onChoose: (id: DesignId) => void }) {
  return <details className="design-samples" open>
    <summary>{designPresets.length} design samples</summary>
    <p>Try a complete look. Undo brings yours back.</p>
    <div className="design-sample-grid">{designPresets.map(preset => <article key={preset.id}>
      <button type="button" aria-label={`Apply ${preset.name} design`} aria-pressed={active === preset.id} onClick={() => onChoose(preset.id)}>
        <span className="design-sample-preview" data-sample={preset.id} aria-hidden="true" style={{ '--sample-paper': preset.colors.paper, '--sample-ink': preset.colors.ink, '--sample-accent': preset.colors.accent } as CSSProperties}>
          <span className="sample-nav">RoomCraft</span><span className="sample-copy">Make room<br />for you.<i /></span><img src="/make-room.webp" alt="" /><span className="sample-bottom"><i /><i /><i /></span>
        </span>
        <strong>{preset.name}</strong><span className="design-sample-description">{preset.description}</span>
      </button>
      {preset.source ? <a href={preset.source} target="_blank" rel="noreferrer">Inspired by {preset.inspiration}</a> : <span className="design-sample-credit">RoomCraft original</span>}
    </article>)}</div>
  </details>
}
