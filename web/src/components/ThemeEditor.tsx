import { useEffect, useMemo, useRef, useState, type PointerEvent as ReactPointerEvent } from 'react'
import { ColorWheel } from './ColorWheel'
import { DesignSamples } from './DesignSamples'
import { SavedDesigns } from './SavedDesigns'
import { designPresets, isDesignId, type DesignId } from './designPresets'
import { downloadColors, loadColorsCsv } from './exportColors'
import { colorProperties, componentSelector, computedHex, readOverrides, type ColorProperty, type Overrides } from './componentColors'
import { mainColorCommit, mainColorStyles } from './mainColorStyles'
import { isHex, mainColors, paletteTheme, palettes, pr80, tokens, type Colors, type Token } from './themePalettes'
import './theme-editor.css'
import './design-presets.css'
import './incall.css'

const storageKey = 'roomcraft.color-studio.v2'
type Config = { colors: Colors; base: 'pr80' | 'main'; overrides: Overrides; design?: DesignId }
type Selection = { element: Element; selector: string }
const initialConfig = (): Config => ({ colors: { ...pr80 }, base: 'pr80', overrides: {} })
function readConfig(): Config {
  try {
    const raw = JSON.parse(localStorage.getItem(storageKey) || 'null')
    if (!raw || typeof raw !== 'object') return initialConfig()
    return { base: raw.base === 'main' ? 'main' : 'pr80', overrides: readOverrides(raw.overrides), ...(isDesignId(raw.design) ? { design: raw.design } : {}),
      colors: Object.fromEntries(tokens.map(key => [key, isHex(raw.colors?.[key]) ? raw.colors[key] : pr80[key]])) as Colors }
  } catch { return initialConfig() }
}
function overrideCss(overrides: Overrides) {
  return Object.entries(overrides).map(([selector, properties]) =>
    `:root[data-color-base] :is(${selector}){${Object.entries(properties).map(([property, color]) => `${property}:${color} !important;`).join('')}}`).join('\n')
}

