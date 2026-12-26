import { expect, test } from 'vitest'
import { moveItem, wallRect, type RoomDraft } from '../pages/plan/model/room'
import { createRoom } from '../pages/plan/model/sample'
import { conflicts, placementProblem, spaceBands, spaceDescription, spacingHints } from './space'

function piece(x_cm: number, y_cm: number, w_cm = 40, d_cm = 40, label = 'Desk') {
  return { label, id: label.toLowerCase(), w_cm, d_cm, height_cm: 75, mode: 'fixed' as const,
    placement: { x_cm, y_cm, rotation: 0 as const } }
}

function radiator(room: RoomDraft, wall: number, at: number) {
  room.obstacles = [{...wallRect(room,wall,at,80,17),id:'heat',kind:'radiator',height_cm:65}]
}

test('a nearby desk is allowed by the bed, but a radiator on a different side blocks the plan', () => {
  const room = createRoom(false)
  radiator(room,1,0)
  room.openings = [{kind:'window',id:'light',wall:0,offset_cm:142,width_cm:120,sill_height_cm:95}]
  room.owned_items = [piece(271,0,100,205,'Bed'),piece(243,207,140,60)]
  room.owned_item_info = {bed:{category:'bed',access_sides:['front']}}
  expect(spaceDescription(room,'bed')).toContain('no extra floor space')
  expect(spaceDescription(room,'bed')).not.toContain('cm gap')
  expect(spaceDescription(moveItem(room,'bed',263,0),'bed')).toContain('2 cm gap at the front')
  expect(placementProblem(room,'desk')).toMatch(/Bed.*10 cm.*8 cm left/)
  expect(placementProblem(room,'desk',['bed'])).not.toContain('Try moving')
  expect(conflicts(room).map(i=>i.ids)).toEqual([['bed','heat']])
  expect(conflicts(moveItem(room,'bed',263,0))).toEqual([])
  expect(placementProblem(moveItem(room,'bed',264,0))).toContain('1 cm left')
  expect(room.owned_items[0].placement?.x_cm).toBe(271)
})

test.each([[0,205],[90,85],[180,80],[270,265]] as const)(
  'an access-side distance follows a rotated piece at %i degrees without reserving space', (rotation, gap) => {
    const room = createRoom(false)
    const desk = piece(85,80)
    room.owned_items = [{...desk, placement:{...desk.placement, rotation}}]
    room.owned_item_info = {desk:{category:'desk',access_sides:['front']}}
    expect(spaceDescription(room,'desk')).toContain(gap+' cm gap at the front')
    room.owned_item_info.desk.access_sides = ['left']
    expect(spaceDescription(room,'desk')).toContain([85,80,265,205][rotation/90]+' cm gap at the left')
    expect(spaceBands(room)).toEqual([])
  })

test.each([
  [0,110,27,0,-1,'down'],[1,323,110,1,0,'left'],[2,220,258,0,1,'up'],[3,27,175,-1,0,'right'],
] as const)('radiator buffer includes the ends and the front on wall %i', (wall,x,y,dx,dy,direction) => {
  const room = createRoom(false)
  radiator(room,wall,100)
  room.owned_items = [piece(x,y)]
  expect(conflicts(room)).toEqual([])
  const near = moveItem(room,'desk',x+dx*4,y+dy*4)
  expect(placementProblem(near)).toContain('4 cm '+direction)
  expect(spaceDescription(room,'heat')).toContain('10 cm')
  expect(spacingHints(room,30)).toHaveLength(1)
})

test('suggestions do not push a piece into a neighbour, another clearance or through a wall', () => {
  const room = createRoom(false)
  radiator(room,0,0)
  room.owned_items = [piece(0,20),piece(0,60,90,30,'Bench')]
  expect(placementProblem(room)).toContain('90 cm right')
  room.keep_free_zones = [{id:'rug',x_cm:90,y_cm:20,w_cm:10,d_cm:10}]
  expect(placementProblem(room)).not.toContain('Try moving')
  expect(placementProblem(moveItem(room,'desk',-1,20))).toContain('wall')
})

