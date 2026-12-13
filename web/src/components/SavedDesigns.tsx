import { useState } from 'react'
import { colorsCsv, downloadColors, loadColorsCsv } from './exportColors'

type Config = ReturnType<typeof loadColorsCsv>
type SavedDesign = { id: string; name: string; csv: string }
const storageKey = 'roomcraft.color-studio.designs.v1'

function readDesigns(): SavedDesign[] {
  try {
    const raw: unknown = JSON.parse(localStorage.getItem(storageKey) || '[]')
    if (!Array.isArray(raw)) return []
    return raw.filter((item): item is SavedDesign => {
      if (!item || typeof item.id !== 'string' || typeof item.name !== 'string' || typeof item.csv !== 'string') return false
      try { loadColorsCsv(item.csv); return true } catch { return false }
    })
  } catch { return [] }
}

export function SavedDesigns({ current, onChoose }: { current: Config; onChoose: (config: Config) => void }) {
  const [designs, setDesigns] = useState(readDesigns)
  const [name, setName] = useState('')
  const [message, setMessage] = useState('')
  function persist(next: SavedDesign[], success: string) {
    try { localStorage.setItem(storageKey, JSON.stringify(next)); setDesigns(next); setMessage(success); return true }
    catch { setMessage('Could not save: local storage is unavailable or full. Export a CSV to keep your design.'); return false }
  }
  return <section className="saved-designs" aria-labelledby="your-designs-title">
    <h3 id="your-designs-title">Your designs</h3>
    <p className="theme-note">Save the current colors, component edits and layout. Stored only in this browser.</p>
    <label>Design name (optional)<input value={name} maxLength={80} placeholder="Your design" onChange={event => setName(event.target.value)} /></label>
    <div className="design-sample-grid">
      {designs.map(item => {
        const config = loadColorsCsv(item.csv)
        return <article key={item.id}>
          <button type="button" className="design-sample-apply" aria-label={`Load ${item.name}`} onClick={() => { onChoose(config); setMessage(`Loaded ${item.name}`) }}>
            <span className="saved-design-preview" aria-hidden="true" style={{ background: config.colors.paper, color: config.colors.ink }}><span style={{ background: config.colors.accent }} />Aa<span style={{ background: config.colors.highlight }} /></span>
            <strong>{item.name}</strong>
          </button>
          <button type="button" className="design-sample-download" aria-label={`Download ${item.name} CSV`} onClick={() => downloadColors(config.colors, config.overrides, config.base, config.design)}>Download CSV</button>
          <button type="button" className="design-sample-download" aria-label={`Delete ${item.name}`} onClick={() => persist(designs.filter(design => design.id !== item.id), `Deleted ${item.name}`)}>Delete</button>
        </article>
      })}
      <button type="button" className="saved-design-add" aria-label="Save current design" onClick={() => {
        const title = name.trim() || `Your design ${designs.length + 1}`
        const item = { id: crypto.randomUUID(), name: title, csv: colorsCsv(current.colors, current.overrides, current.base, current.design) }
        if (persist([...designs, item], `Saved ${title} locally`)) setName('')
      }}><span aria-hidden="true">+</span>Save current design</button>
    </div>
    <p className="theme-note" role="status">{message}</p>
  </section>
}
