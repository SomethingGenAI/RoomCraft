import { useRef, useState } from 'react'
import { PhotoImage } from '../photos/PhotosPage'
import { productDragType, readProductDrop, type ProductChoice } from './products'
import { useCanvasZoom } from '../plan/interaction/useCanvasZoom'

export type PhotoProductRequest = { file: File; choice: ProductChoice }

/** Display source photos only; the backend will supply furnished photo views. */
export function RoomPhotos({ files, onProductRequest, zoom = 1, onZoom, panMode = false, resetKey = 0, onActivate }: { files: File[]; onProductRequest?: (request: PhotoProductRequest) => void; zoom?: number; onZoom?: (zoom: number) => void; panMode?: boolean; resetKey?: number; onActivate?: () => void }) {
  const [selected, setSelected] = useState<File | null>(null)
  const active = files.find(file => file === selected) ?? files[0]
  const index = files.indexOf(active)
  const [failed, setFailed] = useState<File | null>(null)
  if (!active) return <p>Add room photos in Photos to see them here.</p>
  function move(direction: -1 | 1) {
    setSelected(files[Math.max(0, Math.min(files.length - 1, index + direction))])
  }
  return <section className="furnish-photos" aria-label="Room photos" onPointerDownCapture={onActivate} onWheelCapture={onActivate} onFocusCapture={onActivate} onDragOver={event => {
    if (event.dataTransfer.types.includes(productDragType)) event.preventDefault()
  }} onDrop={event => {
    event.preventDefault(); const choice = readProductDrop(event.dataTransfer)
    if (choice) onProductRequest?.({ file: active, choice })
  }} onKeyDown={event => {
    if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') { event.preventDefault(); move(event.key === 'ArrowLeft' ? -1 : 1) }
  }}>
    <div className="furnish-photo-stage">
      {failed === active ? <p role="alert">This photo could not be displayed. Choose another photo.</p> : <PhotoViewport key={`${index}-${resetKey}`} file={active} label={`Room photo ${index + 1}: ${active.name}`} zoom={zoom} onZoom={onZoom} panMode={panMode} onError={() => setFailed(active)} />}
      <button type="button" className="photos-arrow photos-previous" aria-label="Previous room photo" disabled={index === 0} onClick={() => move(-1)}>‹</button>
      <button type="button" className="photos-arrow photos-next" aria-label="Next room photo" disabled={index === files.length - 1} onClick={() => move(1)}>›</button>
      <span className="photos-count" role="status">{index + 1} / {files.length}</span>
    </div>
  </section>
}

/** Image-only camera state never changes room coordinates or photo/product mapping. */
export function PhotoViewport({ file, label, zoom, onZoom, panMode, onError }: { file: File; label: string; zoom: number; onZoom?: (zoom: number) => void; panMode: boolean; onError: () => void }) {
  const viewport = useRef<HTMLDivElement>(null)
  const [offset, setOffset] = useState({ x: 0, y: 0 })
  const drag = useRef<{ x: number; y: number; left: number; top: number } | null>(null)
  useCanvasZoom(viewport, zoom, value => onZoom?.(value), factor => onZoom?.(zoom * factor))
  // Keep the photo in reach after a long drag or a zoom-out.
  const bound = (n: number) => {
    const limit = Math.max(0, zoom-1)*50
    return `clamp(-${limit}%, ${n}px, ${limit}%)`
  }
  return <div ref={viewport} className="photo-image-viewport" style={{ cursor: panMode ? 'grab' : 'default' }}
    onPointerDown={event => {
      if (!panMode || event.button !== 0) return
      event.currentTarget.setPointerCapture(event.pointerId)
      const {clientWidth,clientHeight} = event.currentTarget
      const visible = (n: number, size: number) => Math.sign(n)*Math.min(Math.abs(n),Math.max(0,zoom-1)*size/2)
      drag.current = { x: event.clientX, y: event.clientY, left: visible(offset.x,clientWidth), top: visible(offset.y,clientHeight) }
    }} onPointerMove={event => {
      if (drag.current) setOffset({ x: drag.current.left + event.clientX - drag.current.x, y: drag.current.top + event.clientY - drag.current.y })
    }} onPointerUp={() => { drag.current = null }} onPointerCancel={() => { drag.current = null }} onDragStart={event => event.preventDefault()}>
    <div style={{ transform: `translate(${bound(offset.x)}, ${bound(offset.y)}) scale(${zoom})` }}><PhotoImage file={file} alt={label} onError={onError} /></div>
  </div>
}
