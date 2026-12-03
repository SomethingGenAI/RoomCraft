/// <reference types="node" />
import { readFileSync } from 'node:fs'
import { useState } from 'react'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import PhotosPage from './PhotosPage'

const revokeUrl = vi.fn()
let nextUrl = 0

beforeEach(() => {
  vi.clearAllMocks()
  vi.stubGlobal('URL', class extends URL {
    static createObjectURL() { return `blob:photo-${nextUrl++}` }
    static revokeObjectURL = revokeUrl
  })
})
afterEach(() => { cleanup(); vi.unstubAllGlobals() })

function renderPhotos(initial: File[] = []) {
  function Flow() {
    const [files, setFiles] = useState(initial)
    const [visible, setVisible] = useState(true)
    return visible ? <PhotosPage files={files} onChange={setFiles} onSkip={() => setVisible(false)} /> :
      <button onClick={() => setVisible(true)}>Back to photos</button>
  }
  render(<Flow />)
}

function jpg(name: string) {
  return new File(['photo'], name, { type: 'image/jpeg', lastModified: 1 })
}

test('R1: image errors follow the broken photo and clear when it is removed', () => {
  const broken = jpg('broken.jpg')
  renderPhotos([broken, jpg('working.jpg')])
  fireEvent.error(screen.getByRole('img', { name: 'Room photo: broken.jpg' }))
  expect(screen.getByRole('alert')).toHaveTextContent('This image could not be opened')
  fireEvent.click(screen.getByRole('button', { name: 'Next photo' }))
  expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Previous photo' }))
  expect(screen.getByRole('alert')).toHaveTextContent('This image could not be opened')
  fireEvent.click(screen.getByRole('button', { name: 'View photo 2: working.jpg' }))
  expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'View photo 1: broken.jpg' }))
  fireEvent.click(screen.getByRole('button', { name: 'Remove photo' }))
  fireEvent.change(screen.getByLabelText('Upload room photos'), { target: { files: [broken] } })
  expect(screen.getByRole('img', { name: 'Room photo: broken.jpg' })).toBeInTheDocument()
  expect(screen.queryByRole('alert')).not.toBeInTheDocument()
})

test('R2: file type and size errors take precedence over the count limit', () => {
  renderPhotos()
  const input = screen.getByLabelText('Upload room photos')
  const svgFiles = Array.from({ length: 11 }, (_, i) => new File(['svg'], `${i}.svg`, { type: 'image/svg+xml' }))
  fireEvent.change(input, { target: { files: svgFiles } })
  expect(screen.getByRole('alert')).toHaveTextContent('Choose JPG, PNG or WebP images.')
  const largeFiles = Array.from({ length: 11 }, (_, i) => jpg(`${i}.jpg`))
  largeFiles.forEach(file => Object.defineProperty(file, 'size', { value: 10 * 1024 * 1024 + 1 }))
  fireEvent.change(input, { target: { files: largeFiles } })
  expect(screen.getByRole('alert')).toHaveTextContent('Each photo must be 10 MB or smaller.')
  fireEvent.change(input, { target: { files: Array.from({ length: 11 }, (_, i) => jpg(`${i}.jpg`)) } })
  expect(screen.getByRole('alert')).toHaveTextContent('Choose up to 10 photos.')
})

test('R3: duplicate file metadata is skipped within and across selections', () => {
  renderPhotos([jpg('room.jpg')])
  const input = screen.getByLabelText('Upload room photos')
  fireEvent.change(input, { target: { files: Array.from({ length: 11 }, () => jpg('room.jpg')) } })
  expect(screen.getByRole('alert')).toHaveTextContent('This photo is already added.')
  expect(screen.getAllByRole('button', { name: /^View photo/ })).toHaveLength(1)
  fireEvent.change(input, { target: { files: [jpg('room.jpg'), jpg('window.jpg'), jpg('window.jpg')] } })
  expect(screen.getAllByRole('button', { name: /^View photo/ })).toHaveLength(2)
  expect(screen.getByRole('alert')).toHaveTextContent(/already added/)
  const changed = new File(['new photo'], 'room.jpg', { type: 'image/jpeg', lastModified: 2 })
  fireEvent.change(input, { target: { files: [changed] } })
  expect(screen.getAllByRole('button', { name: /^View photo/ })).toHaveLength(3)
})

