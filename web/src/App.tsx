import { useEffect, useState } from 'react'

type Health = { status: string; database: string }

// Placeholder page: only proves web → api → database is wired. No design decisions here.
export default function App() {
  const [health, setHealth] = useState<Health | 'unreachable' | null>(null)

  useEffect(() => {
    fetch('/api/health')
      .then((r) => r.json() as Promise<Health>)
      .then(setHealth)
      .catch(() => setHealth('unreachable'))
  }, [])

  return (
    <main className="p-4">
      <h1>RoomCraft</h1>
      <p>
        API:{' '}
        {health === null ? 'checking…' : health === 'unreachable' ? 'unreachable' : health.status}
      </p>
      {health !== null && health !== 'unreachable' && <p>Database: {health.database}</p>}
    </main>
  )
}
