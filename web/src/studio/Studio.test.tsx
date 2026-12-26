import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterAll, afterEach, beforeAll, beforeEach, expect, test, vi } from 'vitest'
import type { ManualPlanRequest, PlanRequest, StyleRecommendationsResponse } from '../../../schema/ts/roomcraft'
import { recommendFurniture } from '../api/catalogue'
import { catalogue, product, roomFixture, verified as delivered } from '../api/planning.fixtures'
import { furnitureOnly } from '../api/fulfilment'
import { checkPlan, interpretWishes, planRoom } from '../api/planning'
import { addFurniture, furniturePresets } from '../pages/plan/model/furniture'
import { atWall, backToWall, insertPiece, lowerPrice, requiredPick, simpleEdit, turnInside } from './edits'
import { Review } from './Review'
import { Artwork } from './Artwork'
import { canShop } from './shopping'
import Studio from './Studio'
import Pilot from './Pilot'

function verified(request: PlanRequest) {
  const result = delivered(request)
  result.delivery_cents = 0
  result.total_cents = 5000
  result.plan!.verification!.total_cents = result.total_cents
  result.plan!.delivery = {...furnitureOnly, orders: [], product_subtotal_cents: result.total_cents}
  const item = result.plan!.items[0]
  if (item.source === 'catalogue') {
    item.snapshot.delivery_fee_cents = 0
    item.pinned = request.previous?.pinned_item_ids?.includes(item.id)
  }
  return result
}

vi.mock('../api/catalogue', () => ({ loadCatalogue: async () => catalogue, recommendFurniture: vi.fn() }))
vi.mock('../api/planning', () => ({
  planRoom: vi.fn(), checkPlan: vi.fn(), interpretWishes: vi.fn(),
}))

// Native dialog focus and dismissal are also exercised in Chrome.
beforeAll(() => Object.defineProperty(HTMLDialogElement.prototype, 'showModal', {
  configurable: true, value: function (this: HTMLDialogElement) { this.setAttribute('open', '') },
}))
afterAll(() => { Reflect.deleteProperty(HTMLDialogElement.prototype, 'showModal') })
afterEach(() => { cleanup(); vi.restoreAllMocks() })

