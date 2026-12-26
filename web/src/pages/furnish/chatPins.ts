import type { CatalogueProductView, Plan } from '../../../../schema/ts/roomcraft'
import type { RoomDraft } from '../plan/model/room'

const pinPrefix = /^(?:(?:can|could|would) you\s+)?(?:please\s+)?(unpin|pin|unlock|lock|allow moving)\b\s*/i
const keepPosition = /^(?:(?:can|could|would) you\s+)?(?:please\s+)?(?:keep|leave)\s+(.+?)\s+(?:in place|in (?:its|their) current position[s]?|where (?:it is|they are))$/i
// Keep “bed and desk” together. Split “pin the bed and replace the desk” at the action.
const actionSeparator = /\s*(?:[,;.]\s*(?:and\s+)?(?:then\s+)?|\b(?:and|but)\s+(?:then\s+)?|\bthen\s+)(?=(?:(?:please|can you|could you|would you)\s+)?(?:unpin|pin|unlock|lock|allow moving|keep|leave|add|remove|replace|swap|move|make|use|regenerate|find|rotate|change)\b)/i

type PinEdit = { pins: string[]; remaining: string; error?: never } | { error: string; pins?: never; remaining?: never }

/** Explicit pin commands have the same authority as the Furnish pin buttons. Other
 * edit text stays with the planner. Resolve against placed pieces, never search hits. */
export function chatPins(message: string, plan: Plan | null, room: RoomDraft,
  catalogue: CatalogueProductView[], currentPins: string[]): PinEdit | null {
  const divider = message.indexOf(' · ')
  const utterance = divider < 0 ? message : message.slice(0, divider)
  const attachment = divider < 0 ? '' : message.slice(divider + 3)
  const clauses = utterance.trim().replace(/[.!?]+$/, '').split(actionSeparator)
  const pinClauses = clauses.filter(clause => pinPrefix.test(clause) || keepPosition.test(clause))
  if (!pinClauses.length) return null
  if (/\b(?:if|unless|instead of|without|whether)\b/i.test(utterance)) {
    return { error: 'Please state the pin change directly, for example “pin my bed”.' }
  }
  if (!plan) return { error: 'Verify the current layout before changing its pins in chat.' }
  const pins = new Set(currentPins)
  const products = new Map(catalogue.map(product => [product.facts.product_id, product]))
  const placed = new Set(plan.placements?.map(position => position.item))
  const choices = plan.items.filter(item => placed.has(item.id)).map(item => {
    if (item.source === 'owned') {
      const owned = room.owned_items.find(piece => piece.id === item.owned_item_id)
      return { item, label: owned?.label ?? item.id, aliases: [item.id, owned?.label, room.owned_item_info?.[item.owned_item_id]?.category] }
    }
    const product = products.get(item.product_id)
    const category = product?.facts.category
    return { item, label: product?.title ?? item.product_id, aliases: [item.id, item.product_id, product?.title,
      product?.title.split(' - ')[0], category?.replaceAll('_', ' '),
      category === 'floor_lamp' ? 'lamp' : undefined] }
  })
  for (const clause of pinClauses) {
    const action = clause.match(pinPrefix)?.[1] ?? 'pin'
    const target = (clause.match(keepPosition)?.[1] ?? clause.replace(pinPrefix, '')).replace(/\s+(?:please|in (?:its current )?place|in its current position)$/i, '')
    for (const part of target.split(/\s+and\s+/i)) {
      let name = part.replace(/^(?:my|the|this|that)\s+/i, '').trim()
      if (attachment && /^(?:this|that|it|piece|item|one)$/i.test(name)) name = attachment
      const matches = choices.filter(choice => choice.aliases.some(alias => alias?.toLowerCase() === name.toLowerCase()))
      if (matches.length !== 1) {
        const options = matches.map(match => match.label + ' (' + match.item.id + ')').join(' or ')
        return { error: options ? 'Repeat the pin or unpin command with one of these pieces: ' + options + '.' : 'Name a piece in the verified layout to pin or unpin.' }
      }
      const { item } = matches[0]
      if (item.source === 'owned') return { error: 'Select the furniture you own and choose Keep in place or Allow moving.' }
      if (/^(unpin|unlock|allow moving)$/i.test(action)) pins.delete(item.id)
      else pins.add(item.id)
    }
  }
  const remaining = clauses.filter(clause => !pinClauses.includes(clause)).join(' and ')
  return { pins: [...pins], remaining: remaining && attachment ? remaining + ' · ' + attachment : remaining }
}
