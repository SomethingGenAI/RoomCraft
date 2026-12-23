import snapshot from './main-color-snapshot.json'

export const mainColorCommit = snapshot.commit
const colorProperty = (property: string) => property === 'color' || property.endsWith('-color') ||
  ['background', 'background-image', 'border', 'border-top', 'border-right', 'border-bottom', 'border-left', 'outline', 'box-shadow', 'text-shadow', 'fill', 'stroke'].includes(property)

/** Use Main's actual colour declarations, including media queries and fixed HEX values.
 * Layout and typography continue to come from PR #80. Source commit is frozen in the snapshot.
 */
export function mainColorStyles(): string {
  function rules(list: CSSRuleList): string {
    return Array.from(list).map(rule => {
      if (rule instanceof CSSStyleRule) {
        if (rule.selectorText.includes(':root')) return ''
        const declarations = Array.from(rule.style).filter(colorProperty)
          .map(property => `${property}:${rule.style.getPropertyValue(property)};`).join('')
        return declarations ? `:root[data-color-base="main"] :is(${rule.selectorText}){${declarations}}` : ''
      }
      if (rule instanceof CSSMediaRule) return `@media ${rule.conditionText}{${rules(rule.cssRules)}}`
      if (rule instanceof CSSSupportsRule) return `@supports ${rule.conditionText}{${rules(rule.cssRules)}}`
      return ''
    }).join('\n')
  }
  if (typeof CSSStyleSheet.prototype.replaceSync !== 'function') return ''
  return snapshot.styles.map(source => {
    const sheet = new CSSStyleSheet()
    sheet.replaceSync(source.css.replace(/@import[^;]+;/g, ''))
    return rules(sheet.cssRules)
  }).join('\n')
}
