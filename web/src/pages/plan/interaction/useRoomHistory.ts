import { useState } from 'react'
import type { RoomDraft } from '../model/room'

type Direction = 'undo' | 'redo'
type History = { key: string; past: RoomDraft[]; future: RoomDraft[]; pending: Direction | null }

/** A history belongs to its exact saved revision; external edits invalidate it. */
export function useRoomHistory(room: RoomDraft, onChange: (room: RoomDraft) => void, clearSelection: () => void, accept: (next: RoomDraft) => boolean = () => true, trackRevision = true) {
  const keyOf = (value: RoomDraft) => trackRevision ? `${value.id}:${value.revision}` : JSON.stringify({ ...value, revision: 0 })
  const key = keyOf(room)
  const [stored, setStored] = useState<History>({ key, past: [], future: [], pending: null })
  const current: History = stored.key === key ? stored : { key, past: [], future: [], pending: null }
  const { past, future, pending } = current

  function save(next: RoomDraft) {
    const revision = room.revision + 1
    setStored({ key: keyOf({ ...next, revision }), past: [...past.slice(-49), room], future: [], pending: null })
    onChange({ ...next, revision })
  }

  function restore(direction: Direction, confirmed = false) {
    const source = direction === 'undo' ? past : future
    const next = source.at(-1)
    if (!next || !accept(next)) return
    const removesFurniture = room.owned_items.some(item => !next.owned_items.some(other => other.id === item.id))
    if (removesFurniture && !confirmed) {
      setStored({ ...current, pending: direction })
      return
    }
    const revision = room.revision + 1
    setStored({
      key: keyOf({ ...next, revision }), pending: null,
      past: direction === 'undo' ? past.slice(0, -1) : [...past.slice(-49), room],
      future: direction === 'undo' ? [...future.slice(-49), room] : future.slice(0, -1),
    })
    onChange({ ...next, revision })
    clearSelection()
  }

  return {
    save, restore, pending,
    confirm: () => { if (pending) restore(pending, true) },
    cancel: () => setStored({ ...current, pending: null }),
    canUndo: past.length > 0, canRedo: future.length > 0,
  }
}
