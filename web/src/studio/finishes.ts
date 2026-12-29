import type { CatalogueProductView, PlanFinish } from '../../../schema/ts/roomcraft'

// The offline intake preview and Studio both render the same small slice of a product.
export type DrawingProduct = Pick<CatalogueProductView, 'title' | 'colour_label' | 'plan_finish'> & {
  facts: Pick<CatalogueProductView['facts'], 'category' | 'width_cm' | 'depth_cm'>
}

// Illustration swatches, not retailer colour specifications. A named weave is one
// material even when its yarn colours are separated by a slash.
const swatches = new Map(Object.entries({
  'tallmyra white/black': '#b4afa6', 'tallmyra black/grey': '#4c4d54',
  'tibbleby beige/grey': '#918f8c', 'tibbleby beige-grey': '#b6b3aa',
  'tibbleby dark red': '#804942', 'tonerud red': '#b72c31', 'tonerud blue': '#385f94',
  'tonerud dark beige': '#b69c81', 'letafors yellow-beige': '#cfb482',
  'remmarn grey/beige': '#b9b19d', 'remmarn dark blue': '#41455c',
  'gunnared black/grey': '#49494d', 'gunnared medium grey': '#54535a',
  'gunnared light green': '#b1b5a3', 'gunnared beige': '#dcd8c9',
  'kelinge grey-blue': '#90adac', 'kelinge grey-turquoise': '#406460',
  'knisa light grey': '#939593', 'knisa black': '#232125',
  'vissle deep green': '#08744e', 'vissle green': '#168352', 'vissle grey': '#58575d',
  'lejde grey': '#858382', 'lejde light grey': '#c6c1b6', 'kilanda grey-brown': '#6e604e',
  'kilanda dark blue': '#3f4f60', 'alhamn deep orange-red': '#8d2b16',
  'klovsta grey/white': '#bebebc', 'mangbyn brown/multicolour': '#995740',
  'hemmesta grey-green': '#81948a', 'naggen grey-green': '#a1a580',
  'grimsmala black/beige': '#383438', 'viarp beige/brown': '#b9ab94',
  'white/beige': '#dfc7b5', 'beige/grey': '#b7b0a3', 'white/black': '#a9a8a2',
  'black/grey': '#4e4d4d', 'white stained oak': '#e3d3b9', 'white stained': '#f0efea',
  'white stain': '#f1efeb', 'white': '#f4f3ed', 'off-white': '#e8e4da',
  'black': '#302f30', 'black-brown': '#3d312a', 'brown-black': '#403732',
  'black oak': '#373431', 'black ash': '#343333', 'black-grey': '#39393a',
  'anthracite': '#464649', 'charcoal': '#454443', 'grey': '#9a9a96',
  'dark grey': '#535356', 'light grey': '#c5c5c0', 'medium grey': '#828180',
  'grey-beige': '#b6ad9e', 'light grey-beige': '#d6cdbd', 'brown-beige': '#70604e',
  'grey-brown': '#948577', 'grey-green': '#889885', 'green-grey': '#838c76',
  'grey-turquoise': '#71878c', 'dark grey-blue': '#454e5a', 'grey-blue': '#8296a3',
  'green': '#627e63', 'light green': '#bbc3a5', 'sea blue': '#3597be',
  'blue': '#3c6594', 'dark blue': '#37455a', 'bright blue': '#0b568e',
  'light blue': '#a0b7bc', 'blue stained': '#507f99', 'red': '#a13f36',
  'red-brown': '#b65b44', 'orange': '#bd6237', 'pink': '#d7999d', 'light pink': '#dfb1b2',
  'light brown-pink': '#b59288', 'aubergine': '#694151', 'yellow': '#ebc461',
  'dark yellow': '#c79b39', 'pale yellow': '#f1dd96', 'beige': '#d1bfa8',
  'light beige': '#d4c8b7', 'dark beige': '#b69d80', 'brown': '#926d4e',
  'light brown': '#cf9f71', 'dark brown': '#544032', 'dark brown oak': '#503a2e',
  'ash': '#ddc29c', 'brown ash': '#79543c', 'birch': '#ead3ad', 'bamboo': '#cca163',
  'pine': '#e5c399', 'acacia': '#b58350', 'natural': '#d7ba92', 'beech': '#d1a878',
  'brown beech': '#705a46', 'antique stain': '#af7651', 'oak': '#caa46e',
  'warm oak': '#c19761', 'walnut': '#6b5441', 'brown walnut': '#805839',
  'brass': '#bf9757', 'brass-plated': '#bc9459', 'nickel-plated': '#a4a39e',
  'silver-colour': '#b3b4b1', 'metal': '#77787b', 'galvanised': '#b0b4b3',
  'chrome': '#b6bbbc', 'chrome-plated': '#babec0', 'glass': '#c8d1d1',
  'frosted glass': '#cfdbd9', 'marble': '#b5b3ab', 'white marble': '#eceae6',
  'anthracite marble': '#484442', 'travertine': '#dad2c5',
}))

