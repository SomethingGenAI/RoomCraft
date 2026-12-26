import { expect, test } from 'vitest'
import { shiftedPieces } from '../pages/furnish/cataloguePreview'
import { addRoomElement, removeRoomElement } from '../pages/plan/model/elements'
import { customPiece, furniturePresets } from '../pages/plan/model/furniture'
import { pieceDetails } from '../pages/plan/model/pieces'
import { editableRects, freePosition, resizeRoom, roomSize, rotateItem, wallRect } from '../pages/plan/model/room'
import { createRoom } from '../pages/plan/model/sample'
import { addToRoom, handles, resizeFrom } from './roomEditing'

test('drop previews do not mutate saved measurements or turn purchases into possessions', () => {
  const room = createRoom(false)
  const scene = addToRoom(room,room,furniturePresets[0]).room
  const {room:draft, id} = addToRoom(room,scene,customPiece,{x:389,y:320})
  expect(room.owned_items).toEqual([])
  expect(draft.owned_items).toHaveLength(1)
  expect(draft.owned_items[0].placement).toMatchObject({x_cm:330,y_cm:265})
  expect(draft.owned_item_info?.[id]?.category).toBe('custom_piece')
  expect(draft.piece_shapes?.[id]).toBe('rectangle')
  const removed = removeRoomElement(draft,id)
  expect(removed.piece_shapes).toEqual({})
  expect(removed.owned_item_info).toEqual({})
  expect(draft.owned_items).toHaveLength(1)
})

test.each([0,1,2,3])('window and radiator ends stay wall-relative on wall %i', wall => {
  const base = createRoom(false)
  const start = wallRect(base,wall,140,0,0)
  const direction = [[1,0],[0,1],[-1,0],[0,-1]][wall]
  const inward = [-direction[1],direction[0]]
  for (const kind of ['window','door','radiator'] as const) {
    const {room,id} = addRoomElement(base,kind,{x:start.x_cm,y:start.y_cm})
    const [a,b,depth] = handles(room,id)
    const wider = resizeFrom(room,b,direction[0]*15,direction[1]*15)
    expect(pieceDetails(wider,{kind,id})).toMatchObject({wall,width:95,offset:100})
    const shorter = resizeFrom(room,a,direction[0]*25,direction[1]*25)
    expect(pieceDetails(shorter,{kind,id})).toMatchObject({wall,width:55,offset:125})
    if (kind === 'window') {
      expect(shorter.keep_free_zones[0]).toMatchObject({...wallRect(room,wall,125,55,10),id:id+'_clearance'})
    }
    if (kind === 'radiator') {
      const deeper = resizeFrom(room,depth,inward[0]*12,inward[1]*12)
      expect(pieceDetails(deeper,{kind,id})).toMatchObject({wall,width:80,depth:29,offset:100})
    }
  }
})

test('dragging a rotated corner preserves its opposite corner and the local frame', () => {
  const room = createRoom(false)
  const added = addToRoom(room,room,furniturePresets[1],{x:210,y:150})
  const turned = rotateItem(added.room,added.id,1)
  const after = resizeFrom(turned,handles(turned,added.id)[0],10,15)
  expect(after.owned_items[0]).toMatchObject({w_cm:95,d_cm:45,placement:{rotation:90}})
  const [before] = editableRects(turned), [rect] = editableRects(after)
  expect(rect.x_cm+rect.w_cm).toBe(before.x_cm+before.w_cm)
  expect(rect.y_cm+rect.d_cm).toBe(before.y_cm+before.d_cm)
})

test('moving successive walls keeps owned and purchased pieces still relative to one another', () => {
  const original = createRoom(true)
  const desk = {id:'new',product_id:'desk',placement:{x_cm:90, y_cm:160, rotation:90 as const}}
  const left = resizeFrom(original,handles(original)[3],-30,0)
  const moved = shiftedPieces(original,left,[desk])!
  const top = resizeFrom(left,handles(left)[0],0,-20)
  const [next] = shiftedPieces(left, top, moved)!
  expect(roomSize(top)).toEqual([370,520])
  expect(top.owned_items[0].placement).toMatchObject({x_cm:226,y_cm:311})
  expect(next.placement).toEqual({x_cm:120,y_cm:180,rotation:90})
  expect(desk.placement).toMatchObject({x_cm:90,y_cm:160})
  const right = resizeFrom(top,handles(top)[1],15,0)
  const bottom = resizeFrom(right,handles(right)[2],0,15)
  expect(shiftedPieces(top,bottom,[next])).toBeUndefined()
  expect(bottom.owned_items[0].placement).toEqual(top.owned_items[0].placement)
  expect(bottom.openings[1].offset_cm).toBe(original.openings[1].offset_cm+30)
  expect(bottom.obstacles[0].x_cm).toBe(original.obstacles[0].x_cm+30)
})

test('30 m rooms retain first-free placement and respect the shared maximum on every wall', () => {
  const base = resizeRoom(createRoom(false),3000,3000)
  base.keep_free_zones = [0,1,2].map(n=>({id:'area'+n,x_cm:n*850,y_cm:0,w_cm:850,d_cm:800}))
  expect(freePosition(base,100,60)).toEqual({x_cm:2550,y_cm:0})
  handles(base).forEach((handle,i)=>{
    const [x,y] = [[0,-1],[1,0],[0,1],[-1,0]][i]
    expect(roomSize(resizeFrom(base,handle,x,y))).toEqual([3000,3000])
    expect(roomSize(resizeFrom(base,handle,-x,-y))[i%2 ? 0 : 1]).toBe(2999)
  })
})
