import { designPresets } from './designPresets'
import { colorsCsv } from './exportColors'
import { pr80, tokens } from './themePalettes'

export function designPrompt(): string {
  const sample = designPresets.find(preset => preset.id === 'oaklight')!
  return `Come up with a beautiful, cohesive RoomCraft design for a room furnishing app. Ask me briefly about my preferred mood, then create a ready-to-load CSV file. Keep text readable (at least 4.5:1 contrast for normal text) and give a short description of the look.

Return a downloadable UTF-8 CSV named roomcraft-my-design.csv, not CSS or application code. The exact five-column header is scope,component_selector,property,color,base. Quote every cell. Every row must use base "pr80".

Choose one existing layout using a design row with scope "design", component_selector ":root", property "preset", and one of these IDs:
${designPresets.map(preset => `${preset.id}: ${preset.name} — ${preset.description}`).join('\n')}
Do not invent a layout ID. Layout selection does not supply colors: include theme rows for your palette.

For each theme row use scope "theme", component_selector ":root", property "--TOKEN", and a six-digit #RRGGBB color. Supported tokens and defaults:
${tokens.map(token => `--${token}: ${pr80[token]}`).join('\n')}
Omitted tokens keep these defaults. Include all tokens when delivering a complete design. Keep danger colors clearly recognizable. Do not add arbitrary CSS, selectors, properties or extra columns.

This is a valid, importable example you can adapt:
${colorsCsv(sample.colors, {}, 'pr80', sample.id).replace(/^\uFEFF/, '').replaceAll('\r\n', '\n')}
To use the result: open RoomCraft → Edit Colors → Load colors → choose the CSV. Changes save locally; Undo restores the previous design.`
}