function swatch(material: string) {
  const name = material.replace(/\b(?:solid|veneer|effect|textile)\b/g, '').trim().replace(/\s+/g, ' ')
  const plain = name.replace(/ stained$/, '')
  return swatches.get(name) ?? swatches.get(plain) ??
    swatches.get(plain.slice(plain.indexOf(' ') + 1)) // e.g. a new fabric followed by “light beige”
}

// The order of components is category-specific. A slash can also separate a
// weave's yarns or name a bed base. Keep those names together whenever possible.
function parts(kind: string, title: string, label: string): [frame: string, surface: string] {
  const [first, ...rest] = label.split('/')
  const second = rest.join('/')
  if (kind === 'bed') {
    const cover = label.replace(/\/(?:luroy|leirsund|lonset)$/, '')
    return [cover, cover]
  }
  if (kind === 'shoe_storage_bench' && title.startsWith('kallso')) return [first, 'oak']
  if (kind === 'shelf' && title.startsWith('skruvby')) return [first, 'white stained oak']
  if ((kind === 'shelf' || kind === 'stool') && label === 'blue') return ['bright blue', 'bright blue']
  if (kind === 'floor_lamp') {
    if (second && /^(ringsta|nymo|strandad|stockholm)/.test(title)) return [second, first.replace(' brass','')]
    if (label === 'nickel-plated white') return ['nickel-plated', 'white']
  }
  if (kind === 'desk' || kind === 'coffee_table' || kind === 'side_table') {
    if (title.startsWith('ammaryd') && !second) return [first, 'oak']
    if (title.startsWith('lagkapten') && first === 'grey') return [second || first, 'dark grey']
    if (label === 'white stained/oak effect') return ['white stained oak', 'white stained oak']
    if (second === 'glass') return [first, second]
    if (second === 'fibre cement') return [first, first]
    if (second.endsWith(' glass')) return [first, second.replace(' glass', '')]
    if (second) return [second, first]
  }
  if (kind === 'chest_of_drawers') {
    if (first.includes('inner drawers')) return [second, second]
    if (label === 'dark brown/oak effect') return ['dark brown oak', 'dark brown oak']
    if (second === 'frosted glass') return [second, first]
  }
  if (kind === 'chair') {
    if (title.startsWith('gronsta')) return [rest[0] || 'dark brown', first]
    if (title.startsWith('skalsta')) return [rest.at(-1) || first, first]
    if (title.startsWith('skansnas')) return [first, 'natural']
    if (title.startsWith('sandsberg') && first === 'blue') return ['sea blue', 'sea blue']
    if (second === 'pine' && first.endsWith('stained')) return [first, first]
  }
  if (kind === 'sofa' && title.startsWith('applaryd') && second === 'black') return [second, first]
  if (kind === 'pouf' && title.startsWith('emmislov')) return ['black', label]
  if (kind === 'sofa' && title.startsWith('grillstorp')) {
    const fabric = label.replace(/^(gunnared|viarp)\//, '$1 ').replace(/[ /](oak|black|metal)$/, '')
    return [label.split(/[ /]/).at(-1)!, fabric]
  }
  if (!second && title.startsWith('ekenaset')) return ['dark brown', first]
  if (!second && title.startsWith('arsunda')) return ['birch', first]
  if (!second || swatches.has(label)) return [label, label]
  return [first, second]
}

// The intake sheet flags a new category until an appropriate top view exists.
function drawingShape(kind: string) {
  if (['floor_lamp','chair','stool','bed'].includes(kind)) return kind
  if (['sofa','armchair','pouf','footstool'].includes(kind)) return 'lounge'
  if (kind === 'coat_rack' || kind === 'clothes_rail') return 'rack'
  if (['desk','side_table','coffee_table','open_storage_table'].includes(kind)) return 'table'
  if (['wardrobe','shelf','chest_of_drawers','bench','shoe_rack','shoe_storage_bench','storage_trolley'].includes(kind)) return 'storage'
  return 'generic'
}

export function planColours({ title, colour_label, plan_finish, facts }: DrawingProduct) {
  const normalise = (value: string) => value.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase().trim()
  const name = normalise(title)
  const label = normalise(colour_label?.trim() || title.split(/,| - /).at(-1)!)
    .replace(/\s*\/\s*/g, '/').replace(/^in\/outdoor[ /]+/, '')
    .replace(/\s+Ø?\d+(?:\s*[x×]\s*\d+)*\s*cm$/i, '').replaceAll('gray', 'grey')
  const [body, top] = parts(facts.category, name, label)
  const shape = drawingShape(facts.category)
  const frame = swatch(body)
  const surface = swatch(top)
  const neutral = '#bdb9b2'
  const override = plan_finish && [plan_finish.frame, plan_finish.surface].every(s => /^#[0-9a-f]{6}$/i.test(s))
  const colours: PlanFinish = override ? plan_finish : {
    frame: frame ?? neutral, surface: surface ?? neutral,
  }
  return {
    ...colours,
    shape,
    source: override ? 'override' : !frame || !surface ? 'unknown' : colour_label?.trim() ? 'label' : 'title',
    wood: /\b(ash|birch|oak|pine|acacia|beech|walnut|bamboo|stain|stained)\b/.test(top),
    glass: label.endsWith('glass') && shape === 'table',
  }
}