/** Local colour experiment: component styles persist independently of room/plan state. */
export function ThemeEditor() {
  const [history, setHistory] = useState<{ past: Config[]; present: Config; future: Config[] }>(() => ({ past: [], present: readConfig(), future: [] }))
  const config = history.present
  const [editing, setEditing] = useState(false)
  const [selected, setSelected] = useState<Selection | null>(null)
  const [hovered, setHovered] = useState<Element | null>(null)
  const [scope, setScope] = useState<'component' | 'theme'>('component')
  const [property, setProperty] = useState<ColorProperty>('background-color')
  const [token, setToken] = useState<Token>('accent')
  const [saved, setSaved] = useState(true)
  const [loadMessage, setLoadMessage] = useState('')
  const [recent, setRecent] = useState<string[]>(() => {
    try { const values = JSON.parse(localStorage.getItem(`${storageKey}.recent`) || '[]'); return Array.isArray(values) ? [...new Set(values.filter(isHex).map(value => value.toLowerCase()))].slice(0, 5) : [] } catch { return [] }
  })
  const fileInput = useRef<HTMLInputElement>(null)
  const [position, setPosition] = useState({ x: Math.max(8, window.innerWidth - 458), y: 64 })
  const [size, setSize] = useState({ width: Math.min(432, window.innerWidth - 16), height: Math.min(800, window.innerHeight - 80) })
  const [rect, setRect] = useState<DOMRect | null>(null)
  const mainCss = useMemo(() => mainColorStyles(), [])
  const drag = useRef<{ x: number; y: number; left: number; top: number } | null>(null)
  const panel = useRef<HTMLDivElement>(null)
  const resize = useRef<{ edge: string; x: number; y: number; left: number; top: number; width: number; height: number } | null>(null)

  function persist(next: Config) {
    try { localStorage.setItem(storageKey, JSON.stringify(next)); setSaved(true) }
    catch { setSaved(false) }
  }
  function commit(next: Config) {
    if (JSON.stringify(next) === JSON.stringify(config)) return
    setHistory({ past: [...history.past, config].slice(-100), present: next, future: [] })
    persist(next)
  }
  function undo() {
    const previous = history.past.at(-1)
    if (!previous) return
    setHistory({ past: history.past.slice(0, -1), present: previous, future: [config, ...history.future] }); persist(previous)
  }
  function redo() {
    const next = history.future[0]
    if (!next) return
    setHistory({ past: [...history.past, config], present: next, future: history.future.slice(1) }); persist(next)
  }
  useEffect(() => {
    tokens.forEach(key => document.documentElement.style.setProperty(`--${key}`, config.colors[key]))
    document.documentElement.dataset.colorBase = config.base
    document.documentElement.dataset.design = config.design ?? ''
    // Re-read computed colours after applying a reset or history entry.
    const frame = requestAnimationFrame(() => setSelected(value => value ? { ...value } : null))
    return () => cancelAnimationFrame(frame)
  }, [config])
  useEffect(() => {
    const target = hovered ?? selected?.element
    function measure() { setRect(editing && target?.isConnected ? target.getBoundingClientRect() : null) }
    const frame = requestAnimationFrame(measure)
    window.addEventListener('scroll', measure, true); window.addEventListener('resize', measure)
    return () => { cancelAnimationFrame(frame); window.removeEventListener('scroll', measure, true); window.removeEventListener('resize', measure) }
  }, [editing, hovered, selected])
  useEffect(() => {
    function target(event: Event) {
      const element = event.target instanceof Element ? event.target : null
      return element?.closest('#root') && !element.closest('[data-theme-editor]') ? element : null
    }
    function select(event: MouseEvent) {
      const element = target(event)
      if (!element || (!editing && event.type !== 'contextmenu')) return
      // Outside editor mode preserve native input/media context menus.
      if (!editing && element.closest('input,textarea,[contenteditable=true],img,canvas,video')) return
      event.preventDefault(); event.stopPropagation()
      setEditing(true); setSelected({ element, selector: componentSelector(element) }); setHovered(null); setScope('component')
    }
    function hover(event: PointerEvent) { if (editing) setHovered(target(event)) }
    function blockPointer(event: PointerEvent) { if (editing && target(event)) { event.preventDefault(); event.stopPropagation() } }
    function escape(event: KeyboardEvent) { if (event.key === 'Escape') { setEditing(false); setHovered(null) } }
    document.addEventListener('click', select, true); document.addEventListener('contextmenu', select, true)
    document.addEventListener('pointerover', hover, true); document.addEventListener('pointerdown', blockPointer, true); document.addEventListener('keydown', escape)
    return () => {
      document.removeEventListener('click', select, true); document.removeEventListener('contextmenu', select, true)
      document.removeEventListener('pointerover', hover, true); document.removeEventListener('pointerdown', blockPointer, true); document.removeEventListener('keydown', escape)
    }
  }, [editing])
  useEffect(() => {
    if (!editing) return
    function clamp() {
      setPosition(value => ({ x: Math.max(8, Math.min(value.x, window.innerWidth - Math.min(size.width, window.innerWidth - 16) - 8)), y: Math.max(8, Math.min(value.y, window.innerHeight - 80)) }))
    }
    const frame = requestAnimationFrame(clamp)
    window.addEventListener('resize', clamp)
    return () => { cancelAnimationFrame(frame); window.removeEventListener('resize', clamp) }
  }, [editing, size.width])

  const rawColor = scope === 'theme' ? config.colors[token] : selected
    ? config.overrides[selected.selector]?.[property] ?? getComputedStyle(selected.element).getPropertyValue(property) : '#ffffff'
  const color = isHex(rawColor) ? rawColor : selected ? computedHex(selected.element, property) : '#ffffff'
  function change(value: string) {
    if (isHex(value)) {
      const next = [value.toLowerCase(), ...recent.filter(color => color.toLowerCase() !== value.toLowerCase())].slice(0, 5)
      setRecent(next)
      try { localStorage.setItem(`${storageKey}.recent`, JSON.stringify(next)) } catch { setSaved(false) }
    }
    if (scope === 'theme') { if (isHex(value)) commit({ ...config, colors: { ...config.colors, [token]: value } }); return }
    if (!selected || (!isHex(value) && value !== 'transparent' && value !== 'none')) return
    commit({ ...config, overrides: { ...config.overrides, [selected.selector]: { ...config.overrides[selected.selector], [property]: value } } })
  }
  function resetComponent() {
    if (!selected) return
    const next = { ...config.overrides }; delete next[selected.selector]
    commit({ ...config, overrides: next })
  }
  function dragMove(event: ReactPointerEvent<HTMLElement>) {
    if (!drag.current) return
    const width = panel.current?.offsetWidth ?? 432
    setPosition({ x: Math.max(8, Math.min(window.innerWidth - width - 8, drag.current.left + event.clientX - drag.current.x)),
      y: Math.max(8, Math.min(window.innerHeight - 80, drag.current.top + event.clientY - drag.current.y)) })
  }
  function resizeMove(event: ReactPointerEvent<HTMLElement>) {
    const start = resize.current
    if (!start) return
    const dx = event.clientX - start.x, dy = event.clientY - start.y
    let left = start.left, top = start.top, width = start.width, height = start.height
    if (start.edge.includes('e')) width = Math.max(280, Math.min(window.innerWidth - left - 8, start.width + dx))
    if (start.edge.includes('s')) height = Math.max(180, Math.min(window.innerHeight - top - 8, start.height + dy))
    if (start.edge.includes('w')) { left = Math.max(8, Math.min(start.left + dx, start.left + start.width - 280)); width = start.left + start.width - left }
    if (start.edge.includes('n')) { top = Math.max(8, Math.min(start.top + dy, start.top + start.height - 180)); height = start.top + start.height - top }
    setPosition({ x: left, y: top }); setSize({ width, height })
  }
  return <div data-theme-editor>
    <style>{mainCss}</style><style>{overrideCss(config.overrides)}</style>
    <button className="theme-launch" type="button" aria-pressed={editing} onClick={() => { setEditing(!editing); setHovered(null) }}>{editing ? 'Done editing colors' : 'Edit Colors'}</button>
    {editing && rect && <div className="theme-target" aria-hidden="true" style={{ left: rect.left, top: rect.top, width: rect.width, height: rect.height }} />}
    {editing && <div ref={panel} className="theme-window" style={{ left: position.x, top: position.y, width: size.width, height: size.height, maxWidth: 'calc(100vw - 16px)', maxHeight: `calc(100dvh - ${position.y + 8}px)` }}><aside className="theme-editor" aria-labelledby="theme-title">
      <header className="theme-drag" tabIndex={0} aria-label="Move color studio with arrow keys or drag" onKeyDown={event => {
        const offsets: Record<string, [number, number]> = { ArrowLeft: [-20, 0], ArrowRight: [20, 0], ArrowUp: [0, -20], ArrowDown: [0, 20] }
        const offset = offsets[event.key]
        if (!offset) return
        event.preventDefault()
        setPosition(value => ({ x: Math.max(8, Math.min(window.innerWidth - (panel.current?.offsetWidth ?? 432) - 8, value.x + offset[0])), y: Math.max(8, Math.min(window.innerHeight - 80, value.y + offset[1])) }))
      }} onPointerDown={event => {
        if (event.button !== 0 || (event.target as Element).closest('button')) return
        event.currentTarget.setPointerCapture(event.pointerId)
        drag.current = { x: event.clientX, y: event.clientY, left: position.x, top: position.y }
      }} onPointerMove={dragMove} onPointerUp={event => { drag.current = null; if (event.currentTarget.hasPointerCapture(event.pointerId)) event.currentTarget.releasePointerCapture(event.pointerId) }} onPointerCancel={() => { drag.current = null }}>
        <div><h2 id="theme-title">Color studio</h2><p>Drag here to move. Click or tap any UI element.</p></div>
        <button type="button" aria-label="Close color editor" onClick={() => setEditing(false)}>×</button>
      </header>
      <DesignSamples active={config.design} onChoose={id => {
        const preset = designPresets.find(item => item.id === id)!
        commit({ colors: { ...preset.colors }, base: 'pr80', overrides: {}, design: id })
      }} />
      <SavedDesigns current={config} onChoose={commit} />
      <div className="theme-toolbar"><button type="button" disabled={!history.past.length} onClick={undo}>Undo</button><button type="button" disabled={!history.future.length} onClick={redo}>Redo</button><button type="button" onClick={() => downloadColors(config.colors, config.overrides, config.base, config.design)}>Export colors</button><span role="status">{saved ? 'Saved locally' : 'Preview only: storage unavailable'}</span></div>
      <button type="button" onClick={() => fileInput.current?.click()}>Load colors</button>
      <input ref={fileInput} className="sr-only" tabIndex={-1} aria-label="Load color CSV" type="file" accept=".csv,text/csv" onChange={async event => {
        const file = event.target.files?.[0]; event.target.value = ''
        if (!file) return
        try {
          if (file.size > 2_000_000) throw new Error('CSV is too large (maximum 2 MB).')
          commit(loadColorsCsv(await file.text())); setLoadMessage(`Loaded ${file.name}`)
        } catch (error) { setLoadMessage(error instanceof Error ? error.message : 'Could not load this CSV.') }
      }} />
      {loadMessage && <p className="theme-note" role="status">{loadMessage}</p>}
      <div className="theme-resets"><button type="button" onClick={() => commit(initialConfig())}>Back to PR 80 colors</button>
        <button type="button" title={`Main commit ${mainColorCommit}`} onClick={() => commit({ colors: { ...mainColors }, base: 'main', overrides: {} })}>Back to main colors</button></div>
      <div className="theme-resets"><button type="button" aria-pressed={scope === 'component'} onClick={() => setScope('component')}>Selected component</button><button type="button" aria-pressed={scope === 'theme'} onClick={() => setScope('theme')}>Whole theme</button></div>
      {scope === 'component' ? <>
        <p className="theme-selection">{selected ? selected.selector : 'Click or tap a component on the page.'}</p>
        {selected && <p className="theme-note">Applies to every matching component, including future appearances. {document.querySelectorAll(selected.selector).length} currently on this page.</p>}
        <label>Component color<select value={property} onChange={event => setProperty(event.target.value as ColorProperty)}>{colorProperties.map(key => <option key={key} value={key}>{key === 'color' ? 'Text / font color' : key}</option>)}</select></label>
      </> : <label>Theme color role<select value={token} onChange={event => setToken(event.target.value as Token)}>{tokens.map(key => <option key={key} value={key}>{key}</option>)}</select></label>}
      {(scope === 'theme' || selected) && <>
        <ColorWheel color={color} onChange={change} />
        <HexField key={`${scope}:${selected?.selector}:${property}:${token}`} color={color} onChange={change} />
        <div className="theme-recent" aria-label="Five last used colors"><p className="theme-note">Last used colors</p><div className="theme-swatches">{Array.from({ length: 5 }, (_, i) => recent[i]
          ? <button type="button" key={i} title={recent[i]} aria-label={`Use recent color ${recent[i]}`} onClick={() => change(recent[i])}><span style={{ backgroundColor: recent[i] }} /><code>{recent[i].toUpperCase()}</code></button>
          : <span className="theme-recent-empty" key={i} aria-hidden="true" />)}</div></div>
        {scope === 'component' && <><p className="theme-note">Current CSS value: {rawColor || 'inherited'}</p><div className="theme-resets"><button type="button" onClick={() => change('transparent')}>Transparent</button><button type="button" onClick={resetComponent}>Reset component colors</button></div></>}
        {scope === 'theme' && <button type="button" onClick={() => commit({ ...config, colors: { ...config.colors, [token]: pr80[token] } })}>Reset this role to PR 80</button>}
      </>}
      <h3>Pinterest palettes · {palettes.length}</h3><p className="theme-note">Click a swatch for the selected color. Apply palette changes the whole theme and resets component overrides. Screenshot samples are distinct from printed HEX labels.</p>
      {palettes.map(palette => <section className="theme-palette" key={palette.name} aria-label={palette.name}>
        <div><h4>{palette.name}</h4><button type="button" onClick={() => commit({ ...config, colors: paletteTheme(palette.colors), base: 'pr80', overrides: {} })}>Apply palette</button></div>
        <p className="theme-note">{palette.source}</p><div className="theme-swatches">{palette.colors.map((hex, i) => <button type="button" key={`${hex}-${i}`} disabled={scope === 'component' && !selected} title={hex} aria-label={`${palette.name} ${hex}`} onClick={() => change(hex)}><span style={{ backgroundColor: hex }} /><code>{hex.toUpperCase()}</code></button>)}</div>
      </section>)}
    </aside>{['n', 'e', 's', 'w', 'ne', 'se', 'sw', 'nw'].map(edge => <div key={edge} className={`theme-resize theme-resize-${edge}`} role="separator" tabIndex={0} aria-label={`Resize color studio ${edge}`} aria-orientation={edge === 'n' || edge === 's' ? 'horizontal' : 'vertical'}
      onKeyDown={event => {
        if (!['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown'].includes(event.key)) return
        event.preventDefault()
        setSize(value => ({ width: Math.max(280, Math.min(window.innerWidth - position.x - 8, value.width + (event.key === 'ArrowRight' ? 20 : event.key === 'ArrowLeft' ? -20 : 0))), height: Math.max(180, Math.min(window.innerHeight - position.y - 8, value.height + (event.key === 'ArrowDown' ? 20 : event.key === 'ArrowUp' ? -20 : 0))) }))
      }}
      onPointerDown={event => {
        if (event.button !== 0) return
        event.preventDefault(); event.stopPropagation(); event.currentTarget.setPointerCapture(event.pointerId)
        const bounds = panel.current!.getBoundingClientRect()
        resize.current = { edge, x: event.clientX, y: event.clientY, left: bounds.left, top: bounds.top, width: bounds.width, height: bounds.height }
      }} onPointerMove={resizeMove} onPointerUp={event => { resize.current = null; if (event.currentTarget.hasPointerCapture(event.pointerId)) event.currentTarget.releasePointerCapture(event.pointerId) }} onPointerCancel={() => { resize.current = null }} />)}</div>}
  </div>
}

function HexField({ color, onChange }: { color: string; onChange: (value: string) => void }) {
  const [draft, setDraft] = useState({ value: color, base: color })
  const value = draft.base === color ? draft.value : color
  return <div className="theme-current"><label>Choose color<input type="color" aria-label="Choose color" value={color} onChange={event => onChange(event.target.value)} /></label>
    <label>HEX<input aria-label="HEX color" value={value} aria-invalid={!isHex(value)} spellCheck={false} onChange={event => { setDraft({ value: event.target.value, base: color }); if (isHex(event.target.value)) onChange(event.target.value.toLowerCase()) }} /></label></div>
}
