import { useEffect, useRef, useState } from 'react'
import { useDialog } from '../components/useDialog'
import { PhotoViewport } from '../pages/furnish/RoomPhotos'
import { PhotoImage } from '../pages/photos/PhotosPage'
import { photoKey, useRoomPhotos } from '../pages/photos/useRoomPhotos'
import { PlanIcon } from '../pages/plan/components/PlanIcon'
import './references.css'

type Album = ReturnType<typeof useRoomPhotos>

function Steps({ album }: { album: Album }) {
  const { files, activeIndex, select } = album
  if (files.length < 2) return null
  return <>
    <button aria-label="Previous room photo" disabled={!activeIndex} onClick={() => select(files[activeIndex-1])}><PlanIcon name="back"/></button>
    <span aria-live="polite">{activeIndex+1} / {files.length}</span>
    <button aria-label="Next room photo" disabled={activeIndex === files.length-1} onClick={() => select(files[activeIndex+1])}><PlanIcon name="right"/></button>
  </>
}

function PhotoDetail({ album }: { album: Album }) {
  const { active, activeIndex, reportBroken } = album
  const [zoom,setZoom] = useState(1)
  const scale = (value: number) => setZoom(Math.max(1,Math.min(4,value)))
  return <div className="rc-photo-stage">
    <PhotoViewport key={zoom === 1 ? 'fit' : 'detail'} file={active} label={`Room photo ${activeIndex+1}`}
      zoom={zoom} onZoom={scale} panMode={zoom>1} onError={() => reportBroken(active)}/>
    <div className="rc-photo-zoom">
      <button aria-label="Zoom photo out" disabled={zoom<=1} onClick={()=>scale(zoom-.5)}><PlanIcon name="minus"/></button>
      <button aria-label="Fit photo" onClick={()=>setZoom(1)}>{Math.round(zoom*100)}%</button>
      <button aria-label="Zoom photo in" disabled={zoom>=4} onClick={()=>scale(zoom+.5)}><PlanIcon name="plus"/></button>
    </div>
  </div>
}

