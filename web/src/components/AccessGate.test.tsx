import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterAll, afterEach, beforeAll, expect, test, vi } from 'vitest'
import { accessRequiredEvent } from '../api/access'
import { AccessGate } from './AccessGate'

// jsdom has no modal dialog support; the native element still holds the accessible content.
beforeAll(() => Object.defineProperty(HTMLDialogElement.prototype, 'showModal', {
  configurable: true, value(this: HTMLDialogElement) { this.setAttribute('open', '') },
}))
afterAll(() => { Reflect.deleteProperty(HTMLDialogElement.prototype, 'showModal') })
afterEach(() => { cleanup(); vi.unstubAllGlobals() })

const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

test('shows the app without a prompt when no password is configured', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => json({ required: false, granted: true })))
  render(<AccessGate><p>Room editor</p></AccessGate>)
  expect(await screen.findByText('Room editor')).toBeInTheDocument()
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
})

test('asks for the password, reports a wrong one and opens with the right one', async () => {
  const fetch = vi.fn(async (_path: string, init?: RequestInit) => {
    if (init?.method !== 'POST') return json({ required: true, granted: false })
    const { password } = JSON.parse(String(init.body)) as { password: string }
    return password === 'synthetic-pass' ? json({ required: true, granted: true }) : json({ detail: 'wrong' }, 401)
  })
  vi.stubGlobal('fetch', fetch)
  render(<AccessGate><p>Room editor</p></AccessGate>)
  // The field mounts before useDialog opens the native dialog in an effect.
  const dialog = await screen.findByRole('dialog', { name: 'Classroom access' })
  expect(dialog).toHaveAccessibleName('Classroom access')
  const field = screen.getByLabelText('Password')
  expect(screen.getByRole('button', { name: 'Continue', hidden: true })).toBeDisabled()

  fireEvent.change(field, { target: { value: 'guess' } })
  fireEvent.click(screen.getByRole('button', { name: 'Continue', hidden: true }))
  expect(await screen.findByText('That password is not correct.')).toBeInTheDocument()
  expect(field).toHaveAttribute('aria-invalid', 'true')

  fireEvent.change(field, { target: { value: 'synthetic-pass' } })
  fireEvent.click(screen.getByRole('button', { name: 'Continue', hidden: true }))
  await waitFor(() => expect(screen.queryByLabelText('Password')).not.toBeInTheDocument())
  expect(screen.getByText('Room editor')).toBeInTheDocument()
  expect(fetch).toHaveBeenLastCalledWith('/api/access', expect.objectContaining({ method: 'POST' }))
})

test('reopens the prompt when a later API call is refused, keeping the app mounted', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => json({ required: true, granted: true })))
  render(<AccessGate><p>Room editor</p></AccessGate>)
  expect(await screen.findByText('Room editor')).toBeInTheDocument()
  act(() => { window.dispatchEvent(new Event(accessRequiredEvent)) })
  expect(screen.getByLabelText('Password')).toBeInTheDocument()
  expect(screen.getByText('Room editor')).toBeInTheDocument()
})
