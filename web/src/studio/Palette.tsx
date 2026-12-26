import './palette.css'

export type PaletteProps = { cool: boolean; setCool: (cool: boolean) => void }

/** Appearance follows this room between the cover and the editor. */
export function Palette({ cool, setCool, cover = false }: PaletteProps & { cover?: boolean }) {
  function choose(node: HTMLButtonElement, value: boolean) {
    setCool(value)
    const details = node.closest('details')!
    details.open = false
    details.querySelector('summary')?.focus()
  }

  return <details className="rc-settings"
    onKeyDown={e => {
      if (e.key === 'Escape') {
        e.currentTarget.open = false
        e.currentTarget.querySelector('summary')?.focus()
      }
    }}
    onBlur={e => { if (!e.currentTarget.contains(e.relatedTarget)) e.currentTarget.open = false }}>
    <summary aria-label="Appearance and options" title="Color palette">
      <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <circle cx="12" cy="12" r="9" stroke="currentColor" strokeWidth="1.6"/>
        <path d="M12 3a9 9 0 0 1 0 18Z" fill="currentColor"/>
      </svg>
      {cover && <>{cool ? 'Harbour' : 'Classic'}<span aria-hidden="true">⌄</span></>}
    </summary>
    <div className="rc-menu">
      <fieldset>
        <legend>Color palette</legend>
        <button aria-pressed={!cool} onClick={e => choose(e.currentTarget, false)}><i className="rc-warm-dot"/>Classic</button>
        <button aria-pressed={cool} onClick={e => choose(e.currentTarget, true)}><i className="rc-blue-dot"/>Harbour</button>
      </fieldset>
      <a href="/" target="_blank" rel="noopener">Open original app ↗</a>
    </div>
  </details>
}
