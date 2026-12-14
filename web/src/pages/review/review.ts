import type { Plan, Room } from '../../../../schema/ts/roomcraft'

export const euro = (cents: number) => new Intl.NumberFormat('de-DE', { style: 'currency', currency: 'EUR' }).format(cents / 100)
export const dimensions = (item: { w_cm: number; d_cm: number; height_cm: number }) => `${item.w_cm} × ${item.d_cm} × ${item.height_cm} cm`

/** Match the shared Python contract's defaults; editor-only artwork is excluded. */
function roomInput(room: Room): Room {
  return {
    schema_version: room.schema_version, id: room.id, revision: room.revision,
    name: room.name ?? null, ceiling_height_cm: room.ceiling_height_cm, outline: room.outline,
    openings: room.openings ?? [], sloped_zones: room.sloped_zones ?? [],
    obstacles: (room.obstacles ?? []).map(item => ({ ...item, label: item.label ?? null })),
    keep_free_zones: (room.keep_free_zones ?? []).map(item => ({ ...item, label: item.label ?? null })),
    owned_items: (room.owned_items ?? []).map(item => ({ ...item, front_clearance_cm: item.front_clearance_cm ?? 0, placement: item.placement ?? null })),
  }
}

/** Key ordering matches compute_input_hash in the shared schema. No geometry is checked here. */
function canonical(value: unknown): string {
  if (Array.isArray(value)) return `[${value.map(canonical).join(',')}]`
  if (value !== null && typeof value === 'object') return `{${Object.entries(value).sort(([a], [b]) => a < b ? -1 : a > b ? 1 : 0).map(([key, entry]) => `${JSON.stringify(key)}:${canonical(entry)}`).join(',')}}`
  return JSON.stringify(value)
}

export async function reviewInputHash(plan: Plan, room: Room): Promise<string> {
  const input = { room: roomInput(room), plan: {
    room_id: plan.room_id, room_revision: plan.room_revision, catalogue_snapshot: plan.catalogue_snapshot,
    budget_cents: plan.budget_cents, placements: plan.placements ?? [],
    items: plan.items.map(item => item.source === 'catalogue' ? { ...item, pinned: item.pinned ?? false } : item),
  } }
  const hash = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(canonical(input)))
  return `sha256:${Array.from(new Uint8Array(hash), byte => byte.toString(16).padStart(2, '0')).join('')}`
}

/** Consume only backend-admitted plans. This freshness check never replaces can_show_plan. */
export async function reviewIssue(plan: Plan | null, room: Room): Promise<string> {
  const verification = plan?.verification
  if (!plan || !verification) return 'A verified plan is needed before you can review or export your room.'
  if (!verification.passed || verification.violations?.length) return 'The plan did not pass its checks. Return to Furnish to resolve the conflict.'
  if (plan.room_id !== room.id || plan.room_revision !== room.revision || verification.input_hash !== await reviewInputHash(plan, room)) return 'Your room or plan has changed. Check the plan again before reviewing or exporting.'
  const total = plan.items.reduce((sum, item) => sum + (item.source === 'catalogue' ? item.snapshot.price_cents + item.snapshot.delivery_fee_cents : 0), 0)
  const placed = new Set((plan.placements ?? []).map(placement => placement.item))
  if (total !== verification.total_cents || total > plan.budget_cents || placed.size !== plan.items.length || plan.items.some(item => !placed.has(item.id))) return 'The plan result is incomplete. Check the plan again before reviewing or exporting.'
  for (const owned of room.owned_items ?? []) {
    const ref = plan.items.find(item => item.source === 'owned' && item.owned_item_id === owned.id)
    if (owned.mode !== 'replace' && !ref) return 'Owned furniture is missing from this plan. Check the plan again.'
  }
  if (plan.items.some(item => item.source === 'owned' && !room.owned_items?.some(owned => owned.id === item.owned_item_id && owned.mode !== 'replace'))) return 'This plan refers to furniture that is no longer in your room.'
  return ''
}

/** Product measurements stay in the product's own frame, even when rotated. */
export function reviewItems(plan: Plan, room: Room) {
  return plan.items.map(item => {
    const owned = item.source === 'owned' ? room.owned_items?.find(owned => owned.id === item.owned_item_id) : undefined
    const size = item.source === 'catalogue' ? item.snapshot : owned!
    return { id: item.id, name: item.source === 'catalogue' ? item.product_id : owned!.label,
      owned: item.source === 'owned', w_cm: size.w_cm, d_cm: size.d_cm, height_cm: size.height_cm,
      placement: plan.placements!.find(placement => placement.item === item.id)!,
      price: item.source === 'catalogue' ? item.snapshot.price_cents : 0,
      delivery: item.source === 'catalogue' ? item.snapshot.delivery_fee_cents : 0,
      checked: item.source === 'catalogue' ? item.snapshot.price_checked_at : null,
      image: '', description: '', store: '', url: '', unpriced: false,
    }
  })
}