test('R4: user files cannot impersonate samples, and sample identity survives navigation', async () => {
  const userFile = new File(['user photo'], 'sample-window.webp', { type: 'image/webp', lastModified: 0 })
  const fetchSamples = vi.fn().mockResolvedValue({ ok: true, blob: async () => new Blob(['original sample']) })
  vi.stubGlobal('fetch', fetchSamples)
  renderPhotos([userFile])
  fireEvent.click(screen.getByRole('button', { name: 'Use sample photos' }))
  expect(await screen.findByRole('button', { name: 'Sample photos added' })).toBeDisabled()
  expect(fetchSamples).toHaveBeenCalledTimes(4)
  expect(fetchSamples).toHaveBeenCalledWith('/sample-room/window.webp', expect.anything())
  expect(screen.getAllByRole('button', { name: /^View photo/ })).toHaveLength(5)
  fireEvent.click(screen.getByRole('button', { name: /Skip photos for now/ }))
  fireEvent.click(screen.getByRole('button', { name: 'Back to photos' }))
  expect(screen.getByRole('button', { name: 'Sample photos added' })).toBeDisabled()
})

test('R5: removing an earlier photo keeps later thumbnail URLs unchanged', () => {
  renderPhotos([jpg('first.jpg'), jpg('second.jpg'), jpg('third.jpg')])
  const second = screen.getByRole('button', { name: 'View photo 2: second.jpg' }).querySelector('img')!
  const third = screen.getByRole('button', { name: 'View photo 3: third.jpg' }).querySelector('img')!
  const secondUrl = second.getAttribute('src')
  const thirdUrl = third.getAttribute('src')
  revokeUrl.mockClear()
  fireEvent.click(screen.getByRole('button', { name: 'Remove photo' }))
  expect(screen.getByRole('button', { name: 'View photo 1: second.jpg' }).querySelector('img')).toBe(second)
  expect(second).toHaveAttribute('src', secondUrl)
  expect(third).toHaveAttribute('src', thirdUrl)
  expect(revokeUrl).not.toHaveBeenCalledWith(secondUrl)
  expect(revokeUrl).not.toHaveBeenCalledWith(thirdUrl)
})

test('R6: photo styles are UTF-8 without a byte order mark', () => {
  const bytes = readFileSync('src/pages/photos/photos.css')
  expect([...bytes.subarray(0, 3)]).not.toEqual([0xef, 0xbb, 0xbf])
})

test('clears drag highlighting when a drop is ignored during sample loading', () => {
  vi.stubGlobal('fetch', vi.fn(() => new Promise(() => {})))
  renderPhotos()
  fireEvent.click(screen.getByRole('button', { name: 'Use sample photos' }))
  expect(screen.getByRole('button', { name: 'Loading sample photos…' })).toBeDisabled()
  const dropZone = screen.getByLabelText('Upload room photos').closest('label')!
  fireEvent.dragOver(dropZone)
  expect(dropZone).toHaveClass('is-over')
  fireEvent.drop(dropZone, { dataTransfer: { files: [jpg('ignored.jpg')] } })
  expect(dropZone).not.toHaveClass('is-over')
  expect(screen.queryByRole('img', { name: 'Room photo: ignored.jpg' })).not.toBeInTheDocument()
})

test('selects the next neighbour on removal, or the previous one at the end', () => {
  renderPhotos([jpg('first.jpg'), jpg('second.jpg'), jpg('third.jpg')])
  fireEvent.click(screen.getByRole('button', { name: 'View photo 2: second.jpg' }))
  fireEvent.click(screen.getByRole('button', { name: 'Remove photo' }))
  expect(screen.getByRole('img', { name: 'Room photo: third.jpg' })).toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Remove photo' }))
  expect(screen.getByRole('img', { name: 'Room photo: first.jpg' })).toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Remove photo' }))
  expect(screen.getByText('A little perspective on your space')).toBeInTheDocument()
})

test('uses asynchronous decoding for the preview and thumbnails', () => {
  renderPhotos([jpg('room.jpg')])
  expect(screen.getByRole('img', { name: 'Room photo: room.jpg' })).toHaveAttribute('decoding', 'async')
  expect(screen.getByRole('button', { name: 'View photo 1: room.jpg' }).querySelector('img')).toHaveAttribute('decoding', 'async')
})
