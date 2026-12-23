import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import { DesignSamples } from './DesignSamples'
import { designPrompt } from './designPrompt'
import { loadColorsCsv } from './exportColors'
import { designPresets } from './designPresets'

afterEach(() => { cleanup(); vi.restoreAllMocks(); vi.unstubAllGlobals() })

test('copies a usable design prompt and confirms completion', async () => {
  const writeText = vi.fn().mockResolvedValue(undefined)
  vi.stubGlobal('navigator', { clipboard: { writeText } })
  render(<DesignSamples onChoose={vi.fn()} />)
  fireEvent.click(screen.getByRole('button', { name: 'Tell your agent to come up with a design' }))
  expect(await screen.findByText('Prompt copied — paste it into your agent.')).toBeInTheDocument()
  expect(writeText).toHaveBeenCalledWith(designPrompt())
  const example = designPrompt().split('This is a valid, importable example you can adapt:\n')[1].split('\nTo use the result:')[0]
  expect(loadColorsCsv(example)).toMatchObject({ design: 'oaklight', colors: designPresets.find(preset => preset.id === 'oaklight')!.colors })
})

test('offers selectable prompt text if clipboard access fails', async () => {
  vi.stubGlobal('navigator', { clipboard: { writeText: vi.fn().mockRejectedValue(new Error('Denied')) } })
  render(<DesignSamples onChoose={vi.fn()} />)
  fireEvent.click(screen.getByRole('button', { name: 'Tell your agent to come up with a design' }))
  expect(await screen.findByRole('textbox', { name: 'Design prompt to copy' })).toHaveValue(designPrompt())
  expect(screen.queryByText('Prompt copied — paste it into your agent.')).not.toBeInTheDocument()
})

test('each sample downloads its own loadable CSV without applying it', async () => {
  const blobs: Blob[] = []
  const filenames: string[] = []
  vi.stubGlobal('URL', { createObjectURL: (blob: Blob) => { blobs.push(blob); return 'blob:sample' }, revokeObjectURL: vi.fn() })
  vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(function (this: HTMLAnchorElement) { filenames.push(this.download) })
  const onChoose = vi.fn()
  render(<DesignSamples onChoose={onChoose} />)
  for (const preset of designPresets) fireEvent.click(screen.getByRole('button', { name: `Download ${preset.name} CSV` }))
  expect(filenames).toEqual(designPresets.map(preset => `roomcraft-${preset.id}.csv`))
  expect(blobs).toHaveLength(designPresets.length)
  for (const [index, blob] of blobs.entries()) {
    const text = await new Promise<string>((resolve, reject) => {
      const reader = new FileReader()
      reader.onload = () => resolve(String(reader.result))
      reader.onerror = reject
      reader.readAsText(blob)
    })
    expect(loadColorsCsv(text)).toMatchObject({ design: designPresets[index].id, colors: designPresets[index].colors })
  }
  expect(onChoose).not.toHaveBeenCalled()
})

test('InCallDesigns exposes the active look and applies a different layout', () => {
  const onChoose = vi.fn()
  render(<DesignSamples active="incall-trace" onChoose={onChoose} />)
  expect(screen.getByRole('heading', { name: 'InCallDesigns' })).toBeVisible()
  expect(screen.getByRole('button', { name: 'Apply Trace design', pressed: true })).toBeVisible()
  for (const name of ['Stack', 'Dock', 'Float', 'Shelf', 'Vista', 'Focus']) expect(screen.getByRole('button', { name: `Apply ${name} design` })).toBeVisible()
  fireEvent.click(screen.getByRole('button', { name: 'Apply Stack design' }))
  expect(onChoose).toHaveBeenCalledWith('incall-stack')
})
