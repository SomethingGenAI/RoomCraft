import { useEffect, useState, useSyncExternalStore } from 'react'
import { deleteSavedRoom, hasSavedRoom, readSavedRoom, SAVED_ROOM_KEY, writeSavedRoom, type SavedRoom } from './savedRoom'

/** Browsers send this event to the other tabs; a null key means all storage was cleared. */
function subscribe(changed: () => void) {
  const listener = (event: StorageEvent) => { if (event.key === null || event.key === SAVED_ROOM_KEY) changed() }
  window.addEventListener('storage', listener)
  return () => window.removeEventListener('storage', listener)
}

/** Saving starts only through start() or resume(), and stops everywhere on deletion. */
export function useSavedRoom(current: SavedRoom | null) {
  // Discard unusable data once; afterwards the stored record itself says whether a room exists.
  useState(readSavedRoom)
  const exists = useSyncExternalStore(subscribe, hasSavedRoom)
  const [agreed, setAgreed] = useState(false)
  const [error, setError] = useState('')
  const saving = agreed && exists
  const content = current && JSON.stringify(current)

  useEffect(() => {
    // The browser reports a refused write only while writing.
    // eslint-disable-next-line react/set-state-in-effect
    if (saving && content) setError(writeSavedRoom(JSON.parse(content) as SavedRoom) ? '' : 'Latest changes could not be saved.')
  }, [saving, content])

  // Deleting in another tab also ends this tab's permission to save.
  useEffect(() => subscribe(() => { if (!hasSavedRoom()) setAgreed(false) }), [])

  function start() {
    if (!current) return
    const saved = writeSavedRoom(current)
    setError(saved ? '' : 'This browser did not allow saving.')
    if (saved) setAgreed(true)
  }
  function resume(): SavedRoom | null {
    const saved = readSavedRoom()
    setAgreed(!!saved)
    setError(saved ? '' : 'The saved room could not be opened.')
    return saved
  }
  /** A replacement room needs its own consent; until then the saved room stays as it is. */
  function pause() { setAgreed(false); setError('') }
  function remove() {
    const removed = deleteSavedRoom()
    setError(removed ? '' : 'The saved room could not be deleted. Clear this site’s data in your browser settings.')
    if (removed) setAgreed(false)
  }
  return { exists, saving, error, start, resume, pause, remove }
}
