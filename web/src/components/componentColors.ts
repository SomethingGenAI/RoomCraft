import { isHex } from './themePalettes'

export const colorProperties = [
  'background-color', 'color', 'border-top-color', 'border-right-color',
  'border-bottom-color', 'border-left-color', 'outline-color', 'fill', 'stroke',
  'text-decoration-color', 'caret-color', 'accent-color',
] as const
export type ColorProperty = typeof colorProperties[number]
export type Overrides = Record<string, Partial<Record<ColorProperty, string>>>

export function componentSelector(element: Element): string {
  if (element.id && element.id !== 'root') return `#${CSS.escape(element.id)}`
  const classes = Array.from(element.classList).filter(name => !/^(active|selected|dragging|hover|is-|has-)/.test(name))
  if (classes.length) return element.tagName.toLowerCase() + classes.map(name => '.' + CSS.escape(name)).join('')
  if (!element.parentElement || element.parentElement.id === 'root') return element.tagName.toLowerCase()
  const siblings = Array.from(element.parentElement.children).filter(sibling => sibling.tagName === element.tagName)
  return `${componentSelector(element.parentElement)} > ${element.tagName.toLowerCase()}:nth-of-type(${siblings.indexOf(element) + 1})`
}

export function readOverrides(value: unknown): Overrides {
  if (!value || typeof value !== 'object' || Array.isArray(value)) return {}
  const result: Overrides = {}
  for (const [selector, properties] of Object.entries(value)) {
    if (['__proto__', 'constructor', 'prototype'].includes(selector) || selector.length > 1024 || /[{}<]/.test(selector) || !properties || typeof properties !== 'object') continue
    try { document.querySelector(selector) } catch { continue }
    const valid = Object.fromEntries(Object.entries(properties).filter(([property, color]) =>
      colorProperties.includes(property as ColorProperty) && (isHex(color) || color === 'transparent' || color === 'none')))
    if (Object.keys(valid).length) result[selector] = valid
  }
  return result
}

export function computedHex(element: Element, property: ColorProperty): string {
  const value = getComputedStyle(element).getPropertyValue(property)
  if (/^#[0-9a-f]{6}$/i.test(value)) return value
  const numbers = value.match(/[\d.]+/g)
  if (!numbers || numbers.length < 3) return '#ffffff'
  return '#' + numbers.slice(0, 3).map(n => Math.min(255, Math.max(0, Math.round(Number(n)))).toString(16).padStart(2, '0')).join('')
}
