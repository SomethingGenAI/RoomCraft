/** Synthetic catalogue/plan snapshots exercise drawing only, never room-fit evidence. */
import { cleanup, fireEvent, render, renderHook, screen, act } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import type { CatalogueItem, ProductSnapshot } from '../../../../schema/ts/roomcraft'
import { catalogue, roomFixture, snapshot, verified, white } from '../../api/planning.fixtures'
import { measuredRoom, previewRoom, type CataloguePiece } from './cataloguePreview'
import { drawFloor } from '../plan/drawing/floor'
import PlanPage from '../plan/PlanPage'
import { usePlanPointer } from '../plan/interaction/usePlanPointer'
import { moveItem } from '../plan/model/room'
import { createRoom } from '../plan/model/sample'

afterEach(() => { cleanup(); vi.restoreAllMocks(); vi.unstubAllGlobals() })
const sourced: ProductSnapshot = { w_cm: 60, d_cm: 40, height_cm: 75, front_clearance_cm: 10, left_clearance_cm: 20,
  back_clearance_cm: 30, right_clearance_cm: 40, price_cents: 5000, delivery_fee_cents: 0, delivery_mode: 'order', price_checked_at: '2026-12-03' }
const product = { ...white, planning_snapshot: sourced }
const piece: CataloguePiece = { id: 'catalogue_desk', product_id: white.facts.product_id, placement: { x_cm: 100, y_cm: 100, rotation: 0 } }
const layout = { width: 500, height: 500, scale: 1, left: 0, top: 0 }
function paint(room: ReturnType<typeof roomFixture>, selected: string | undefined = piece.id) {
  const shaded: number[][] = []
  const ctx = new Proxy({ createLinearGradient: () => ({ addColorStop: vi.fn() }), fillStyle: '', fillRect: (x: number, y: number, w: number, d: number) => {
    if (ctx.fillStyle === '#f7eddda6') shaded.push([x, y, w, d])
  } }, { get: (target, key) => key in target ? target[key as keyof typeof target] : () => {} }) as unknown as CanvasRenderingContext2D
  drawFloor(ctx, room, 500, selected, layout, false, true)
  return shaded
}
function plan() {
  const response = verified({ room: measuredRoom(roomFixture()), budget_cents: 50000 } as Parameters<typeof verified>[0])
  const item = response.plan!.items[0] as CatalogueItem
  item.snapshot = { ...sourced, left_clearance_cm: 0, right_clearance_cm: 70 }
  return response.plan!
}

test('Furnish draws the same selected access markers as Plan without changing room input', () => {
  const room = createRoom(true)
  const item = room.owned_items[0]
  room.owned_item_info = { [item.id]: { access_sides: ['front', 'left'] } }
  const original = structuredClone(room)
  function markers(furnitureOnly: boolean, selected?: string) {
    const strokes: string[] = []
    const ctx = new Proxy({ createLinearGradient: () => ({ addColorStop: vi.fn() }), strokeStyle: '', fillStyle: '',
      stroke: () => { if (ctx.strokeStyle === '#075f9e') strokes.push('edges') },
      fill: () => { if (ctx.fillStyle === '#075f9e') strokes.push('front') },
    }, { get: (target, key) => key in target ? target[key as keyof typeof target] : () => {} }) as unknown as CanvasRenderingContext2D
    drawFloor(ctx, room, 500, selected, layout, false, furnitureOnly)
    return strokes
  }
  expect(markers(true, item.id)).toEqual(['edges', 'front'])
  expect(markers(true, item.id)).toEqual(markers(false, item.id))
  expect(markers(true)).toEqual([])
  expect(room).toEqual(original)
})

test.each([
  [0, [[100, 140, 60, 10], [80, 100, 20, 40], [100, 70, 60, 30], [160, 100, 40, 40]]],
  [90, [[90, 100, 10, 60], [100, 80, 40, 20], [140, 100, 30, 60], [100, 160, 40, 40]]],
  [180, [[100, 90, 60, 10], [160, 100, 20, 40], [100, 140, 60, 30], [60, 100, 40, 40]]],
  [270, [[140, 100, 10, 60], [100, 160, 40, 20], [70, 100, 30, 60], [100, 60, 40, 40]]],
] as const)('initial catalogue shade follows all four local sides at %s degrees', (rotation, expected) => {
  const room = roomFixture()
  const preview = previewRoom(room, [{ ...piece, placement: { ...piece.placement!, rotation } }], [product])
  expect(paint(preview)).toEqual(expected)
  expect(paint(preview, 'other_item')).toEqual([])
  expect(room.owned_items).toEqual([])
})

test('matching verified-plan snapshot retains its access policy rather than replacing it with catalogue defaults', () => {
  const preview = previewRoom(roomFixture(), [piece], [product], plan(), snapshot)
  expect(paint(preview)).toEqual([[100, 140, 60, 10], [100, 70, 60, 30], [160, 100, 70, 40]])
  expect(preview.owned_items[0]).toMatchObject({ clearance_source: 'plan_snapshot' })
})

