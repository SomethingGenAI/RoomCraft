import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import App from './App.tsx'

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

test('shows API and database status from /api/health', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ json: async () => ({ status: 'ok', database: 'ok' }) }))
  render(<App />)
  expect(await screen.findByText('Database: ok')).toBeInTheDocument()
  expect(screen.getByText(/API:/)).toHaveTextContent('API: ok')
})

test('reports an unreachable API', async () => {
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('offline')))
  render(<App />)
  expect(await screen.findByText('API: unreachable')).toBeInTheDocument()
})
