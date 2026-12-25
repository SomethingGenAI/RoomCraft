import type { OwnedItemInfo } from '../../../schema/ts/roomcraft'
import { pieceDetails } from '../pages/plan/model/pieces'
import { PieceForm } from '../pages/plan/components/PieceForm'
import { PlanIcon } from '../pages/plan/components/PlanIcon'
import { addRoomElement, removeRoomElement, roomElementList, roomElements, type RoomElement } from '../pages/plan/model/elements'
import { furniturePresets } from '../pages/plan/model/furniture'
import { newElementId, resizeHandles, resizeRoom, roomSize, wallNames, type RoomDraft } from '../pages/plan/model/room'

import { insertPiece, turnInside } from './edits'

type Props = {
  room: RoomDraft
  selected?: RoomElement
  select: (id: string) => void
  save: (room: RoomDraft) => void
  onSizeEdit: (editing:boolean) => void
}

export function RoomTools({room, selected, select, save, onSizeEdit}: Props) {
  const [w,d]=roomSize(room)
  const sides: OwnedItemInfo['access_sides'][number][]=['front','left','right','back']
  if(selected){
    const id=selected.id, info=room.owned_item_info?.[id]
    const {opening,offset,wall,width}=pieceDetails(room,selected)
    const remaining=(wall%2?d:w)-width-offset
    return <>
      <button onClick={()=>select('')}><PlanIcon name="back"/> Room details</button>
      <PieceForm wallControls key={id} room={room} selection={selected} measurements onSave={save} onClose={()=>select('')} onRotate={dir=>save(turnInside(room,id,dir))}/>
      {opening&&<p>{offset} cm from the {['left','top','right','bottom'][wall]} · {remaining} cm from the {['right','bottom','left','top'][wall]}</p>}
      {info && <label>Side used for access
        <select value={info.access_sides?.[0]} onChange={event=>save({...room,owned_item_info:{...room.owned_item_info,
          [id]:{...info,access_sides:[sides[event.currentTarget.selectedIndex]]}}})}>
          {sides.map(side=><option key={side}>{side}</option>)}
        </select>
      </label>}
      <button className="rc-delete" onClick={()=>{
        if(info&&!window.confirm('Remove this piece of your own furniture?'))return
        const next=removeRoomElement(room,id)
        next.owned_item_info={...room.owned_item_info}
        delete next.owned_item_info[id]
        save(next);select('')
      }}><PlanIcon name="trash"/>Remove {selected.label}</button>
    </>
  }

  return <>
    <h3>Measurements in cm</h3>
    <form key={room.revision} className="rc-measure" onChange={()=>onSizeEdit(true)} onSubmit={event=>{
      event.preventDefault()
      const fields=new FormData(event.currentTarget)
      const next=resizeRoom(room,Number(fields.get('width')),Number(fields.get('depth')))
      // The starter door has a measured offset from the right, matching its inspector.
      for(const opening of next.openings){
        const original=room.openings.find(o=>o.id===opening.id)
        if(original?.kind==='door')opening.offset_cm=original.offset_cm
      }
      save({...next,ceiling_height_cm:Number(fields.get('height'))})
    }}>
      {Object.entries({width:w,depth:d,height:room.ceiling_height_cm}).map(([name,value])=>
        <label key={name}>{name}<input name={name} type="number" defaultValue={value} required min={1} max={850}/></label>)}
      <button className="rc-soft">Apply size</button>
    </form>
    <h3>Walls and obstacles</h3>
    <div className="rc-pairs">{roomElements.map(({kind,name})=>
      <button key={kind} disabled={kind==='door'&&room.openings.some(o=>o.kind==='door')} onClick={()=>{
        const pt={door:{x:w*.75,y:d},window:resizeHandles(room)[0],radiator:{x:w,y:d*.5},reserved:{x:w/2,y:d/2}}
        const added=addRoomElement(room,kind,pt[kind])
        save(added.room);select(added.id)
      }}><PlanIcon name={kind}/>{name}</button>)}</div>
    <p>Drag openings along a wall. Planning supports one entrance.</p>
    <details>
      <summary>Sloped ceilings ({room.sloped_zones.length})</summary>
      {room.sloped_zones.map(zone=><button key={zone.id} onClick={()=>save({...room, sloped_zones:room.sloped_zones.filter(z=>z.id!==zone.id)})}>
        <PlanIcon name="trash"/>{wallNames[zone.wall]} · {zone.low_height_cm} to {room.ceiling_height_cm} cm</button>)}
      <form onSubmit={e=>{
        e.preventDefault()
        const f=new FormData(e.currentTarget)
        const wall=Number(f.get('wall'))
        save({...room,sloped_zones:[...room.sloped_zones.filter(z=>z.wall!==wall),
          {id:newElementId('slope'),wall,low_height_cm:Number(f.get('low')),full_height_at_cm:Number(f.get('run'))}]})
      }}>
        <label>Sloping wall<select name="wall">{wallNames.map((name,i)=><option key={i} value={i}>{name}</option>)}</select></label>
        <label>Height at wall (cm)<input type="number" required name="low" min="1" max={room.ceiling_height_cm-1} defaultValue="100"/></label>
        <label>Run to full height (cm)<input type="number" required name="run" min="1" max={Math.max(w,d)} defaultValue="120"/></label>
        <button className="rc-soft">Apply slope</button>
      </form>
    </details>
    <h3>Furniture I own</h3>
    <div className="rc-pairs">{furniturePresets.filter(p=>p.name!=='Floor plant').map(preset=>
      <button key={preset.name} onClick={()=>{
        const added=insertPiece(room,preset)
        const category=preset.name.toLowerCase().replace(' ','_')
        save({...added.room,owned_item_info:{...room.owned_item_info,[added.id]:{category,access_sides:['front']}}})
        select(added.id)
      }}><PlanIcon name="plus"/>{preset.name}</button>)}</div>
    <p>Set the size and position after adding. Owned pieces cost nothing in your list.</p>
    <h3>In this room</h3>
    {roomElementList(room).map(item=><button key={item.id} className="rc-line" onClick={()=>select(item.id)}>{item.label}<PlanIcon name="right"/></button>)}
  </>
}