test.each(['product', 'item', 'catalogue', 'room', 'certificate', 'assembly'])('stale or forged %s identity cannot supply plan geometry or clearance', problem => {
  const stale = plan(), item = stale.items[0] as CatalogueItem
  if (problem === 'product') { item.product_id = 'another_product'; item.snapshot.w_cm = 999 }
  if (problem === 'item') item.id = 'another_item'
  if (problem === 'catalogue') stale.catalogue_snapshot = 'sha256:' + 'b'.repeat(64)
  if (problem === 'room') stale.room_revision++
  if (problem === 'certificate') stale.verification!.passed = false
  if (problem === 'assembly') item.snapshot.purchase_lines = [{ product_id: 'another_product', quantity: 1 }] as ProductSnapshot['purchase_lines']
  const preview = previewRoom(roomFixture(), [piece], [product], stale, snapshot)
  expect(paint(preview)).toEqual(paint(previewRoom(roomFixture(), [piece], [product])))
  expect(preview.owned_items[0]).toMatchObject({ clearance_source: 'catalogue_policy', w_cm: 60, d_cm: 40 })
  expect(previewRoom(roomFixture(), [piece], [], stale, snapshot).owned_items).toEqual([])
})

test.each(['missing_snapshot', 'missing_side', 'forged_dimensions', 'nonfinite'])('unknown or invalid %s draws no invented clearance', problem => {
  const source = structuredClone(product)
  if (problem === 'missing_snapshot') delete (source as { planning_snapshot?: ProductSnapshot }).planning_snapshot
  if (problem === 'missing_side') delete source.planning_snapshot.right_clearance_cm
  if (problem === 'forged_dimensions') source.planning_snapshot.w_cm = 999
  if (problem === 'nonfinite') source.planning_snapshot.front_clearance_cm = Infinity
  const preview = previewRoom(roomFixture(), [piece], [source])
  expect(paint(preview)).toEqual([])
  expect(preview.owned_items[0]).toMatchObject({ w_cm: 60, d_cm: 40 })
})

test('explicit zero clearances remain known and owned-item clearances use the same drawing path', () => {
  const room = roomFixture()
  room.owned_items = [{ id: piece.id, label: 'Owned desk', w_cm: 60, d_cm: 40, height_cm: 75,
    front_clearance_cm: 10, left_clearance_cm: 20, back_clearance_cm: 30, right_clearance_cm: 40, mode: 'fixed', placement: piece.placement }]
  expect(paint(room)).toEqual(paint(previewRoom(roomFixture(), [piece], [product])))
  const zero = { ...product, planning_snapshot: { ...sourced, front_clearance_cm: 0, left_clearance_cm: 0, back_clearance_cm: 0, right_clearance_cm: 0 } }
  const preview = previewRoom(roomFixture(), [piece], [zero])
  expect(paint(preview)).toEqual([])
  expect(preview.owned_items[0]).toMatchObject({ clearance_source: 'catalogue_policy', front_clearance_cm: 0, right_clearance_cm: 0 })
})

test('pointer drag previews move the sourced shade while preserving saved furniture and commit behavior', () => {
  const saved = previewRoom(roomFixture(), [piece], [product])
  const onPreview = vi.fn(), onCommit = vi.fn(), onSelect = vi.fn()
  const { result } = renderHook(() => usePlanPointer(saved, saved, piece.id, onSelect, onPreview, onCommit, true))
  const canvas = { clientWidth: 500, clientHeight: 500, setPointerCapture: vi.fn(), getBoundingClientRect: () => ({ left: 0, top: 0, width: 500, height: 500 }) }
  const camera = result.current.layoutFor(500, 500)
  const event = (x: number, y: number) => ({ button: 0, pointerId: 1, clientX: camera.left + x * camera.scale, clientY: camera.top + y * camera.scale, currentTarget: canvas }) as unknown as React.PointerEvent<HTMLCanvasElement>
  act(() => result.current.onPointerDown(event(110, 110)))
  act(() => result.current.onPointerMove(event(140, 130)))
  expect(paint(onPreview.mock.calls[0][0])).toEqual(paint(moveItem(saved, piece.id, 130, 120)))
  expect(saved.owned_items[0].placement).toEqual(piece.placement)
  expect(onCommit).not.toHaveBeenCalled()
  act(() => result.current.onPointerUp(event(140, 130)))
  expect(onCommit).toHaveBeenCalledWith(onPreview.mock.calls[0][0])
})

test.each(['catalogue', 'plan', 'missing'])('selection exposes accessible operating-clearance wording for %s source', source => {
  vi.stubGlobal('ResizeObserver', class { observe() {} disconnect() {} })
  vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(null)
  const room = previewRoom(roomFixture(), [piece], source === 'missing' ? catalogue.products : [product], source === 'plan' ? plan() : null, snapshot)
  render(<PlanPage room={room} onChange={vi.fn()} picks={[]} products={[product]} pieces={[piece]} />)
  fireEvent.click(screen.getByRole('button', { name: 'Edit ' + product.title }))
  const expected = source === 'missing' ? 'Access and use space unavailable.' : source === 'plan' ?
    'Shaded: access and use space (plan allowance).' :
    'Shaded: access and use space (catalogue allowance).'
  expect(screen.getByText('Drag to move.')).toBeInTheDocument()
  expect(screen.getByRole('img', { name: /Floor plan:/ })).toHaveAccessibleName(expect.stringContaining(expected))
  expect(screen.getByRole('img', { name: /Floor plan:/ })).toHaveAccessibleName(expect.stringContaining('Fit requires verification.'))
})
