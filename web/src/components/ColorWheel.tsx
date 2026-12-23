import type { PointerEvent } from 'react'

function fromHex(hex: string) {
  const [r, g, b] = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16) / 255)
  const v = Math.max(r, g, b), delta = v - Math.min(r, g, b)
  const h = delta === 0 ? 0 : v === r ? ((g - b) / delta + 6) % 6 : v === g ? (b - r) / delta + 2 : (r - g) / delta + 4
  return { h: h * 60, s: v === 0 ? 0 : delta / v, v }
}
function toHex(h: number, s: number, v: number) {
  return '#' + [5, 3, 1].map(n => {
    const k = (n + h / 60) % 6
    return Math.round((v - v * s * Math.max(0, Math.min(k, 4 - k, 1))) * 255).toString(16).padStart(2, '0')
  }).join('')
}

export function ColorWheel({ color, onChange }: { color: string; onChange: (hex: string) => void }) {
  const { h, s, v } = fromHex(color)
  function choose(event: PointerEvent<HTMLDivElement>) {
    const bounds = event.currentTarget.getBoundingClientRect()
    const x = (event.clientX - bounds.left) / bounds.width * 2 - 1
    const y = (event.clientY - bounds.top) / bounds.height * 2 - 1
    onChange(toHex((Math.atan2(y, x) * 180 / Math.PI + 360) % 360, Math.min(1, Math.hypot(x, y)), v || 1))
  }
  return <div className="theme-wheel-group">
    <div className="theme-wheel" role="slider" tabIndex={0} aria-label="Color wheel hue" aria-valuemin={0} aria-valuemax={359}
      aria-valuenow={Math.round(h) % 360} aria-valuetext={`${Math.round(h)} degrees, ${Math.round(s * 100)} percent saturation`}
      onKeyDown={event => {
        if (['ArrowLeft', 'ArrowDown', 'ArrowRight', 'ArrowUp'].includes(event.key)) {
          event.preventDefault(); onChange(toHex((h + (['ArrowLeft', 'ArrowDown'].includes(event.key) ? -3 : 3) + 360) % 360, s || 1, v || 1))
        }
      }}
      onPointerDown={event => { if (event.button !== 0) return; event.currentTarget.setPointerCapture(event.pointerId); choose(event) }}
      onPointerMove={event => { if (event.currentTarget.hasPointerCapture(event.pointerId)) choose(event) }}
      onPointerUp={event => { if (event.currentTarget.hasPointerCapture(event.pointerId)) event.currentTarget.releasePointerCapture(event.pointerId) }}>
      <div className="theme-wheel-shade" style={{ opacity: 1 - v }} />
      <span className="theme-wheel-cursor" style={{ left: `${50 + Math.cos(h * Math.PI / 180) * s * 50}%`, top: `${50 + Math.sin(h * Math.PI / 180) * s * 50}%`, background: color }} />
    </div>
    <label>Brightness<input type="range" min="0" max="100" value={Math.round(v * 100)} onChange={event => onChange(toHex(h, s, Number(event.target.value) / 100))} /></label>
    <div className="theme-rgb">{['Red', 'Green', 'Blue'].map((name, i) => <label key={name}>{name}<input type="number" min="0" max="255" value={parseInt(color.slice(1 + i * 2, 3 + i * 2), 16)}
      onChange={event => {
        if (event.target.value === '') return
        const n = Math.round(Number(event.target.value))
        if (n >= 0 && n <= 255) onChange(color.slice(0, 1 + i * 2) + n.toString(16).padStart(2, '0') + color.slice(3 + i * 2))
      }} /></label>)}</div>
  </div>
}
