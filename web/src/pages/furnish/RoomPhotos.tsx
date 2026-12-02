import { useState } from 'react'
import { PhotoImage } from '../photos/PhotosPage'
import { productDragType, readProductDrop, type ProductChoice } from './products'

export type PhotoProductRequest = { file: File; choice: ProductChoice }

/** Display source photos only; the backend will supply furnished photo views. */
export function RoomPhotos({ files, onProductRequest }: { files: File[]; onProductRequest?: (request: PhotoProductRequest) => void }) {
  const [selected, setSelected] = useState<File | null>(null)
  const active = files.find(file => file === selected) ?? files[0]
  const index = files.indexOf(active)
  const [failed, setFailed] = useState<File | null>(null)
  const [requested, setRequested] = useState<PhotoProductRequest | null>(null)
  if (!active) return <p>Add room photos in Photos to see them here.</p>
  function move(direction: -1 | 1) {
    setSelected(files[Math.max(0, Math.min(files.length - 1, index + direction))])
  }
  return <section className="furnish-photos" aria-label="Room photos" onDragOver={event => {
    if (event.dataTransfer.types.includes(productDragType)) event.preventDefault()
  }} onDrop={event => {
    event.preventDefault(); const choice = readProductDrop(event.dataTransfer)
    if (choice) { const request = { file: active, choice }; setRequested(request); onProductRequest?.(request) }
  }} onKeyDown={event => {
    if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') { event.preventDefault(); move(event.key === 'ArrowLeft' ? -1 : 1) }
  }}>
    <div className="furnish-photo-stage">
      {failed === active ? <p role="alert">This photo could not be displayed. Choose another photo.</p> : <PhotoImage file={active} alt={`Room photo ${index + 1}: ${active.name}`} onError={() => setFailed(active)} />}
      <button type="button" className="photos-arrow photos-previous" aria-label="Previous room photo" disabled={index === 0} onClick={() => move(-1)}>‹</button>
      <button type="button" className="photos-arrow photos-next" aria-label="Next room photo" disabled={index === files.length - 1} onClick={() => move(1)}>›</button>
      <span className="photos-count" role="status">{index + 1} / {files.length}</span>
    </div>
    <p role={requested?.file === active ? 'status' : undefined}>{requested?.file === active ? `${requested.choice.product.name} selected for this photo. Furnished image preview is not connected yet.` : 'Original photo'}</p>
  </section>
}