beforeEach(() => {
  vi.mocked(recommendFurniture).mockReset()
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
  click('Wishes')
  click('Desk')
  click('Furnish room')
  await waitFor(() => expect(button('Review plan and costs')).toBeEnabled())
}

test('the bottom action advances from furnishing to review and redesign stays separate', async () => {
  render(<Studio/>)
  await waitFor(() => expect(button('Furnish room')).toBeEnabled())
  expect(button('Furnish room').closest('.rc-bottom')).toBeInTheDocument()
  expect(screen.queryByRole('button', {name:'Redesign room'})).toBeNull()
  click('Furnish room')
  await waitFor(() => expect(button('Review plan and costs')).toBeEnabled())
  expect(button('Review plan and costs').closest('.rc-bottom')).toBeInTheDocument()
  expect(button('Redesign room').closest('header')).toBeInTheDocument()
  click('Redesign room')
  click('Cancel')
  click('Review plan and costs')
  expect(screen.getByText('Verified measurements')).toBeInTheDocument()
  expect(planRoom).toHaveBeenCalledTimes(1)
})

test('a hidden panel moves Review to the header and opens costs without redesigning', async () => {
  await furnish()
  click('Hide panel')
  expect(screen.queryByRole('button', {name:'Redesign room'})).toBeNull()
  expect(button('Review plan and costs').closest('header')).toBeInTheDocument()
  click('Review plan and costs')
  expect(screen.getByText('Verified measurements')).toBeVisible()
  expect(button('Print or save PDF').closest('.rc-bottom')).toBeInTheDocument()
  expect(screen.queryByRole('button', {name:'Review plan and costs'})).toBeNull()
  click('Hide panel')
  expect(button('Review plan and costs').closest('header')).toBeInTheDocument()
  click('Review plan and costs')
  click('Furniture')
  expect(button('Review plan and costs').closest('.rc-bottom')).toBeInTheDocument()
  expect(button('Redesign room').closest('header')).toBeInTheDocument()
  expect(planRoom).toHaveBeenCalledTimes(1)
  expect(checkPlan).not.toHaveBeenCalled()
})

test('new text needs an explicit Apply wishes before a plan can be reviewed or rechecked', async () => {
  await furnish()
  click('Wishes')
  change(screen.getByLabelText('Additional preferences'), 'Put the desk by the window.')
  expect(screen.queryByRole('button', {name:'Review plan and costs'})).toBeNull()
  expect(button('Apply wishes').closest('.rc-bottom')).toBeInTheDocument()
  expect(screen.getByRole('button', {name:/Est. with delivery/})).toBeDisabled()
  expect(screen.queryByRole('button', {name:'Recheck placement'})).toBeNull()
  expect(interpretWishes).toHaveBeenCalledTimes(1)
  click('Hide panel')
  expect(button('Apply wishes').closest('header')).toBeInTheDocument()
  click('Show panel')
  click('Apply wishes')
  await waitFor(() => expect(button('Review plan and costs')).toBeEnabled())
  expect(vi.mocked(interpretWishes).mock.calls[1][0].wishes).toEqual(['Put the desk by the window.'])
  expect(vi.mocked(planRoom).mock.calls[1][0].profile.must_haves).toEqual(['desk'])
  expect(checkPlan).not.toHaveBeenCalled()
  click('Wishes')
  change(screen.getByLabelText('Maximum spend in euros'), '600')
  expect(screen.queryByRole('button', {name:'Apply wishes'})).toBeNull()
  click('Recheck placement')
  await waitFor(() => expect(button('Review plan and costs')).toBeEnabled())
  expect(interpretWishes).toHaveBeenCalledTimes(2)
  expect(vi.mocked(checkPlan).mock.calls[0][0].request.budget_cents).toBe(60000)
})

test('the first plan has no preset must-haves and accepts a room without a bed', async () => {
  render(<Studio/>)
  await waitFor(() => expect(button('Furnish room')).toBeEnabled())
  click('Wishes')
  expect(button('Bed')).toHaveAttribute('aria-pressed', 'false')
  expect(screen.queryByText(/includes one bed/i)).toBeNull()
  click('Furnish room')
  await waitFor(() => expect(button('Review plan and costs')).toBeEnabled())
  expect(vi.mocked(interpretWishes).mock.calls[0][0].must_have).toEqual([])
  const request = vi.mocked(planRoom).mock.calls[0][0]
  expect(request.profile.must_haves).toEqual(['desk'])
  expect(request.wishes.join(' ')).not.toMatch(/bed|sleep/i)
})

test('an explicit bed selection reaches intake', async () => {
  render(<Studio/>)
  await waitFor(() => expect(button('Furnish room')).toBeEnabled())
  click('Wishes')
  click('Bed')
  click('Furnish room')
  await waitFor(() => expect(interpretWishes).toHaveBeenCalledTimes(1))
  expect(vi.mocked(interpretWishes).mock.calls[0][0].must_have).toEqual(['bed'])
})

test('deselecting a bed leaves only the supplied preferences', async () => {
  render(<Studio/>)
  await waitFor(() => expect(button('Furnish room')).toBeEnabled())
  click('Wishes')
  click('Bed')
  click('Bed')
  change(screen.getByLabelText('Additional preferences'), 'Just a desk.')
  click('Furnish room')
  await waitFor(() => expect(button('Review plan and costs')).toBeEnabled())
  expect(vi.mocked(interpretWishes).mock.calls[0][0].must_have).toEqual([])
  expect(vi.mocked(planRoom).mock.calls[0][0].profile.must_haves).toEqual(['desk'])
})

test('deselecting the only inferred must-have clears it even when the controls started empty', async () => {
  render(<Studio/>)
  await waitFor(() => expect(button('Furnish room')).toBeEnabled())
  change(screen.getByLabelText('Ask RoomCraft'), 'Give me a desk.')
  click('Send request')
  await waitFor(() => expect(button('Review plan and costs')).toBeEnabled())
  click('Wishes')
  expect(button('Desk')).toHaveAttribute('aria-pressed','true')
  click('Desk')
  expect(button('Desk')).toHaveAttribute('aria-pressed','false')
  click('Apply wishes')
  await waitFor(() => expect(interpretWishes).toHaveBeenCalledTimes(2))
  const retry = vi.mocked(interpretWishes).mock.calls[1][0]
  expect(retry.must_have).toEqual([])
  expect(retry.wishes).not.toContain('Give me a desk.')
})

test('a chat-only requirement remains editable in Wishes and survives unrelated preference changes', async () => {
  vi.mocked(interpretWishes).mockResolvedValueOnce({
    profile: {must_haves:['desk','coffee_table']}, reply:'Desk and table', follow_up_question:null,
    catalogue:{categories:['desk','coffee_table'], unsupported_categories:[], disliked_attribute_tags:[]},
    prompt_version:'test',
  })
  await furnish()
  click('Wishes')
  expect(button('Coffee table')).toHaveAttribute('aria-pressed','true')
  expect(screen.queryByRole('button', {name:'Armchair'})).toBeNull()
  click('Coffee table')
  expect(button('Coffee table')).toHaveAttribute('aria-pressed','false')
  click('Coffee table')
  change(screen.getByLabelText('Additional preferences'), 'Black metal accents.')
  click('Apply wishes')
  await waitFor(() => expect(interpretWishes).toHaveBeenCalledTimes(2))
  expect(vi.mocked(interpretWishes).mock.calls[1][0].must_have).toEqual(['desk','coffee_table'])
})

test('the overhead desk shows the chosen worktop even when its legs are black', () => {
  const desk = product('desk', 'white stained oak effect/black', 1000)
  const {container, rerender} = render(<Artwork product={desk}/>)
  const top = () => container.querySelector('rect[width="98"]')?.getAttribute('fill')
  const lightOak = top()
  expect(lightOak).toBeTruthy()
  rerender(<Artwork product={{...desk, colour_label:'white stained oak effect/white'}}/>)
  expect(top()).toBe(lightOak)
  rerender(<Artwork product={{...desk, colour_label:'black'}}/>)
  expect(top()).not.toBe(lightOak)
})

test('diameter-only coffee tables are drawn round without changing the rectangular fit data', () => {
  const table = product('table', 'black', 1000)
  Object.assign(table.facts, {category:'coffee_table', width_cm:90, depth_cm:90})
  const {container, rerender} = render(<Artwork product={{...table, title:'Coffee table - black 90 cm'}}/>)
  expect(container.querySelector('circle')).toBeInTheDocument()
  rerender(<Artwork product={{...table, title:'Coffee table - black 90 × 90 cm'}}/>)
  expect(container.querySelector('circle')).toBeNull()
  expect(table.facts).toMatchObject({width_cm:90, depth_cm:90})
})

test('positions use the verified pose for new and movable owned pieces and require every placement', () => {
  const room = roomFixture()
  room.owned_items.push({id:'mine', label:'Oak shelf', w_cm:80, d_cm:30, height_cm:120, mode:'place_anywhere'})
  const response = verified({room,budget_cents:75000} as PlanRequest)
  const plan = response.plan!
  expect(canShop(response)).toBe(false)
  plan.items.push({id:'shelf-ref', source:'owned', owned_item_id:'mine'})
  expect(canShop(response)).toBe(false)
  plan.placements!.push({item:'shelf-ref',x_cm:360,y_cm:100,rotation:90})
  expect(canShop(response)).toBe(true)
  render(<Review response={response} estimate={null}/>)
  fireEvent.click(screen.getByText('Furniture positions (2)'))
  expect(screen.getByText('Oak shelf').closest('p')).toHaveTextContent('Already owned')
  expect(screen.getByText('80 × 30 × 120 cm (W × D × H)')).toBeVisible()
  expect(screen.getByText('360 cm from left · 100 cm from top')).toBeVisible()
  expect(screen.getByText('Front faces left wall · 30 × 80 cm on plan')).toBeVisible()
  expect(screen.getByText('20 cm from left · 20 cm from top')).toBeVisible()
  expect(screen.getByText('Front faces bottom wall')).toBeVisible()
  plan.placements!.push(plan.placements![0])
  expect(canShop(response)).toBe(false)
})

test('Browse finds a wall for storage when the top wall is interrupted, and uses daylight for desks', () => {
  const room = roomFixture()
  room.openings.push({id:'light',kind:'window',width_cm:200,offset_cm:0,wall:0,sill_height_cm:90})
  const desk = product('desk','oak',10000)
  expect(backToWall(room,desk)).toMatchObject({rotation:0,x_cm:70,y_cm:0})
  const cabinet = product('wardrobe','white',9000)
  Object.assign(cabinet.facts,{category:'wardrobe',width_cm:120,depth_cm:58,height_cm:202})
  expect(backToWall(room,cabinet,undefined,[0])).toBeUndefined()
  expect(backToWall(room,cabinet,undefined,[1])).toMatchObject({rotation:90,x_cm:332})
  expect(backToWall(room,cabinet,undefined,[2])).toMatchObject({rotation:180,y_cm:267})
  expect(backToWall(room,cabinet,undefined,[3])).toMatchObject({rotation:270,x_cm:0})
})

test('wall edit and undo recheck exact poses without another language call', async () => {
  await furnish()
  change(screen.getByLabelText('Ask RoomCraft'), 'Move the desk to the left side of the room.')
  click('Send request')
  await waitFor(() => expect(checkPlan).toHaveBeenCalledTimes(1))
  expect(vi.mocked(checkPlan).mock.calls[0][0].candidate.placements?.[0].x_cm).toBe(0)
  await waitFor(() => expect(button('Review plan and costs')).toBeEnabled())
  click('Undo')
  await waitFor(() => expect(checkPlan).toHaveBeenCalledTimes(2))
  expect(vi.mocked(checkPlan).mock.calls[1][0].candidate.placements?.[0].x_cm).toBe(20)
  expect(planRoom).toHaveBeenCalledTimes(1)
  expect(interpretWishes).toHaveBeenCalledTimes(1)
  click('Review plan and costs')
  expect(screen.getByRole('link', {name:/desk_white/})).toHaveAttribute('href','https://example.test/desk_white')
  click('Room')
  change(screen.getByLabelText('width'), '310')
  expect(button('Review plan and costs')).toBeDisabled()
  expect(button('Redesign room')).toBeDisabled()
  click('Apply size')
  expect(button('Recheck placement').closest('.rc-bottom')).toBeInTheDocument()
  expect(button('Redesign room')).toBeEnabled()
})

test('fixed owned shelf uses the catalogue category and keyboard centimetres', async () => {
  render(<Studio/>)
  await waitFor(() => expect(button('Furnish room')).toBeEnabled())
  click('Shelf')
  fireEvent.keyDown(button('Shelf'), {key:'ArrowDown',shiftKey:true})
  expect(screen.getByLabelText('From top wall (cm)')).toHaveValue(10)
  click('Remove Shelf')
  expect(screen.getByRole('dialog')).toHaveTextContent('Remove Shelf?')
  click('Cancel')
  change(screen.getByLabelText('Name'), 'Bed')
  fireEvent.click(screen.getByRole('radio', {name:'right'}))
  click('Furnish room')
  await waitFor(() => expect(planRoom).toHaveBeenCalled())
  const request = vi.mocked(planRoom).mock.calls[0][0]
  const shelf = request.room.owned_items![0]
  expect(shelf.label).toBe('Bed')
  expect(request.owned_items?.[shelf.id]).toMatchObject({category:'shelf', access_sides:['right']})
  expect(shelf.mode).toBe('fixed')
  expect(shelf.placement?.y_cm).toBe(10)
})

test('pins and compound instructions cannot be silently overridden by a shortcut', () => {
  const {room,id} = addFurniture(roomFixture(),furniturePresets[0])
  expect(atWall(room,id,'right',[id])).toBeNull()
  expect(simpleEdit('Move the bed left and change the desk')).toBeNull()
  expect(simpleEdit('Move my bed left by 5 cm')).toBeNull()
  expect(simpleEdit('Please move the bed left!')).toEqual({category:'bed',action:'left'})
  expect(simpleEdit('Could you add another desk?', catalogue.products)).toEqual({action:'add',category:'desk'})
  expect(simpleEdit('Remove the desk.', catalogue.products)).toEqual({action:'remove',category:'desk'})
  for (const phrase of ['add my desk', 'add a smaller desk', 'add a desk by the door', 'do not add a desk',
    'add a desk and a chair', 'remove the desk by the door', 'remove the desk unless it fits']) {
    expect(simpleEdit(phrase, catalogue.products)).toBeNull()
  }
})

test('only an explicitly retained purchase outside actual must-haves can be withdrawn after planning', () => {
  expect(requiredPick(true,'floor_lamp',['bed','desk'])).toBe(false)
  expect(requiredPick(true,'floor_lamp',['lighting'])).toBe(true)
  expect(requiredPick(true,'shelf',['shelving'])).toBe(true)
  expect(requiredPick(true,'desk',['desk'])).toBe(true)
  expect(requiredPick(true,'desk',undefined)).toBe(true)
  expect(requiredPick(undefined,'desk',[])).toBe(true)
})

test('a chat removal cannot silently remove a required item even when a pin change is requested', async () => {
  await furnish()
  change(screen.getByLabelText('Ask RoomCraft'), 'Unpin my desk and remove the desk.')
  click('Send request')
  expect(screen.getByRole('status')).toHaveTextContent('required')
  expect(checkPlan).not.toHaveBeenCalled()
  expect(button('Review plan and costs')).toBeEnabled()
})

test('a pin and an addition check both changes together without replanning the room', async () => {
  await furnish()
  const [white,grey] = catalogue.products
  vi.mocked(recommendFurniture).mockImplementationOnce(async query => ({
    products: [grey], ranking: {...furnitureOnly, catalogue_snapshot: catalogue.catalogue_snapshot,
      preference_revision: query.preference_revision, hits: [{facts:grey.facts, compatible_variant_product_ids: grey.compatible_variant_product_ids}]},
  } as StyleRecommendationsResponse))
  const command = 'Pin my desk and add another desk.'
  change(screen.getByLabelText('Ask RoomCraft'), command)
  click('Send request')
  await waitFor(() => expect(checkPlan).toHaveBeenCalledTimes(1))
  const {request,candidate} = vi.mocked(checkPlan).mock.calls[0][0]
  expect(request.previous?.pinned_item_ids).toEqual(['catalogue_desk'])
  expect(candidate.items).toMatchObject([
    {product_id:white.facts.product_id, pinned:true}, {product_id:grey.facts.product_id, pinned:false},
  ])
  expect(candidate.placements?.[0]).toEqual(request.previous!.plan.placements![0])
  expect(candidate.placements).toHaveLength(2)
  expect(planRoom).toHaveBeenCalledTimes(1)
  expect(interpretWishes).toHaveBeenCalledTimes(1)
  // The fake check only returns the original desk. Neither edit may be committed.
  await waitFor(() => expect(screen.getByRole('status')).toHaveTextContent('did not match'))
  expect(button('Synthetic desk_white')).not.toHaveAttribute('data-pinned')
  expect(screen.queryByRole('button',{name:'Synthetic desk_grey'})).toBeNull()
  expect(screen.getByLabelText('Ask RoomCraft')).toHaveValue(command)
  expect(button('Recheck placement')).toBeEnabled()
})

test('a failed search never changes a verified plan or its pins', async () => {
  await furnish()
  vi.mocked(recommendFurniture).mockRejectedValueOnce(new Error('offline'))
  change(screen.getByLabelText('Ask RoomCraft'), 'Pin my desk and add a desk')
  click('Send request')
  await waitFor(() => expect(screen.getByRole('status')).toHaveTextContent('unavailable'))
  expect(button('Review plan and costs')).toBeEnabled()
  expect(button('Synthetic desk_white')).not.toHaveAttribute('data-pinned')
  expect(checkPlan).not.toHaveBeenCalled()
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
  expect(canShop(delivered({room:roomFixture(),budget_cents:10000} as PlanRequest))).toBe(false)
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

test('invalid room size, slope and budget stay in the app with field feedback', async () => {
  render(<Studio/>)
  await waitFor(() => expect(button('Furnish room')).toBeEnabled())
  const width = screen.getByLabelText('width')
  expect(width.closest('form')).toHaveAttribute('novalidate')
  change(width, '3001')
  click('Apply size')
  expect(screen.getByRole('alert')).toHaveTextContent('Width must be a whole number from 1 to 3000 cm.')
  expect(width).toHaveFocus()
  click('Cancel size changes')
  expect(screen.queryByRole('alert')).toBeNull()
  fireEvent.click(screen.getByText('Sloped ceilings'))
  const low = screen.getByLabelText('Height at wall (cm)')
  expect(low.closest('form')).toHaveAttribute('novalidate')
  change(low,'250')
  click('Apply slope')
  expect(screen.getByRole('alert')).toHaveTextContent('Height at wall must be a whole number from 1 to 249 cm.')
  change(low,'165')
  expect(screen.queryByRole('alert')).toBeNull()
  click('Apply slope')
  // Remounting the size form scrolls Chrome's fieldset back to the top.
  expect(screen.getByLabelText('width')).toBe(width)
  expect(screen.getByLabelText('Height at wall (cm)')).toHaveValue(165)
  click('Remove slope on top wall')
  expect(screen.getByLabelText('width')).toBe(width)
  click('Wishes')
  change(screen.getByLabelText('Maximum spend in euros'),'0')
  expect(screen.getByRole('alert')).toHaveTextContent('Enter a whole amount')
  expect(button('Furnish room')).toBeDisabled()
  expect(planRoom).not.toHaveBeenCalled()
})

test('wall offsets and both remaining spans are measured clockwise', async () => {
  render(<Studio/>)
  await waitFor(() => expect(button('Furnish room')).toBeEnabled())
  click('Door')
  change(screen.getByLabelText('From right (cm)'), '42')
  expect(screen.getByText('42 cm from the right · 268 cm from the left')).toBeInTheDocument()
  click('Furnish room')
  await waitFor(() => expect(planRoom).toHaveBeenCalled())
  expect(vi.mocked(planRoom).mock.calls[0][0].room.openings?.find(o => o.kind === 'door')?.offset_cm).toBe(42)
})

test('chat alone can confirm measured settings without mistaking a mattress or an item price for the room', async () => {
  render(<Studio/>)
  await waitFor(() => expect(button('Furnish room')).toBeEnabled())
  const message = 'A 4 x 3.4 m bedroom with a 140 × 200 cm bed and a desk under €90. Total budget €700.'
  change(screen.getByLabelText('Ask RoomCraft'), message)
  click('Send request')
  expect(screen.getByRole('dialog')).toHaveTextContent('400 × 340 cm')
  click('Cancel')
  expect(screen.getByLabelText('width')).toHaveValue(390)
  expect(planRoom).not.toHaveBeenCalled()
  expect(interpretWishes).not.toHaveBeenCalled()
  click('Send request')
  click('Use and furnish')
  await waitFor(() => expect(button('Review plan and costs')).toBeEnabled())
  const request = vi.mocked(planRoom).mock.calls[0][0]
  expect(request.wishes).toContain(message)
  expect(request.room.outline[2]).toMatchObject({ x_cm: 400, y_cm: 340 })
  expect(request.budget_cents).toBe(70000)
  expect(request.room.openings?.some(o => o.kind === 'door')).toBe(false)
  expect(planRoom).toHaveBeenCalledTimes(1)
})

test('the cover palette follows the room, including a return trip through the brand', async () => {
  render(<Pilot/>)
  function palette(name: string) {
    fireEvent.click(screen.getByLabelText('Appearance and options'))
    click(name)
  }
  palette('Harbour')
  click('Create my room')
  await waitFor(() => expect(button('Furnish room')).toBeEnabled())
  expect(document.querySelector('.rc-studio')).toHaveClass('rc-cool')
  click('Hide panel')
  expect(screen.queryByRole('button', { name: 'Wishes' })).toBeNull()
  click('Show panel')
  change(screen.getByLabelText('width'), '444')
  click('Apply size')
  fireEvent.click(screen.getByTitle('Return to the welcome screen'))
  expect(document.querySelector('.rc-cover')).toHaveClass('rc-cool')
  fireEvent.click(document.querySelector('.rc-cover summary')!)
  click('Classic')
  click('Continue my room')
  expect(screen.getByLabelText('width')).toHaveValue(444)
  expect(document.querySelector('.rc-studio')).not.toHaveClass('rc-cool')
})

test('typing keeps the same scroll anchor, input and focus below Style match', async () => {
  render(<Studio/>)
  await waitFor(() => expect(button('Furnish room')).toBeEnabled())
  click('Wishes')
  const disclosure = button('Style match')
  const field = screen.getByLabelText('Additional preferences')
  const panel = field.closest('.rc-body')!
  panel.scrollTop = 183
  field.focus()
  for (const text of ['A','A desk','A desk by the window']) {
    change(field, text)
    expect(button('Style match')).toBe(disclosure)
    expect(field).toHaveFocus()
    expect(panel.scrollTop).toBe(183)
  }
  expect(interpretWishes).not.toHaveBeenCalled()
})

test('Style match is a disclosure. Done keeps the vote for the selected finish', async () => {
  render(<Studio/>)
  await waitFor(() => expect(button('Furnish room')).toBeEnabled())
  click('Wishes')
  expect(button('Style match')).toHaveAttribute('aria-expanded', 'false')
  click('Style match')
  expect(button('Style match')).toHaveAttribute('aria-expanded', 'true')
  fireEvent.click(screen.getByRole('button', { name: /^Grey/ }))
  click('Like')
  click('Done picking')
  expect(button('Style match')).toHaveFocus()
  expect(button('Style match')).toHaveAttribute('aria-expanded', 'false')
  expect(button('Style match')).toHaveTextContent('1 liked · 0 passed')
  await waitFor(() => expect(button('Furnish room')).toBeEnabled())
  click('Furnish room')
  await waitFor(() => expect(planRoom).toHaveBeenCalledTimes(1))
  expect(vi.mocked(planRoom).mock.calls[0][0].feedback).toEqual([
    { product_id: 'desk_grey', variant_id: 'sku-desk_grey', vote: 'like' },
  ])
})

test('browse preserves filters, variants are previewed, and a swap waits for confirmation', async () => {
  await furnish()
  click('Browse furniture')
  const search = screen.getByRole('searchbox')
  change(search, 'grÉy')
  fireEvent.click(screen.getByText('Type · All furniture'))
  click('Desk')
  fireEvent.click(screen.getByRole('button', { name: /Synthetic desk_grey/ }))
  expect(button('Add to room')).toBeEnabled()
  expect(button('Add to room').closest('.rc-bottom')).toBeInTheDocument()
  expect(screen.getByText('Preview total')).toBeInTheDocument()
  expect(screen.queryByRole('button', {name:'Review plan and costs'})).toBeNull()
  click('Back to catalogue')
  expect(screen.getByRole('searchbox')).toHaveValue('grÉy')
  expect(screen.getByText('Type · Desk')).toBeInTheDocument()
  fireEvent.click(screen.getByRole('navigation').querySelector('[aria-pressed=true]')!)
  fireEvent.keyDown(button('Synthetic desk_white'), { key: 'Enter' })
  click('Swap')
  fireEvent.click(screen.getByRole('button', {name: /Synthetic desk_grey/}))
  expect(screen.getByText('In your room')).toBeInTheDocument()
  expect(button('Swap and check fit').closest('.rc-bottom')).toBeInTheDocument()
  expect(screen.getByRole('status')).toHaveTextContent('Preview only')
  click('Hide panel')
  expect(button('Review plan and costs').closest('header')).toBeInTheDocument()
  click('Show panel')
  expect(checkPlan).not.toHaveBeenCalled()
  click('Keep current piece')
  expect(button('Review plan and costs')).toBeEnabled()
  fireEvent.click(screen.getByRole('button', {name: /^Grey/}))
  // Selecting the finish already in the room exits the comparison, just like Keep.
  fireEvent.click(screen.getByRole('button', {name: /^White/}))
  expect(screen.queryByText('Your choice')).toBeNull()
  expect(checkPlan).not.toHaveBeenCalled()
  expect(button('Review plan and costs')).toBeEnabled()
  fireEvent.click(screen.getByRole('button', {name: /^Grey/}))
  click('Swap and check fit')
  await waitFor(() => expect(checkPlan).toHaveBeenCalledTimes(1))
  expect(vi.mocked(checkPlan).mock.calls[0][0].candidate.items[0]).toMatchObject({ product_id: 'desk_grey' })
  // The fake server returns the previous white SKU. Do not release that mismatched response.
  await waitFor(() => expect(screen.getByRole('status')).toHaveTextContent('did not match'))
  expect(screen.queryByRole('button', {name:'Review plan and costs'})).toBeNull()
  expect(button('Swap and check fit')).toBeEnabled()
  click('Keep current piece')
  expect(button('Recheck placement')).toBeEnabled()
})

test('redesign confirms the whole room, keeps pins and starts a fresh search when unpinned', async () => {
  await furnish()
  click('Redesign room')
  click('Cancel')
  expect(planRoom).toHaveBeenCalledTimes(1)
  fireEvent.keyDown(button('Synthetic desk_white'), { key: 'Enter' })
  click('Pin in place')
  await waitFor(() => expect(button('Review plan and costs')).toBeEnabled())
  click('Redesign room')
  click('Create new layout')
  await waitFor(() => expect(planRoom).toHaveBeenCalledTimes(2))
  expect(vi.mocked(planRoom).mock.calls[1][0].previous?.pinned_item_ids).toEqual(['catalogue_desk'])
  fireEvent.keyDown(button('Synthetic desk_white'), { key: 'Enter' })
  click('Unpin')
  await waitFor(() => expect(button('Review plan and costs')).toBeEnabled())
  click('Redesign room')
  click('Create new layout')
  await waitFor(() => expect(planRoom).toHaveBeenCalledTimes(3))
  const request = vi.mocked(planRoom).mock.calls[2][0]
  expect(request.previous).toBeUndefined()
  expect(request.retained_product_ids).toBeUndefined()
  expect(request.profile.must_haves).toEqual(['desk'])
  expect(request.budget_cents).toBe(75000)
})

test('a timed-out chat proposal leaves the previous checked room available for review', async () => {
  await furnish()
  vi.mocked(planRoom).mockResolvedValueOnce({ status:'agent_incomplete', reason:'time_limit' })
  change(screen.getByLabelText('Ask RoomCraft'), 'Give my room a warmer feel')
  click('Send request')
  await waitFor(() => expect(screen.getByRole('status')).toHaveTextContent(/ran out of time.*hasn’t changed/))
  expect(screen.getByLabelText('Ask RoomCraft')).toHaveValue('Give my room a warmer feel')
  click('Review plan and costs')
  expect(screen.getByText('Verified measurements')).toBeInTheDocument()
  expect(checkPlan).not.toHaveBeenCalled()
})

test('a redesign timeout offers a fresh check of the unchanged layout before showing prices', async () => {
  await furnish()
  vi.mocked(planRoom).mockResolvedValueOnce({ status:'agent_incomplete', reason:'time_limit' })
  click('Redesign room')
  click('Create new layout')
  expect(await screen.findByText(/Redesign timed out.*Recheck placement/)).toBeVisible()
  expect(screen.queryByRole('button', {name:'Review plan and costs'})).toBeNull()
  expect(screen.getByRole('button', {name:/Est. with delivery/})).toBeDisabled()
  click('Recheck placement')
  await waitFor(() => expect(button('Review plan and costs')).toBeEnabled())
  expect(checkPlan).toHaveBeenCalledOnce()
  expect(planRoom).toHaveBeenCalledTimes(2)
})

test('changing dimensions can be cancelled and never revives a stale verified review', async () => {
  await furnish()
  click('Room')
  change(screen.getByLabelText('width'), '410')
  click('Room')
  expect(button('Review plan and costs')).toBeDisabled()
  expect(button('Redesign room')).toBeDisabled()
  click('Cancel size changes')
  expect(screen.getByLabelText('width')).toHaveValue(390)
  expect(button('Review plan and costs')).toBeEnabled()
})

test('camera, measurements and print controls leave verification intact', async () => {
  await furnish()
  click('Grid')
  click('Dimensions')
  expect(button('Grid')).toHaveAttribute('aria-pressed', 'false')
  expect(button('Dimensions')).toHaveAttribute('aria-pressed', 'false')
  click('Zoom in')
  expect(button('Fit room')).toHaveTextContent('120%')
  click('Fit room')
  expect(button('Fit room')).toHaveTextContent('100%')
  click('Review plan and costs')
  fireEvent.click(screen.getByText('Verified measurements'))
  expect(screen.getByText(/390 × 325 cm · 250 cm high/)).toBeInTheDocument()
  const print = vi.spyOn(window, 'print').mockImplementation(() => {})
  click('Print or save PDF')
  expect(print).toHaveBeenCalledOnce()
  const sheet = document.querySelector<HTMLElement>('.rc-sheet')!
  const size = sheet.style.cssText
  fireEvent(window, new Event('beforeprint'))
  expect(sheet.style.width).toBe('610px')
  expect(sheet.style.height).toBe('340px')
  fireEvent(window, new Event('afterprint'))
  expect(sheet.style.cssText).toBe(size)
  expect(checkPlan).not.toHaveBeenCalled()
})

test('unpinning is explicit before changes to the measured room', async () => {
  await furnish()
  fireEvent.keyDown(button('Synthetic desk_white'), {key:'Enter'})
  expect(button('Remove')).toBeDisabled()
  click('Pin in place')
  await waitFor(() => expect(button('Review plan and costs')).toBeEnabled())
  click('Room')
  expect(screen.getByText('Pinned furniture')).toBeInTheDocument()
  expect(screen.queryByLabelText('width')).toBeNull()
  click('Wishes')
  expect(button('Desk')).toHaveAttribute('aria-pressed','true')
  click('Chair')
  expect(button('Desk')).toHaveAttribute('aria-pressed','true')
  expect(button('Chair')).toHaveAttribute('aria-pressed','true')
  expect(button('Apply wishes')).toBeEnabled()
})

test('a newly added owned piece uses free space away from purchases without copying them into the room', async () => {
  await furnish()
  click('Room')
  click('Shelf')
  // The desk covers the left corner. A tall shelf also needs to clear the window.
  expect(screen.getByLabelText('From left wall (cm)')).toHaveValue(188)
  click('Redesign room')
  click('Create new layout')
  await waitFor(() => expect(planRoom).toHaveBeenCalledTimes(2))
  const owned = vi.mocked(planRoom).mock.calls[1][0].room.owned_items
  expect(owned).toHaveLength(1)
  expect(owned?.[0].label).toBe('Shelf')
})

test('removing owned furniture by undo or starting a new room both ask for confirmation', async () => {
  render(<Studio/>)
  await waitFor(() => expect(button('Furnish room')).toBeEnabled())
  click('Shelf')
  click('Undo')
  expect(screen.getByRole('dialog')).toHaveTextContent('Undo adding')
  click('Cancel')
  expect(button('Remove Shelf')).toBeInTheDocument()
  click('New room')
  click('Cancel')
  expect(button('Remove Shelf')).toBeInTheDocument()
  click('New room')
  click('Start new room')
  expect(screen.queryByText('Remove Shelf')).toBeNull()
  expect(screen.queryByText(/entrance/i)).toBeNull()
  await waitFor(() => expect(button('Furnish room')).toBeEnabled())
  click('Wishes')
  click('Desk')
  click('Furnish room')
  await waitFor(() => expect(button('Review plan and costs')).toBeEnabled())
  expect(vi.mocked(planRoom).mock.calls[0][0].room.openings).toEqual([])
  click('Review plan and costs')
  expect(screen.queryByText('Verified measurements')).toBeNull()
  expect(screen.getByText(/390 × 325 cm · 250 cm high/)).toBeInTheDocument()
})

test('wall edits save once, reject invalid lengths and undo without changing catalogue sizes', async () => {
  render(<Studio/>)
  await waitFor(() => expect(button('Furnish room')).toBeEnabled())
  click('Edit Right wall length')
  const field = screen.getByLabelText('Right wall length (cm)')
  change(field,'0')
  click('Apply length')
  expect(screen.getByRole('alert')).toHaveTextContent('whole centimetres')
  change(field,'420')
  expect(screen.getByLabelText('depth')).toHaveValue(325)
  click('Apply length')
  expect(screen.getByLabelText('depth')).toHaveValue(420)
  click('Undo')
  expect(screen.getByLabelText('depth')).toHaveValue(325)
  expect(button('Undo')).toBeDisabled()
  click('Edit Left wall length')
  change(screen.getByLabelText('Left wall length (cm)'), '1000')
  click('Cancel')
  expect(screen.getByLabelText('depth')).toHaveValue(325)
})

test('moving an outside door around the room keeps the same drawing scale and origin', async () => {
  render(<Studio/>)
  await waitFor(() => expect(button('Furnish room')).toBeEnabled())
  click('Door')
  fireEvent.click(screen.getByRole('radio',{name:'Out of room'}))
  const view = () => document.querySelector('.rc-floor')!.getAttribute('viewBox')
  const initial = view()
  expect(initial).toBeTruthy()
  for (const wall of ['Left','Top','Right','Bottom']) {
    fireEvent.click(screen.getAllByRole('radio',{name:wall})[0])
    expect(view()).toBe(initial)
  }
})

test('keyboard moves stop at the room edge without adding a no-op to Undo', async () => {
  render(<Studio/>)
  await waitFor(() => expect(button('Furnish room')).toBeEnabled())
  click('Desk')
  fireEvent.keyDown(button('Desk'),{key:'ArrowDown'})
  fireEvent.keyDown(button('Desk'),{key:'ArrowUp',shiftKey:true})
  fireEvent.keyDown(button('Desk'),{key:'ArrowUp'})
  expect(screen.getByLabelText('From top wall (cm)')).toHaveValue(0)
  click('Undo')
  expect(document.querySelector('.rc-floor [aria-label="Desk"]')).toBeInTheDocument()
  fireEvent.keyDown(screen.getAllByRole('button',{name:'Desk'})[0],{key:'Enter'})
  expect(screen.getByLabelText('From top wall (cm)')).toHaveValue(1)
})

test('Backspace and Delete respect focus, ownership, required products and pins', async () => {
  render(<Studio/>)
  await waitFor(() => expect(button('Furnish room')).toBeEnabled())
  click('Custom piece')
  fireEvent.keyDown(screen.getByLabelText('Name'), {key:'Backspace'})
  expect(screen.queryByRole('dialog')).toBeNull()
  click('Oval')
  expect(document.querySelector('.rc-floor ellipse')).toBeInTheDocument()
  fireEvent.keyDown(button('Custom piece'), {key:'Delete'})
  click('Cancel')
  fireEvent.keyDown(button('Custom piece'), {key:'Backspace'})
  click('Remove from room')
  expect(document.querySelector('.rc-floor ellipse')).toBeNull()
  click('Radiator')
  fireEvent.keyDown(button('Radiator'), {key:'Delete'})
  expect(document.querySelectorAll('.rc-floor [data-id]')).toHaveLength(1)
  click('Furnish room')
  await waitFor(() => expect(button('Review plan and costs')).toBeEnabled())
  const desk = button('Synthetic desk_white')
  fireEvent.keyDown(desk, {key:'Enter'})
  expect(document.querySelectorAll('.rc-floor [data-handle]')).toHaveLength(0)
  fireEvent.keyDown(desk, {key:'Delete'})
  expect(checkPlan).not.toHaveBeenCalled()
  click('Pin in place')
  await waitFor(() => expect(button('Review plan and costs')).toBeEnabled())
  expect(button('Edit Top wall length')).toBeDisabled()
  fireEvent.keyDown(button('Synthetic desk_white'), {key:'Backspace'})
  expect(checkPlan).toHaveBeenCalledTimes(1)
  expect(screen.getByText('Unpin this piece before removing it.')).toBeVisible()
})

test('optional reference photos stay local across editing and disappear on reset', async () => {
  const revoke = vi.fn()
  let key = 0
  vi.stubGlobal('URL', class extends URL {
    static createObjectURL() { return 'blob:studio-photo-' + key++ }
    static revokeObjectURL = revoke
  })
  const fetchCalls = vi.spyOn(globalThis, 'fetch')
  try {
    render(<Studio/>)
    await waitFor(() => expect(button('Furnish room')).toBeEnabled())
    click('Room photos')
    const file = (name:string) => new File(['data'],name,{type:'image/webp',lastModified:1})
    const files = [file('private-bedroom.webp'),file('private-view.webp')]
    fireEvent.change(screen.getByLabelText('Choose room photos'),{target:{files}})
    fireEvent.keyDown(screen.getByRole('dialog'),{key:'ArrowRight'})
    expect(button('View room photo 2')).toHaveAttribute('aria-pressed','true')
    click('Zoom photo in')
    expect(button('Fit photo')).toHaveTextContent('150%')
    click('Previous room photo')
    expect(button('Fit photo')).toHaveTextContent('100%')
    click('Show beside plan')
    click('Enlarge room photo')
    expect(button('Shrink room photo')).toHaveAttribute('aria-expanded','true')
    click('Wishes')
    expect(button('Enlarge room photo')).toHaveAttribute('aria-expanded','false')
    click('Desk')
    click('Furnish room')
    await waitFor(() => expect(button('Review plan and costs')).toBeEnabled())
    expect(fetchCalls).not.toHaveBeenCalled()
    const serialized = JSON.stringify([vi.mocked(interpretWishes).mock.calls,vi.mocked(planRoom).mock.calls])
    expect(serialized).not.toMatch(/private-|blob:|photo|\.webp/)
    click('Next room photo')
    click('Hide photo')
    expect(button('Review plan and costs')).toBeEnabled()
    click('Room photos')
    fireEvent.error(screen.getByRole('img',{name:'Room photo 2'}))
    expect(button('Show beside plan')).toBeDisabled()
    expect(screen.getByRole('alert')).toHaveTextContent('could not be opened')
    click('Remove photo')
    expect(screen.queryByRole('alert')).toBeNull()
    click('Show beside plan')
    click('New room')
    click('Cancel')
    expect(button('Enlarge room photo')).toBeInTheDocument()
    click('New room')
    click('Start new room')
    click('Room photos')
    expect(button('Choose photos')).toBeEnabled()
    expect(screen.queryByRole('button',{name:'View room photo 1'})).toBeNull()
    expect(revoke).toHaveBeenCalledTimes(key)
  } finally { vi.unstubAllGlobals() }
})