test('a selected reserve can move clear of furniture without moving that furniture', () => {
  const room = createRoom(false)
  room.owned_items = [piece(20,37,187,140,'Bed')]
  room.keep_free_zones = [{id:'floor', label:'Mat', x_cm:85,y_cm:131,w_cm:80,d_cm:50}]
  expect(placementProblem(room,'floor')).toContain('Try moving Mat 46 cm down')
  expect(placementProblem(room,'bed')).toContain('Try moving Bed')
  expect(conflicts(moveItem(room,'floor',85,177))).toEqual([])
})

test('sill height and explicit reserves are independent boundaries', () => {
  const room = createRoom(false)
  room.openings = [{kind:'window',id:'glazing',wall:0,offset_cm:0,width_cm:120,sill_height_cm:75}]
  room.owned_items = [piece(20,0)]
  expect(conflicts(room)).toEqual([])
  expect(spacingHints(room,75)).toEqual([])
  room.keep_free_zones = [{id:'glazing_clearance',label:'Window access',x_cm:0,y_cm:0,w_cm:120,d_cm:12}]
  expect(placementProblem(room)).toMatch(/Window access.*12 cm down/)
  expect(conflicts(moveItem(room,'desk',20,12))).toEqual([])
  room.owned_items[0].height_cm = 76
  expect(spacingHints(room,76)).toHaveLength(1)
  expect(placementProblem(moveItem(room,'desk',20,12))).toMatch(/sill.*48 cm down/)
  expect(conflicts(moveItem(room,'desk',20,60))).toEqual([])
})

test('inward door sweep allows the corner beyond the arc and an outward door frees the floor', () => {
  const room = createRoom(false)
  room.openings = [{kind:'door',id:'door',wall:0,offset_cm:0,width_cm:100,hinge:'start',swing:'inward'}]
  room.owned_items = [piece(60,80)]
  expect(conflicts(room)).toEqual([])
  expect(placementProblem(moveItem(room,'desk',60,79))).toContain('door swing')
  if (room.openings[0].kind === 'door') room.openings[0].swing='outward'
  expect(conflicts(moveItem(room,'desk',0,0))).toEqual([])
})

test.each([
  [0,100,150,80,30],[90,70,100,30,80],[180,100,70,80,30],[270,150,100,30,80],
] as const)('a real drawer opening of 30 cm rotates with the furniture at %i degrees', (rotation,x_cm,y_cm,w_cm,d_cm) => {
  const room = createRoom(false)
  room.owned_items = [{...piece(100,100,80,50,'Chest'),placement:{x_cm:100,y_cm:100,rotation},
    front_clearance_cm:30,back_clearance_cm:0,left_clearance_cm:0,right_clearance_cm:0}]
  expect(spaceBands(room)).toEqual([expect.objectContaining({kind:'operation',x_cm,y_cm,w_cm,d_cm,side:'front'})])
  expect(spaceDescription(room,'chest')).toContain('30 cm front')
  expect(spacingHints(room,95,'chest')).toEqual([])
  room.owned_items.push(piece(x_cm,y_cm,20,20))
  expect(placementProblem(room,'desk')).toMatch(/Desk.*30 cm.*Chest/)
  expect(placementProblem(room,'chest')).toMatch(/Chest.*30 cm/)
  expect(conflicts(moveItem(room,'desk',220,220))).toEqual([])
})

test('a drawer may open onto reserved floor, but cannot open through the wall', () => {
  const room = createRoom(false)
  room.owned_items = [{...piece(0,255,40,40,'Chest'),front_clearance_cm:30,
    back_clearance_cm:0,left_clearance_cm:0,right_clearance_cm:0}]
  room.keep_free_zones = [{id:'reserved',x_cm:0,y_cm:295,w_cm:50,d_cm:30}]
  expect(conflicts(room)).toEqual([])
  room.keep_free_zones=[]
  expect(placementProblem(moveItem(room,'chest',0,256))).toContain('wall')
})

test('distinct pieces, including those with the same label, are identified by their IDs', () => {
  const room = createRoom(false)
  room.owned_items = [piece(20,0),{...piece(55,0), id:'second'}]
  expect(placementProblem(room,'second')).toMatch(/Two pieces.*5 cm right/)
  expect(conflicts(moveItem(room,'second',60,0))).toEqual([])
})
