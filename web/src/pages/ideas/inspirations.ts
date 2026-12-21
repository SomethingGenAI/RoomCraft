/**
 * Hardcoded room-style inspirations for the Ideas step. The art is original,
 * generated from each palette (see InspirationBoard), not retailer or stock
 * photography; swap in licensed photos later without changing this shape.
 */
export interface InspirationPalette {
  wall: string
  floor: string
  wood: string
  accent: string
  soft: string
}

export interface Inspiration {
  id: string
  style: string
  title: string
  palette: InspirationPalette
  /** Selects one of the furniture arrangements drawn in InspirationBoard. */
  layout: number
}

interface StyleSeed {
  style: string
  palette: InspirationPalette
  titles: [string, string, string, string]
}

const seeds: StyleSeed[] = [
  { style: 'Scandinavian', palette: { wall: '#eef1f4', floor: '#e4d2b8', wood: '#d8b68a', accent: '#9fb6c7', soft: '#f7f4ee' },
    titles: ['Bright and airy', 'Pale wood calm', 'Soft linen light', 'Quiet corner'] },
  { style: 'Minimal', palette: { wall: '#f4f3f1', floor: '#dedbd4', wood: '#cfc9bf', accent: '#2f2e2b', soft: '#ffffff' },
    titles: ['Clean lines', 'Monochrome ease', 'Less, but better', 'Open space'] },
  { style: 'Industrial', palette: { wall: '#cfccc6', floor: '#8f8578', wood: '#7a5c42', accent: '#3b3a38', soft: '#b1a695' },
    titles: ['Concrete and steel', 'Warehouse warmth', 'Raw and honest', 'Metal accents'] },
  { style: 'Cosy', palette: { wall: '#efe3d4', floor: '#c69a6d', wood: '#b07c4e', accent: '#b4654a', soft: '#f3e7d6' },
    titles: ['Warm retreat', 'Terracotta glow', 'Layered textures', 'Evening calm'] },
  { style: 'Bohemian', palette: { wall: '#efe7d6', floor: '#c9a878', wood: '#a9774c', accent: '#6f8f6a', soft: '#e7d9b8' },
    titles: ['Earthy and lush', 'Mix and match', 'Green and gold', 'Collected over time'] },
]

export const inspirations: Inspiration[] = seeds.flatMap(seed =>
  seed.titles.map((title, layout): Inspiration => ({
    id: `${seed.style.toLowerCase()}-${layout + 1}`,
    style: seed.style,
    title,
    palette: seed.palette,
    layout,
  })),
)

export const inspirationStyles = [...new Set(inspirations.map(item => item.style))]
