import { useState } from 'react'
import { RoomPalette, type PaletteInput } from './RoomPalette'
import { InlineChoice, WallChoice } from '../pages/plan/components/InlineChoice'
import type { OwnedItemInfo } from '../../../schema/ts/roomcraft'
import { pieceDetails } from '../pages/plan/model/pieces'
import { PieceForm } from '../pages/plan/components/PieceForm'
import { PlanIcon } from '../pages/plan/components/PlanIcon'
import { roomElementList, type RoomElement } from '../pages/plan/model/elements'
import { MAX_ROOM_SIDE_CM, newElementId, roomSize, wallNames, type RoomDraft } from '../pages/plan/model/room'

import { measuredSize } from './brief'
import { turnInside } from './edits'
import { spaceDescription } from './space'

type Props = {
  palette: PaletteInput
  remove: (id: string) => void
  room: RoomDraft
  scene: RoomDraft
  editingSize: boolean
  selected?: RoomElement
  select: (id: string) => void
  save: (room: RoomDraft) => void
  onSizeEdit: (editing:boolean) => void
}

// Show the failed measurement in RoomCraft, including when Enter submits a form.
function useMeasurementError() {
  const [error,setError] = useState('')
  function validate(form: HTMLFormElement) {
    const field = form.querySelector<HTMLInputElement>('input:invalid')
    if (!field) { setError(''); return true }
    const name = field.labels?.[0]?.textContent?.replace(' (cm)','') || field.name
    setError(name.charAt(0).toUpperCase()+name.slice(1)+' must be a whole number from '+field.min+' to '+field.max+' cm.')
    field.focus()
    return false
  }
  return { validate, clear: () => setError(''), error }
}

export function RoomTools({room, scene, palette, remove, editingSize, selected, select, save, onSizeEdit}: Props) {
  const [w,d]=roomSize(room)
  const size = useMeasurementError()
  const sides: OwnedItemInfo['access_sides'][number][]=['front','left','right','back']
  if(selected){
    const id=selected.id, info=room.owned_item_info?.[id]
    const {opening,offset,wall,width}=pieceDetails(room,selected)
    const space = spaceDescription(room,id)
    const remaining=(wall%2?d:w)-width-offset
    return <>
      <button onClick={()=>select('')}><PlanIcon name="back"/> Room details</button>
      <PieceForm wallControls key={id} room={room} selection={selected} measurements onSave={save} onClose={()=>select('')} onRotate={dir=>save(turnInside(room,id,dir))}/>
      {opening&&<p>{offset} cm from the {['left','top','right','bottom'][wall]} · {remaining} cm from the {['right','bottom','left','top'][wall]}</p>}
      {info && <InlineChoice label="Side used for access" name="access"
        value={info.access_sides?.[0] ?? 'front'} options={sides.map(side => [side, side])}
        onChoose={value => {
          const side = sides.find(option => option === value)
          if (side) save({...room, owned_item_info: {...room.owned_item_info,
            [id]: {...info, access_sides: [side]}}})
        }}/>}
      {space && <p className="rc-space-note">{space}</p>}
      <button className="rc-delete" onClick={() => remove(id)}>
        <PlanIcon name="trash"/>Remove {selected.label}
      </button>
    </>
  }

  const elements=roomElementList(room)
  return <>
    <h3>Measurements in cm</h3>
    <form noValidate key={room.revision} className="rc-measure" onChange={()=>{size.clear();onSizeEdit(true)}}
      onReset={()=>{size.clear();onSizeEdit(false)}} onSubmit={event=>{
      event.preventDefault()
      if (!editingSize || !size.validate(event.currentTarget)) return
      const fields=new FormData(event.currentTarget)
      const next = measuredSize(room, Number(fields.get('width')), Number(fields.get('depth')))
      save({...next,ceiling_height_cm:Number(fields.get('height'))})
    }}>
      {Object.entries({width:w,depth:d,height:room.ceiling_height_cm}).map(([name,value])=>
        <label key={name}>{name}<input name={name} type="number" defaultValue={value} required min={1} max={name === 'height' ? 850 : MAX_ROOM_SIDE_CM}/></label>)}
      {size.error && <p className="field-error" role="alert">{size.error}</p>}
      <button className="rc-soft" disabled={!editingSize}>Apply size</button>
      {editingSize && <button type="reset">Cancel size changes</button>}
    </form>
    <fieldset disabled={editingSize}>
    <RoomPalette {...palette} room={room} scene={scene} slopes={<Slopes room={room} save={save}/>}/>
    {elements.length > 0 && <h3>In this room</h3>}
    {elements.map(item=><button key={item.id} className="rc-line" onClick={()=>select(item.id)}>{item.label}<PlanIcon name="right"/></button>)}
    </fieldset>
  </>
}

function Slopes({ room, save }: Pick<Props, 'room' | 'save'>) {
  const [wall, setWall] = useState(0)
  const slope = useMeasurementError()
  const [width, depth] = roomSize(room)
  const distance = wall % 2 ? width : depth
  const existing = room.sloped_zones.find(z => z.wall === wall)
  const maxHeight = room.ceiling_height_cm - 1
  return <details className="rc-slopes">
    <summary onClick={event => {
      const row = event.currentTarget
      if (!row.parentElement?.hasAttribute('open')) {
        requestAnimationFrame(() => row.scrollIntoView?.({ block: 'start' }))
      }
    }}>Sloped ceilings {room.sloped_zones.length > 0 && `(${room.sloped_zones.length})`}</summary>
    <form noValidate onChange={slope.clear} onSubmit={event => {
      event.preventDefault()
      if (!slope.validate(event.currentTarget)) return
      const fields = new FormData(event.currentTarget)
      save({...room, sloped_zones: [...room.sloped_zones.filter(z => z.wall !== wall),
        {id: existing?.id ?? newElementId('slope'), wall,
          low_height_cm: Number(fields.get('low')), full_height_at_cm: Number(fields.get('run'))}]})
    }}>
      <WallChoice label="Sloping wall" wall={wall} onChange={setWall}/>
      <div className="feature-fields" key={existing?.id ?? wall}>
        <label>Height at wall (cm)
          <input type="number" name="low" required min={1} max={maxHeight}
            defaultValue={existing?.low_height_cm ?? Math.min(100, maxHeight)}/>
        </label>
        <label>Run to full height (cm)
          <input type="number" name="run" required min={1} max={distance}
            defaultValue={existing?.full_height_at_cm ?? Math.min(120, distance)}/>
        </label>
      </div>
      {slope.error && <p className="field-error" role="alert">{slope.error}</p>}
      <button className="rc-soft">{existing ? 'Update slope' : 'Apply slope'}</button>
    </form>
    {room.sloped_zones.map(zone => <div className="rc-slope" key={zone.id}>
      <button type="button" onClick={() => setWall(zone.wall)}>
        {wallNames[zone.wall]} · {zone.low_height_cm} to {room.ceiling_height_cm} cm
      </button>
      <button type="button" aria-label={`Remove slope on ${wallNames[zone.wall].toLowerCase()}`}
        onClick={() => save({...room, sloped_zones: room.sloped_zones.filter(z => z.id !== zone.id)})}>
        <PlanIcon name="trash"/>
      </button>
    </div>)}
  </details>
}
