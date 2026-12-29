import { useEffect, useRef, useState } from 'react'

const sampleViews = ['window', 'entry', 'bed', 'desk']
// Files survive page navigation in App; keep their identities across page mounts.
const sampleFiles = new WeakSet<File>()
const photoKeys = new WeakMap<File, number>()
let nextPhotoKey = 0

export function photoKey(file: File) {
  if (!photoKeys.has(file)) photoKeys.set(file, nextPhotoKey++)
  return photoKeys.get(file)!
}

function samePhoto(first: File, second: File) {
  return first.name === second.name && first.size === second.size &&
    first.lastModified === second.lastModified && first.type === second.type
}

export function useRoomPhotos(files: File[], onChange: (files:File[])=>void) {
  const [selected, setSelected] = useState<File | null>(null)
  const [error, setError] = useState('')
  const [brokenFiles, setBrokenFiles] = useState(() => new Set<File>())
  const [loadingSamples, setLoadingSamples] = useState(false)
  const sampleRequest = useRef<AbortController | null>(null)
  const active = files.find(file => file === selected) ?? files[0]
  const activeIndex = files.indexOf(active)
  const missingSamples = sampleViews.filter(view => !files.some(file => sampleFiles.has(file) && file.name === `sample-${view}.webp`))
  const visibleError = error || (brokenFiles.has(active) ? 'This image could not be opened. Remove it and try another photo.' : '')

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
        const file = new File([await response.blob()], `sample-${view}.webp`, { type: 'image/webp', lastModified: 0 })
        sampleFiles.add(file)
        return file
      }))
      if (!request.signal.aborted) addPhotos(samples)
    } catch {
      if (!request.signal.aborted) setError('Sample photos could not be loaded. Please try again.')
    } finally {
      if (sampleRequest.current === request) {
        sampleRequest.current = null
        setLoadingSamples(false)
      }
    }
  }

  function addPhotos(incoming: File[]) {
    if (!incoming.length) return
    const unique = incoming.filter((file, index) => !files.concat(incoming.slice(0, index)).some(existing => samePhoto(existing, file)))
    if (!unique.length) { setError('This photo is already added.'); return }
    if (unique.some(file => !['image/jpeg', 'image/png', 'image/webp'].includes(file.type))) {
      setError('Choose JPG, PNG or WebP images.'); return
    }
    if (unique.some(file => file.size > 10 * 1024 * 1024)) { setError('Each photo must be 10 MB or smaller.'); return }
    if (files.length + unique.length > 10) { setError('Choose up to 10 photos. Remove a photo to add another.'); return }
    setError(unique.length < incoming.length ? 'Some photos were already added.' : '')
    setSelected(unique[0])
    onChange([...files, ...unique])
  }

  function removePhoto() {
    setSelected(files[activeIndex + 1] ?? files[activeIndex - 1] ?? null)
    onChange(files.filter(file => file !== active))
    setBrokenFiles(previous => {
      const next = new Set(previous)
      next.delete(active)
      return next
    })
    setError('')
  }

  function select(file: File) {
    setError('')
    setSelected(file)
  }

  return { files, active, activeIndex, select, loadingSamples, missingSamples, addSamplePhotos, addPhotos,
    removePhoto, visibleError, brokenFiles, reportBroken: (file: File) => {
      setBrokenFiles(previous => previous.has(file) ? previous : new Set(previous).add(file))
    } }
}
