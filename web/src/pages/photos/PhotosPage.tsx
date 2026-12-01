import { useEffect, useRef, useState } from 'react'
import './photos.css'

type Props = { files: File[]; onChange: (files: File[]) => void; onSkip: () => void }
const sampleViews = ['window', 'entry', 'bed', 'desk']

function PhotoIcon({ upload = false }: { upload?: boolean }) {
  return <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    {upload ? <path d="M12 16V4m-4 4 4-4 4 4M4 16v4h16v-4" /> : <><rect x="3" y="4" width="18" height="16" rx="2" /><circle cx="8" cy="9" r="1.5" /><path d="m3 17 5-5 4 4 4-6 5 7" /></>}
  </svg>
}

/** Release each local image URL when its preview is removed. */
export function PhotoImage({ file, alt, onError }: { file: File; alt: string; onError?: () => void }) {
  const image = useRef<HTMLImageElement>(null)
  useEffect(() => {
    const url = URL.createObjectURL(file)
    if (image.current) image.current.src = url
    return () => URL.revokeObjectURL(url)
  }, [file])
  return <img ref={image} alt={alt} onError={onError} />
}

export default function PhotosPage({ files, onChange, onSkip }: Props) {
  const [selected, setSelected] = useState<File | null>(null)
  const [dragging, setDragging] = useState(false)
  const [error, setError] = useState('')
  const [loadingSamples, setLoadingSamples] = useState(false)
  const sampleRequest = useRef<AbortController | null>(null)
  const active = files.find(file => file === selected) ?? files[0]
  const activeIndex = files.indexOf(active)
  const missingSamples = sampleViews.filter(view => !files.some(file => file.name === `sample-${view}.webp` && file.lastModified === 0))

  useEffect(() => () => sampleRequest.current?.abort(), [])

  /** Append the prototype's four views without replacing uploads or duplicating samples. */
  async function addSamplePhotos() {
    if (files.length + missingSamples.length > 10) { setError('Remove a photo to make room for the four sample views.'); return }
    const request = new AbortController()
    sampleRequest.current = request
    setLoadingSamples(true)
    setError('')
    try {
      const samples = await Promise.all(missingSamples.map(async view => {
        const response = await fetch(`/sample-room/${view}.webp`, { signal: request.signal })
        if (!response.ok) throw new Error('Sample photo unavailable')
        return new File([await response.blob()], `sample-${view}.webp`, { type: 'image/webp', lastModified: 0 })
      }))
      if (!request.signal.aborted) addPhotos(samples)
    } catch {
      if (!request.signal.aborted) setError('Sample photos could not be loaded. Please try again.')
    } finally {
      setLoadingSamples(false)
    }
  }

  function addPhotos(incoming: File[]) {
    setDragging(false)
    if (!incoming.length) return
    if (files.length + incoming.length > 10) { setError('Choose up to 10 photos. Remove a photo to add another.'); return }
    if (incoming.some(file => !['image/jpeg', 'image/png', 'image/webp'].includes(file.type))) {
      setError('Choose JPG, PNG or WebP images.'); return
    }
    if (incoming.some(file => file.size > 10 * 1024 * 1024)) { setError('Each photo must be 10 MB or smaller.'); return }
    setError('')
    setSelected(incoming[0])
    onChange([...files, ...incoming])
  }

  return (
    <div className="photos-layout">
      <section className="photos-intake" aria-labelledby="photos-upload-title">
        <div className="photos-panel-heading"><h2 id="photos-upload-title">Your room photos</h2><span className="photos-optional">Optional</span></div>
        <p>A few angles help capture your room. Start with a clear view of the floor.</p>
        <label className={`photos-drop${dragging ? ' is-over' : ''}`}
          onDragOver={event => { event.preventDefault(); setDragging(true) }}
          onDragLeave={() => setDragging(false)}
          onDrop={event => { event.preventDefault(); if (!loadingSamples) addPhotos(Array.from(event.dataTransfer.files)) }}>
          <span className="photos-upload-icon"><PhotoIcon upload /></span>
          <strong>Drop your photos here</strong><span>or choose them from your device</span>
          <span className="primary">Browse files</span>
          <input type="file" accept="image/jpeg,image/png,image/webp" multiple aria-label="Upload room photos" disabled={loadingSamples}
            onChange={event => { addPhotos(Array.from(event.target.files ?? [])); event.target.value = '' }} />
        </label>
        <small>JPG, PNG or WebP · Up to 10 photos · 10 MB each</small>
        <button type="button" className="secondary photos-sample" disabled={loadingSamples || !missingSamples.length} onClick={() => void addSamplePhotos()}>
          <PhotoIcon />{loadingSamples ? 'Loading sample photos…' : !missingSamples.length ? 'Sample photos added' : 'Use sample photos'}
        </button>
        {error && <p className="photos-error" role="alert">{error}</p>}
        <div className="photos-tips"><h3>For a useful photo</h3><ul><li>Stand in a corner to show more of the room.</li><li>Keep the floor and wall edges in view.</li><li>Use daylight and avoid blurry shots.</li></ul></div>
        <p className="photos-privacy">Photos stay in this tab and are cleared when you reload.</p>
        <button type="button" className="text-button photos-skip" onClick={onSkip}>Skip photos for now <span aria-hidden="true">→</span></button>
      </section>
      <section className="photos-preview" aria-labelledby="photos-preview-title">
        <header className="photos-preview-header"><h2 id="photos-preview-title">Room preview</h2></header>
        <div className={`photos-stage${active ? ' has-photo' : ''}`}>
          {active ? <PhotoImage file={active} alt={`Room photo: ${active.name}`} onError={() => setError('This image could not be opened. Remove it and try another photo.')} /> : <div className="photos-empty">
            <span className="photos-empty-icon"><PhotoIcon /></span>
            <h3>A little perspective on your space</h3><p>Add a photo to see it here.<br />You can also continue with just your floor plan.</p>
          </div>}
          {files.length > 1 && <>
            <button type="button" className="photos-arrow photos-previous" aria-label="Previous photo" disabled={activeIndex === 0} onClick={() => setSelected(files[activeIndex - 1])}>
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="m14 6-6 6 6 6" /></svg>
            </button>
            <button type="button" className="photos-arrow photos-next" aria-label="Next photo" disabled={activeIndex === files.length - 1} onClick={() => setSelected(files[activeIndex + 1])}>
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="m10 6 6 6-6 6" /></svg>
            </button>
            <span className="photos-count" aria-live="polite">{activeIndex + 1} / {files.length}</span>
          </>}
        </div>
        {active && <div className="photos-gallery">
          <div className="photos-thumbnails" aria-label="Your photos">{files.map((file, index) => <button key={index} type="button" aria-label={`View photo ${index + 1}: ${file.name}`} aria-pressed={file === active} onClick={() => setSelected(file)}><PhotoImage file={file} alt="" /></button>)}</div>
          <div className="photos-caption"><span>{active.name}</span><button type="button" className="text-button" disabled={loadingSamples} onClick={() => { onChange(files.filter(file => file !== active)); setError('') }}>Remove photo</button></div>
        </div>}
      </section>
    </div>
  )
}
