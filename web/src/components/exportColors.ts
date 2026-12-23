import { colorProperties, readOverrides, type ColorProperty, type Overrides } from './componentColors'
import { isHex, pr80, tokens, type Colors, type Token } from './themePalettes'
import { isDesignId, type DesignId } from './designPresets'

/** Quote every field, including CSS selectors containing commas. Escape spreadsheet formulas. */
export function colorsCsv(colors: Colors, overrides: Overrides, base: string, design?: DesignId): string {
  const rows: string[][] = [['scope', 'component_selector', 'property', 'color', 'base']]
  if (design) rows.push(['design', ':root', 'preset', design, base])
  for (const token of tokens) {
    if (colors[token].toLowerCase() !== pr80[token].toLowerCase()) rows.push(['theme', ':root', `--${token}`, colors[token], base])
  }
  for (const [selector, properties] of Object.entries(overrides)) {
    for (const [property, color] of Object.entries(properties)) rows.push(['component', selector, property, color, base])
  }
  return '\uFEFF' + rows.map(row => row.map((value, index) => {
    const safe = index === 1 && /^[=+\-@\t\r]/.test(value) ? `'${value}` : value
    return `"${safe.replaceAll('"', '""')}"`
  }).join(',')).join('\r\n') + '\r\n'
}

/** Restore our CSV format only; imported cells can never introduce arbitrary CSS. */
export function loadColorsCsv(source: string): { colors: Colors; overrides: Overrides; base: 'pr80' | 'main'; design?: DesignId } {
  if (source.length > 2_000_000) throw new Error('CSV is too large (maximum 2 MB).')
  const rows: string[][] = []
  let row: string[] = [], cell = '', quoted = false
  const text = source.replace(/^\uFEFF/, '')
  for (let i = 0; i < text.length; i++) {
    const char = text[i]
    if (char === '"') {
      if (quoted && text[i + 1] === '"') { cell += '"'; i++ } else quoted = !quoted
    } else if (char === ',' && !quoted) { row.push(cell); cell = '' }
    else if ((char === '\r' || char === '\n') && !quoted) {
      if (char === '\r' && text[i + 1] === '\n') i++
      row.push(cell); if (row.some(Boolean)) rows.push(row); row = []; cell = ''
    } else cell += char
  }
  if (quoted) throw new Error('CSV has an unclosed quoted field.')
  row.push(cell); if (row.some(Boolean)) rows.push(row)
  if (rows.shift()?.join(',') !== 'scope,component_selector,property,color,base') throw new Error('Choose a CSV exported by Color studio.')
  const result: { colors: Colors; overrides: Overrides; base: 'pr80' | 'main'; design?: DesignId } = { colors: { ...pr80 }, overrides: {}, base: 'pr80' }
  let foundBase: string | null = null
  for (const cells of rows) {
    if (cells.length !== 5) throw new Error('Every CSV row must have five columns.')
    const [scope, selector, rawProperty, value, base] = cells
    const property = rawProperty.replace(/^'(?=--)/, '') // Accept the first export version too.
    if (!['pr80', 'main'].includes(base) || (foundBase !== null && foundBase !== base)) throw new Error('CSV contains inconsistent base palettes.')
    foundBase = base; result.base = base as 'pr80' | 'main'
    if (scope === 'design') {
      if (selector !== ':root' || property !== 'preset' || !isDesignId(value)) throw new Error('CSV contains an unknown design sample.')
      result.design = value
    } else if (scope === 'theme') {
      if (selector !== ':root' || !property.startsWith('--') || !tokens.includes(property.slice(2) as Token) || !isHex(value)) throw new Error('CSV contains an invalid theme color.')
      result.colors[property.slice(2) as Token] = value.toLowerCase()
    } else if (scope === 'component') {
      if (!colorProperties.includes(property as ColorProperty)) throw new Error('CSV contains an unsupported component property.')
      const validated = readOverrides({ [selector]: { [property]: value } })
      if (!validated[selector]?.[property as ColorProperty]) throw new Error('CSV contains an invalid component selector or color.')
      result.overrides[selector] = { ...result.overrides[selector], ...validated[selector] }
    } else throw new Error('CSV contains an unknown color scope.')
  }
  return result
}

export function downloadColors(colors: Colors, overrides: Overrides, base: string, design?: DesignId, filename = 'roomcraft-changed-colors.csv'): void {
  const url = URL.createObjectURL(new Blob([colorsCsv(colors, overrides, base, design)], { type: 'text/csv;charset=utf-8' }))
  const link = document.createElement('a')
  link.href = url; link.download = filename; link.hidden = true
  document.body.append(link); link.click(); link.remove()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
