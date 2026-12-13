import { pr80, type Colors } from './themePalettes'

export const designPresets = [
  {
    id: 'air', name: 'Air', description: 'White space. Big type. A clear blue button.', inspiration: 'Apple', source: 'https://www.apple.com/mac/',
    colors: { ...pr80, paper: '#f5f5f7', ink: '#1d1d1f', muted: '#626267', line: '#dedee3', accent: '#0066cc', 'accent-dark': '#004e9c', 'accent-soft': '#e9f2ff', 'accent-line': '#c5d9f2', 'surface-tan': '#f0f3f8', 'on-dark': '#ffffff', highlight: '#d9e8ff', 'highlight-shadow': '#bad5f5' } satisfies Colors,
  },
  {
    id: 'gallery', name: 'Gallery', description: 'A full photo. Bold type. Black and white.', inspiration: 'Samsung', source: 'https://www.samsung.com/uk/lifestyle-tvs/',
    colors: { ...pr80, paper: '#f7f7f7', ink: '#101010', muted: '#595959', line: '#dedede', accent: '#1428a0', 'accent-dark': '#0c1a6b', 'accent-soft': '#e9edff', 'accent-line': '#cbd2f2', 'surface-tan': '#f1f2f6', 'on-dark': '#ffffff', highlight: '#c3d8f4', 'highlight-shadow': '#aac5e9' } satisfies Colors,
  },
  {
    id: 'habitat', name: 'Habitat', description: 'Soft greens. Natural light. Rounded forms.', inspiration: 'Muuto', source: 'https://www.muuto.com/',
    colors: { ...pr80, paper: '#edf0e9', ink: '#263b30', muted: '#52624f', line: '#ccd4c5', accent: '#2e5b46', 'accent-dark': '#213f32', 'accent-soft': '#e0e7d9', 'accent-line': '#becbb3', 'surface-tan': '#e0e7d9', 'on-dark': '#f6f8f2', highlight: '#ced9c2', 'highlight-shadow': '#b8c8a9' } satisfies Colors,
  },
  {
    id: 'grid', name: 'Grid', description: 'Straight lines. Useful details. Burnt orange.', inspiration: 'Vitsœ', source: 'https://www.vitsoe.com/us/about/good-design',
    colors: { ...pr80, paper: '#ffffff', ink: '#252525', muted: '#636363', line: '#d6d6d1', accent: '#a74320', 'accent-dark': '#803218', 'accent-soft': '#f4eee8', 'accent-line': '#d7c8ba', 'surface-tan': '#f4f4f1', 'on-dark': '#ffffff', highlight: '#edc6ae', 'highlight-shadow': '#dbae91' } satisfies Colors,
  },
  {
    id: 'atelier', name: 'Atelier', description: 'Paper tones. Quiet serif type. Fine borders.', inspiration: 'Aesop', source: 'https://www.aesop.com/',
    colors: { ...pr80, paper: '#f2eee4', ink: '#342c26', muted: '#6f655c', line: '#d2c8b9', accent: '#554334', 'accent-dark': '#33271d', 'accent-soft': '#e7dfd1', 'accent-line': '#cabeac', 'surface-tan': '#e7dfd1', 'on-dark': '#f2eee4', highlight: '#ddd0bb', 'highlight-shadow': '#cbb89c' } satisfies Colors,
  },
  {
    id: 'oaklight', name: 'Oaklight', description: 'Pale oak, blue-green details. A familiar RoomCraft welcome.', inspiration: 'RoomCraft', source: '',
    colors: { ...pr80, paper: '#fcfbf8', ink: '#243d40', muted: '#6f6556', line: '#d9c8ac', accent: '#2d545e', 'accent-dark': '#203e46', 'accent-soft': '#f2ede4', 'accent-line': '#cdb38c', 'surface-tan': '#f3eadc', 'on-dark': '#faf4e9', highlight: '#dfc59c', 'highlight-shadow': '#ccb084' } satisfies Colors,
  },
  {
    id: 'walnut', name: 'Walnut', description: 'Fresh white, walnut warmth. More room for the photograph.', inspiration: 'RoomCraft', source: '',
    colors: { ...pr80, paper: '#fbfaf8', ink: '#293a3e', muted: '#6b5c50', line: '#cdbba6', accent: '#365965', 'accent-dark': '#26414a', 'accent-soft': '#f0e9df', 'accent-line': '#b79977', 'surface-tan': '#f0e9df', 'on-dark': '#f5ebdb', highlight: '#d8b27b', 'highlight-shadow': '#bf945d' } satisfies Colors,
  },
  {
    id: 'japandi', name: 'Japandi', description: 'Pale wood and olive. A quiet, image-first introduction.', inspiration: 'RoomCraft', source: '',
    colors: { ...pr80, paper: '#fafbf8', ink: '#333a2c', muted: '#626653', line: '#d3cbb9', accent: '#475637', 'accent-dark': '#303e25', 'accent-soft': '#edf0e7', 'accent-line': '#bcb396', 'surface-tan': '#edf0e7', 'on-dark': '#f4f0e6', highlight: '#d7c8aa', 'highlight-shadow': '#bfae8a' } satisfies Colors,
  },
  {
    id: 'cabin', name: 'Cabin', description: 'Light pine and soft sage. A welcoming space to get started.', inspiration: 'RoomCraft', source: '',
    colors: { ...pr80, paper: '#fafbf8', ink: '#26382b', muted: '#56634f', line: '#c6cfba', accent: '#35533b', 'accent-dark': '#243b29', 'accent-soft': '#eaf0e8', 'accent-line': '#b3c09e', 'surface-tan': '#eaf0e8', 'on-dark': '#f4f1e4', highlight: '#d4b68a', 'highlight-shadow': '#b99561' } satisfies Colors,
  },
  {
    id: 'midcentury', name: 'Midcentury', description: 'Warm teak, muted blue. A wide view of your future room.', inspiration: 'RoomCraft', source: '',
    colors: { ...pr80, paper: '#fdfbf7', ink: '#303d40', muted: '#71604c', line: '#d9c19e', accent: '#385968', 'accent-dark': '#263e49', 'accent-soft': '#f4ecdf', 'accent-line': '#c8a772', 'surface-tan': '#f4ecdf', 'on-dark': '#fff3df', highlight: '#dfb864', 'highlight-shadow': '#c69a43' } satisfies Colors,
  },
] as const
export type DesignId = typeof designPresets[number]['id']
export function isDesignId(value: unknown): value is DesignId {
  return designPresets.some(preset => preset.id === value)
}