function Gallery({ album, close, show }: { album: Album; close: () => void; show: () => void }) {
  const dialog = useDialog()
  const input = useRef<HTMLInputElement>(null)
  const chosen = useRef<HTMLButtonElement>(null)
  const { files, active, activeIndex, select, loadingSamples, missingSamples, addSamplePhotos,
    addPhotos, removePhoto, visibleError, brokenFiles, reportBroken } = album
  const [over,setOver] = useState(false)
  const broken = brokenFiles.has(active)
  const full = files.length >= 10
  useEffect(() => {
    chosen.current?.scrollIntoView?.({block:'nearest',inline:'nearest'})
  }, [active])

  return <dialog ref={dialog} className="rc-gallery" aria-labelledby="rc-photo-title" onCancel={close}
    onKeyDown={e => {
      if (!active || (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight')) return
      e.preventDefault()
      const photo = files[activeIndex + (e.key === 'ArrowLeft' ? -1 : 1)]
      if (photo) select(photo)
    }}
    data-over={over} onDragOver={e => { e.preventDefault(); setOver(true) }}
    onDragLeave={e => { if (!e.currentTarget.contains(e.relatedTarget as Node | null)) setOver(false) }}
    onDrop={e => {
      e.preventDefault()
      setOver(false)
      if (!loadingSamples) addPhotos(Array.from(e.dataTransfer.files))
    }}>
    <header>
      <h2 id="rc-photo-title">Room photos</h2>
      <button aria-label="Close room photos" onClick={close}>×</button>
    </header>
    <input type="file" ref={input} hidden multiple accept="image/jpeg,image/png,image/webp" disabled={loadingSamples || full}
      aria-label="Choose room photos" onChange={e => { addPhotos(Array.from(e.target.files ?? [])); e.target.value='' }}/>
    {!active ? <div className="rc-photo-empty">
      <PlanIcon name="photo"/>
      <h3>Keep a photo beside your plan</h3>
      <p>Check which way the door opens or where a radiator sits while you enter the measurements.</p>
      <button className="rc-primary" disabled={loadingSamples} onClick={()=>input.current?.click()}>Choose photos</button>
      <small>Or drop photos here · JPG, PNG or WebP<br/>Up to 10 photos, 10 MB each</small>
    </div> : <>
      {broken ? <div className="rc-photo-stage rc-photo-broken"><PlanIcon name="photo"/>Preview unavailable</div>
        : <PhotoDetail album={album} key={photoKey(active)}/>}
      <div className="rc-photo-actions">
        <Steps album={album}/>
        <button className="rc-photo-remove" disabled={loadingSamples} onClick={removePhoto}><PlanIcon name="trash"/>Remove photo</button>
      </div>
      <div className="rc-film" role="group" aria-label="Choose a view">
        {files.map((file,i) =>
          <button key={photoKey(file)} aria-label={`View room photo ${i+1}`} aria-pressed={file===active}
            ref={file===active ? chosen : undefined} onClick={()=>select(file)}>
            {brokenFiles.has(file) ? <PlanIcon name="photo"/> : <PhotoImage file={file} alt="" onError={()=>reportBroken(file)}/>}
          </button>)}
      </div>
    </>}
    {visibleError && <p className="field-error" role="alert">{visibleError}</p>}
    <footer>
      {active ? <>
        <button disabled={loadingSamples || full} onClick={()=>input.current?.click()}><PlanIcon name="plus"/>Add photos</button>
        <button className="rc-primary" disabled={broken || loadingSamples} onClick={show}>Show beside plan</button>
      </> : <button disabled={loadingSamples || !missingSamples.length} onClick={()=>void addSamplePhotos()}>
        {loadingSamples ? 'Loading sample photos…' : 'Try sample photos'}</button>}
    </footer>
    <small>For your reference only. Photos stay in this tab until you reload or start a new room.</small>
  </dialog>
}

function ReferenceStrip({ album, hide }: { album: Album; hide: () => void }) {
  const [large, setLarge] = useState(false)
  const { active, activeIndex, brokenFiles, reportBroken } = album
  const label = large ? 'Shrink room photo' : 'Enlarge room photo'
  return <div className="rc-reference" data-large={large} onKeyDown={e => {
    if (e.key === 'Escape') setLarge(false)
  }}>
    <button className="rc-ref-image" aria-label={label} title={label} aria-expanded={large} onClick={()=>setLarge(!large)}>
      {brokenFiles.has(active) ? 'Preview unavailable' :
        <PhotoImage file={active} alt={`Reference photo ${activeIndex+1}`} onError={()=>reportBroken(active)}/>}
      <PlanIcon name={large ? 'minus' : 'fit'}/>
    </button>
    <div><Steps album={album}/>
      <button onClick={hide}>Hide photo</button>
    </div>
  </div>
}

/** Keep files outside room/history/request state, including when switching tabs. */
export function References({context}: {context: string}) {
  const [files, setFiles] = useState<File[]>([])
  const album = useRoomPhotos(files,setFiles)
  const { active, brokenFiles, reportBroken } = album
  const [open,setOpen] = useState(false)
  const [beside,setBeside] = useState(false)
  return <>
    <button className="rc-photo-toggle" aria-label="Room photos" title="Room photos" aria-haspopup="dialog" onClick={()=>setOpen(true)}>
      {active && !brokenFiles.has(active) ? <PhotoImage file={active} alt="" onError={()=>reportBroken(active)}/> : <PlanIcon name="photo"/>}
      <span>Photos{files.length ? ' · '+files.length : ''}</span>
    </button>
    {active && beside && <ReferenceStrip album={album} key={context} hide={()=>setBeside(false)}/>}
    {open && <Gallery album={album} close={()=>setOpen(false)} show={()=>{ setBeside(true); setOpen(false) }}/>}
  </>
}
