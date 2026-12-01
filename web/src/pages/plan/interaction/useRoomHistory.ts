import { useState } from 'react'
import type { RoomDraft } from '../model/room'

type Direction = 'undo' | 'redo'

/** Store whole drafts so each gesture or field edit can be undone together. */
export function useRoomHistory(room: RoomDraft, onChange: (room: RoomDraft) => void, clearSelection: () => void) {
  const [past, setPast] = useState<RoomDraft[]>([])
  const [future, setFuture] = useState<RoomDraft[]>([])
  const [pending, setPending] = useState<Direction | null>(null)

  function save(next: RoomDraft) {
    setPast(previous => [...previous.slice(-49), room])
    setFuture([])
    onChange({ ...next, revision: room.revision + 1 })
  }

  function restore(direction: Direction, confirmed = false) {
    const source = direction === 'undo' ? past : future
    const next = source.at(-1)
    if (!next) return

    // History must also confirm when it would remove owned furniture.
    const removesFurniture = room.owned_items.some(item => !next.owned_items.some(other => other.id === item.id))
    if (removesFurniture && !confirmed) {
      setPending(direction)
      return
    }

    if (direction === 'undo') {
      setPast(past.slice(0, -1))
      setFuture([...future, room])
    } else {
      setFuture(future.slice(0, -1))
      setPast([...past, room])
    }
    onChange({ ...next, revision: room.revision + 1 })
    clearSelection()
    setPending(null)
  }

  function confirm() {
    if (pending) restore(pending, true)
  }

  return {
    save, restore, confirm, pending,
    cancel: () => setPending(null),
    canUndo: past.length > 0,
    canRedo: future.length > 0,
  }
}
