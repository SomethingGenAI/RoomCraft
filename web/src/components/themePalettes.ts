import pinterestPalettes from './pinterest-palettes.json'

export const pr80 = {
  paper: '#faf3ea', ink: '#12343b', muted: '#4a6670', line: '#e8d3b6',
  accent: '#2d545e', 'accent-dark': '#12343b', 'accent-soft': '#f3e4cf',
  'accent-line': '#e1b382', 'surface-tan': '#f3e4cf', 'on-dark': '#dce8ea',
  highlight: '#e1b382', 'highlight-shadow': '#c89666', danger: '#c80e13',
  'danger-soft': '#fdeceb', 'danger-line': '#f3c3c4',
}
export type Token = keyof typeof pr80
export type Colors = Record<Token, string>
export const mainColors: Colors = {
  paper: '#f7f5f1', ink: '#26231f', muted: '#62594f', line: '#e5dfd6',
  accent: '#67482f', 'accent-dark': '#493220', 'accent-soft': '#f3ede5',
  'accent-line': '#e5dfd6', 'surface-tan': '#f3ede5', 'on-dark': '#f7f5f1',
  highlight: '#f3ede5', 'highlight-shadow': '#c9c1b6', danger: '#a04434',
  'danger-soft': '#fdf0eb', 'danger-line': '#e8c9bd',
}
export const tokens = Object.keys(pr80) as Token[]
export const isHex = (value: unknown): value is string => typeof value === 'string' && /^#[0-9a-f]{6}$/i.test(value)
// Legible HEX labels are transcribed; the remaining screenshot swatches are approximations.
export const palettes = pinterestPalettes
export function paletteTheme(colors: readonly string[]): Colors {
  // Assign lightest and darkest swatches to large text/background roles.
  const sorted = [...colors].sort((a, b) => luminance(a) - luminance(b))
  const light = sorted.at(-1)!, soft = sorted.at(-2)!, highlight = sorted[Math.floor(sorted.length / 2)]
  return { ...pr80, paper: light, ink: sorted[0], accent: sorted[1], muted: sorted[1],
    'accent-dark': sorted[0], highlight, 'highlight-shadow': sorted[1],
    line: soft, 'accent-line': highlight, 'accent-soft': soft,
    'surface-tan': soft, 'on-dark': light,
  }
}
export function contrast(a: string, b: string) {
  const values = [luminance(a), luminance(b)].sort((x, y) => y - x)
  return (values[0] + .05) / (values[1] + .05)
}
function luminance(hex: string) {
  return [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16) / 255)
    .map(v => v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4)
    .reduce((sum, v, i) => sum + v * [.2126, .7152, .0722][i], 0)
}
