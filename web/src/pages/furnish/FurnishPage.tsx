import PlanPage from '../plan/PlanPage'
import type { RoomDraft } from '../plan/model/room'
import type { Pick } from '../picks/picks'

import { isMockFurniture, type MockFurniture } from './mocks'

type Props = {
  room: RoomDraft; onChange: (room: RoomDraft) => void; picks: Pick[]; photos: File[]
  mocks: MockFurniture; onMocksChange: (mocks: MockFurniture) => void
}

/** Mock pieces exist only in this preview; never add them to the measured room. */
export default function FurnishPage({ room, onChange, picks, photos, mocks, onMocksChange }: Props) {
  const preview = { ...room, owned_items: [...room.owned_items, ...mocks.items] }
  function save(next: RoomDraft) {
    const items = next.owned_items.filter(item => isMockFurniture(item.id))
    // Keep pin identities for deleted items while Undo can restore them.
    onMocksChange({ items, pins: mocks.pins })
    onChange({ ...next, owned_items: next.owned_items.filter(item => !isMockFurniture(item.id)) })
  }
  return <PlanPage room={preview} onChange={save} picks={picks} photos={photos} pins={mocks.pins}
    onPin={id => onMocksChange({ ...mocks, pins: mocks.pins.includes(id) ? mocks.pins.filter(pin => pin !== id) : [...mocks.pins, id] })} />
}
