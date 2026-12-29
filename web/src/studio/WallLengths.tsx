import { useState } from 'react'
import { useDialog } from '../components/useDialog'
import { dimensionTargets } from '../pages/plan/drawing/labelLayout'
import { MAX_ROOM_SIDE_CM, roomSize, wallNames, type RoomDraft } from '../pages/plan/model/room'
import { measuredSize } from './brief'
import type { useSheet } from './useSheet'

type Props = {
  room: RoomDraft
  selected?: string
  layout: ReturnType<typeof useSheet>
  disabled: boolean
  save: (next: RoomDraft) => void
}

function LengthEditor({ room, wall, close, save }: Pick<Props, 'room'|'save'> & {wall:number; close:()=>void}) {
  const dialog = useDialog()
  const [error,setError] = useState(false)
  const [width,depth] = roomSize(room)
  const horizontal = wall%2 === 0
  const label = wallNames[wall]
  const value = horizontal ? width : depth
  return <dialog ref={dialog} className="confirm-dialog rc-length" aria-labelledby="rc-wall-heading" onCancel={close}>
    <form noValidate onChange={() => setError(false)} onSubmit={e => {
      e.preventDefault()
      const field = e.currentTarget.elements.namedItem('length') as HTMLInputElement
      if (!field.validity.valid) {
        setError(true)
        field.focus()
        return
      }
      const n = field.valueAsNumber
      if (n !== value) save(measuredSize(room, horizontal ? n : width, horizontal ? depth : n))
      close()
    }}>
      <h2 id="rc-wall-heading">Edit room {horizontal ? 'width' : 'depth'}</h2>
      <label>{label} length (cm)
        <input name="length" type="number" autoFocus defaultValue={value} min={1} max={MAX_ROOM_SIDE_CM}
          aria-invalid={error} onFocus={e => e.currentTarget.select()} required/>
      </label>
      {error ? <p role="alert">Use whole centimetres from 1 to {MAX_ROOM_SIDE_CM}.</p>
        : <p>The opposite wall changes with this one.</p>}
      <div><button type="button" className="confirm-cancel" onClick={close}>Cancel</button>
        <button className="confirm-action">Apply length</button></div>
    </form>
  </dialog>
}

/** Only commit a complete measurement. Intermediate digits must never
 * resize a verified plan or create an undo step per keystroke. */
export function WallLengths({ room, selected, layout, disabled, save }: Props) {
  const [wall,setWall] = useState<number>()
  const size = roomSize(room)
  const button = (n: number, label: string, style?: React.CSSProperties) =>
    <button className="rc-dimension" key={n} style={style} disabled={disabled}
      aria-label={`Edit ${wallNames[n]} length`} onClick={() => setWall(n)}>{label}</button>
  return <>
    {layout.compact ? <div className="rc-room-size">
      {button(0,String(size[0]))} × {button(1,String(size[1]))} cm
    </div> : dimensionTargets(room, selected, layout).filter(t => t.id.startsWith('wall-')).map(t =>
      button(Number(t.id.slice(-1)),t.text,{ left:t.x,top:t.y,
        transform: `translate(-50%, -50%) rotate(${t.vertical ? -90 : 0}deg)` }))}
    {wall !== undefined && <LengthEditor wall={wall} room={room} close={() => setWall(undefined)} save={save}/>}
  </>
}
