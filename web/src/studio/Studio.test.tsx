import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import type { ManualPlanRequest, PlanRequest } from '../../../schema/ts/roomcraft'
import { catalogue, product, roomFixture, verified } from '../api/planning.fixtures'
import { checkPlan, interpretWishes, planRoom } from '../api/planning'
import { addFurniture, furniturePresets } from '../pages/plan/model/furniture'
import { atWall, insertPiece, lowerPrice, simpleEdit, turnInside } from './edits'
import { canShop } from './shopping'
import Studio from './Studio'

vi.mock('../api/catalogue', () => ({ loadCatalogue: async () => catalogue }))
vi.mock('../api/planning', () => ({
  planRoom: vi.fn(), checkPlan: vi.fn(), interpretWishes: vi.fn(),
}))

afterEach(() => { cleanup(); vi.restoreAllMocks() })

beforeEach(() => {
  vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(null)
  vi.mocked(interpretWishes).mockReset().mockResolvedValue({
    profile: { must_haves: ['desk'] }, reply: 'Desk', follow_up_question: null,
    catalogue: { categories: ['desk'], unsupported_categories: [], disliked_attribute_tags: [] },
    prompt_version: 'test',
  })
  vi.mocked(planRoom).mockReset().mockImplementation(async request => verified(request))
  vi.mocked(checkPlan).mockReset().mockImplementation(async ({request,candidate}:ManualPlanRequest) => {
    const response = verified(request)
    response.plan!.placements = candidate.placements
    return response
  })
})

const button = (name:string) => screen.getByRole('button', {name})
const click = (name:string) => fireEvent.click(button(name))
const change = (input:Element,value:string) => fireEvent.change(input, {target:{value}})

async function furnish() {
  render(<Studio/>)
  await waitFor(() => expect(button('Furnish room')).toBeEnabled())
  click('Furnish room')
  await waitFor(() => expect(button('Shopping list')).toBeEnabled())
}

test('wall edit and undo recheck exact poses without another language call', async () => {
  await furnish()
  change(screen.getByLabelText('Ask RoomCraft'), 'Move the desk to the left side of the room.')
  click('Send request')
  await waitFor(() => expect(checkPlan).toHaveBeenCalledTimes(1))
  expect(vi.mocked(checkPlan).mock.calls[0][0].candidate.placements?.[0].x_cm).toBe(0)
  await waitFor(() => expect(button('Shopping list')).toBeEnabled())
  click('Undo')
  await waitFor(() => expect(checkPlan).toHaveBeenCalledTimes(2))
  expect(vi.mocked(checkPlan).mock.calls[1][0].candidate.placements?.[0].x_cm).toBe(20)
  expect(planRoom).toHaveBeenCalledTimes(1)
  expect(interpretWishes).toHaveBeenCalledTimes(1)
  click('Shopping list')
  expect(screen.getByRole('link', {name:/desk_white/})).toHaveAttribute('href','https://example.test/desk_white')
  click('Room')
  change(screen.getByLabelText('width'), '310')
  expect(button('Shopping list')).toBeDisabled()
  expect(button('Try another layout')).toBeDisabled()
  click('Apply size')
  expect(button('Shopping list')).toBeDisabled()
  expect(button('Try another layout')).toBeEnabled()
})

test('fixed owned shelf uses the catalogue category and keyboard centimetres', async () => {
  render(<Studio/>)
  await waitFor(() => expect(button('Furnish room')).toBeEnabled())
  click('Shelf')
  fireEvent.keyDown(button('Shelf'), {key:'ArrowDown',shiftKey:true})
  expect(screen.getByLabelText('From top wall (cm)')).toHaveValue(10)
  const confirm = vi.spyOn(window, 'confirm').mockReturnValue(false)
  click('Remove Shelf')
  expect(confirm).toHaveBeenCalled()
  confirm.mockRestore()
  click('Furnish room')
  await waitFor(() => expect(planRoom).toHaveBeenCalled())
  const request = vi.mocked(planRoom).mock.calls[0][0]
  const shelf = request.room.owned_items![0]
  expect(request.owned_items?.[shelf.id].category).toBe('shelf')
  expect(shelf.mode).toBe('fixed')
  expect(shelf.placement?.y_cm).toBe(10)
})

test('pins and compound instructions cannot be silently overridden by a shortcut', () => {
  const {room,id} = addFurniture(roomFixture(),furniturePresets[0])
  expect(atWall(room,id,'right',[id])).toBeNull()
  expect(simpleEdit('Move the bed left and change the desk')).toBeNull()
  expect(simpleEdit('Move my bed left by 5 cm')).toBeNull()
  expect(simpleEdit('Please move the bed left!')).toEqual({category:'bed',action:'left'})
})

test('cheaper bed compares sleeping dimensions, excluding unknown sizes', () => {
  function bed(size:string,cents:number) {
    const p = product('bed'+cents,'dark',cents)
    p.facts.category = 'bed'
    p.title = 'Frame '+size
    return p
  }
  const current = bed('140x200 cm',30000)
  const alternative = bed('140 × 200 cm',24000)
  const others = [bed('90x200 cm',4000),bed('unknown',10000),bed('140x190 cm',14000)]
  expect(lowerPrice(current,others)).toBeUndefined()
  expect(lowerPrice(current,[...others,alternative])).toBe(alternative)
})

test('a different SKU, missing part, bad certificate or wrong total blocks shopping', () => {
  const response = verified({room:roomFixture(),budget_cents:10000} as PlanRequest)
  expect(canShop(response)).toBe(true)
  expect(canShop({...response,delivery_cents:500})).toBe(false)
  const line = response.shopping_list![0]
  expect(canShop({...response,shopping_list:[{...line,product_id:'desk_grey'}]})).toBe(false)
  const item = response.plan!.items[0]
  if (item.source !== 'catalogue') throw Error('Expected catalogue desk')
  item.snapshot.purchase_lines = [{...line,price_checked_at:'2026-12-03'},
    {...line,product_id:'extra',price_checked_at:'2026-12-03',unit_price_cents:0}]
  expect(canShop(response)).toBe(false)
  item.snapshot.purchase_lines.pop()
  expect(canShop(response)).toBe(true)
  response.plan!.verification!.context_hash = ''
  expect(canShop(response)).toBe(false)
})

test('tall wardrobe avoids the window on insert, a low desk can use that wall', () => {
  const room = roomFixture()
  room.openings.push({id:'daylight',kind:'window',width_cm:100,offset_cm:0,wall:0,sill_height_cm:90})
  const tall = insertPiece(room,furniturePresets[2])
  const low = insertPiece(room,furniturePresets[1])
  expect(tall.room.owned_items[0].placement?.x_cm).toBe(100)
  expect(tall.room.keep_free_zones).toEqual([])
  expect(low.room.owned_items[0].placement?.x_cm).toBe(0)
  const turned = turnInside(low.room,low.id,1)
  expect(turned.owned_items[0].placement?.y_cm).toBe(0)
  expect(turned.owned_items[0].placement?.rotation).toBe(90)
})

test('wall offsets and both remaining spans are measured clockwise', async () => {
  render(<Studio/>)
  await waitFor(() => expect(button('Furnish room')).toBeEnabled())
  click('Door · 80 cm')
  change(screen.getByLabelText('From right (cm)'), '42')
  expect(screen.getByText('42 cm from the right · 268 cm from the left')).toBeInTheDocument()
  click('Furnish room')
  await waitFor(() => expect(planRoom).toHaveBeenCalled())
  expect(vi.mocked(planRoom).mock.calls[0][0].room.openings![0].offset_cm).toBe(42)
})
