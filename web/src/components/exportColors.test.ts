import { expect, test } from 'vitest'
import { colorsCsv, loadColorsCsv } from './exportColors'
import { mainColors, paletteTheme, palettes, pr80, tokens, isHex } from './themePalettes'
import { readOverrides } from './componentColors'
import { designPresets } from './designPresets'
import { contrast } from './themePalettes'

test('CSV exports changed theme tokens and every component color, excluding unchanged tokens', () => {
  const csv = colorsCsv({ ...pr80, accent: '#aabbcc' }, {
    'button.primary': { color: '#112233', 'background-color': '#445566' },
  }, 'pr80')
  expect(csv.split('\r\n').filter(Boolean)).toHaveLength(4)
  expect(csv).toContain('#aabbcc')
  expect(csv).toContain('"button.primary","color","#112233"')
  expect(csv).toContain('"button.primary","background-color","#445566"')
  expect(csv).not.toContain(pr80.paper)
  expect(csv).not.toContain(pr80.accent)
  expect(csv).toContain('"--accent"')
})

test('an unchanged PR80 palette exports just the CSV header; selector commas stay quoted', () => {
  expect(colorsCsv(pr80, {}, 'pr80').split('\r\n').filter(Boolean)).toHaveLength(1)
  expect(colorsCsv(mainColors, { 'button:is(.primary,.secondary)': { color: '#123456' } }, 'main'))
    .toContain('"button:is(.primary,.secondary)","color","#123456","main"')
})

test('every screenshot palette, including three and six swatches, produces a complete valid theme', () => {
  expect(palettes).toHaveLength(26)
  expect(palettes.reduce((count, palette) => count + palette.colors.length, 0)).toBe(129)
  for (const palette of palettes) {
    const theme = paletteTheme(palette.colors)
    for (const token of tokens) expect(isHex(theme[token]), `${palette.name}: ${token}`).toBe(true)
  }
})

test('stored overrides cannot inject CSS or arbitrary properties; absent components retain their styles', () => {
  const parsed = readOverrides({
    '.future-component': { color: '#123456', position: 'fixed', fill: 'url(https://example.test/)' },
    'body{}html': { color: '#abcdef' },
    '.wrong': { color: '#bad' },
  })
  expect(parsed).toEqual({ '.future-component': { color: '#123456' } })
  expect(readOverrides({ 'div.welcome-copy > h1:nth-of-type(1)': { color: '#123456' } }))
    .toEqual({ 'div.welcome-copy > h1:nth-of-type(1)': { color: '#123456' } })
})

test('CSV round trips all changed colors and Main/PR80 bases, including future components', () => {
  for (const base of ['main', 'pr80'] as const) {
    const colors = { ...(base === 'main' ? mainColors : pr80), accent: '#aabbcc' }
    const overrides = { 'button:is(.primary,.secondary) > span': { color: '#112233' }, 'input.field': { 'background-color': 'transparent' } }
    expect(loadColorsCsv(colorsCsv(colors, overrides, base))).toEqual({ colors, overrides, base })
  }
  expect(loadColorsCsv(colorsCsv(pr80, {}, 'pr80'))).toEqual({ colors: pr80, overrides: {}, base: 'pr80' })
})

test('CSV load rejects unsafe or malformed content before changing the current theme', () => {
  expect(() => loadColorsCsv('anything')).toThrow('exported by Color studio')
  const header = 'scope,component_selector,property,color,base\n'
  expect(() => loadColorsCsv(header + 'component,body,position,fixed,pr80')).toThrow('unsupported')
  expect(() => loadColorsCsv(header + 'component,body{},color,#123456,pr80')).toThrow('invalid')
  expect(() => loadColorsCsv(header + 'theme,:root,--unknown,#123456,pr80')).toThrow('invalid')
  expect(() => loadColorsCsv(header + '"unterminated')).toThrow('unclosed')
})

test('all design samples survive CSV export/load with their edited component colors', () => {
  expect(new Set(designPresets.map(preset => preset.id)).size).toBe(designPresets.length)
  for (const preset of designPresets) {
    const overrides = { 'button.primary': { color: '#112233' } }
    expect(loadColorsCsv(colorsCsv(preset.colors, overrides, 'pr80', preset.id)))
      .toEqual({ colors: preset.colors, overrides, base: 'pr80', design: preset.id })
    expect(contrast(preset.colors.ink, preset.colors.paper)).toBeGreaterThanOrEqual(4.5)
    expect(contrast('#ffffff', preset.colors.accent)).toBeGreaterThanOrEqual(4.5)
  }
})

test('CSV cannot load arbitrary design names or CSS through a design row', () => {
  expect(() => loadColorsCsv('scope,component_selector,property,color,base\ndesign,:root,preset,unknown,pr80\n')).toThrow('unknown design')
})
