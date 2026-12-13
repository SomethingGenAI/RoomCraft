import { useState, type CSSProperties } from 'react'
import { designPresets, type DesignId } from './designPresets'
import { downloadColors } from './exportColors'
import { designPrompt } from './designPrompt'

export function DesignSamples({ active, onChoose }: { active?: DesignId; onChoose: (id: DesignId) => void }) {
  const [copyState, setCopyState] = useState<'idle' | 'copied' | 'failed'>('idle')
  async function copyPrompt() {
    try {
      await navigator.clipboard.writeText(designPrompt())
      setCopyState('copied')
    } catch { setCopyState('failed') }
  }
  return <details className="design-samples" open>
    <summary>{designPresets.length} design samples</summary>
    <p>Try a complete look. Undo brings yours back.</p>
    <button type="button" className="design-agent-button" onClick={copyPrompt}>Tell your agent to come up with a design</button>
    <p role="status">{copyState === 'copied' ? 'Prompt copied — paste it into your agent.' : copyState === 'failed' ? 'Copy unavailable. Select and copy the prompt below.' : 'Copy a ready prompt. Load the CSV your agent creates.'}</p>
    {copyState === 'failed' && <textarea aria-label="Design prompt to copy" readOnly value={designPrompt()} onFocus={event => event.currentTarget.select()} />}
    <div className="design-sample-grid">{designPresets.map(preset => <article key={preset.id}>
      <button type="button" className="design-sample-apply" aria-label={`Apply ${preset.name} design`} aria-pressed={active === preset.id} onClick={() => onChoose(preset.id)}>
        <span className="design-sample-preview" data-sample={preset.id} aria-hidden="true" style={{ '--sample-paper': preset.colors.paper, '--sample-ink': preset.colors.ink, '--sample-accent': preset.colors.accent } as CSSProperties}>
          <span className="sample-nav">RoomCraft</span><span className="sample-copy">Make room<br />for you.<i /></span><img src="/make-room.webp" alt="" /><span className="sample-bottom"><i /><i /><i /></span>
        </span>
        <strong>{preset.name}</strong><span className="design-sample-description">{preset.description}</span>
      </button>
      <button type="button" className="design-sample-download" aria-label={`Download ${preset.name} CSV`} onClick={() => downloadColors(preset.colors, {}, 'pr80', preset.id, `roomcraft-${preset.id}.csv`)}>Download CSV</button>
      {preset.source ? <a href={preset.source} target="_blank" rel="noreferrer">Inspired by {preset.inspiration}</a> : <span className="design-sample-credit">RoomCraft original</span>}
    </article>)}</div>
  </details>
}
