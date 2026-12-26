import { useEffect, useEffectEvent, useLayoutEffect, useMemo, useRef, useState } from 'react'
import type { CatalogueProductView as Product } from '../../../schema/ts/roomcraft'
import { furnitureOnly } from '../api/fulfilment'
import { useCataloguePicks } from '../api/useCataloguePicks'
import { useFurnishing } from '../api/useFurnishing'
import { ConfirmDialog } from '../components/ConfirmDialog'
import { RoomCraftBrand } from '../components/RoomCraftBrand'
import { previewRoom, shiftedPieces, type CataloguePiece } from '../pages/furnish/cataloguePreview'
import { furnishIssue } from '../pages/furnish/draftRules'
import { chatPins } from '../pages/furnish/chatPins'
import { compatibleVariants, euro } from '../pages/furnish/products'
import { budgetCents, emptyWishes, MAX_WISH_LENGTH, type WishesDraft } from '../pages/ideas/wishes'
import { Wishes } from './Wishes'
import { PlanIcon } from '../pages/plan/components/PlanIcon'
import { removeRoomElement, roomElementList } from '../pages/plan/model/elements'
import { newElementId, roomSize, type RoomDraft } from '../pages/plan/model/room'
import { createRoom } from '../pages/plan/model/sample'
import { placementProblem, spaceDescription } from './space'
import { Palette, type PaletteProps } from './Palette'
import { PlanCanvas } from './PlanCanvas'
import type { Drop } from './RoomPalette'
import { withDrop } from './roomEditing'
import { RoomTools } from './RoomTools'
import { References } from './References'
import { Browse, Compare, Finishes, ProductDetails, ProductRow } from './Products'
import { Review } from './Review'
import { canShop } from './shopping'
import { estimateDelivery } from './delivery'
import { briefInputs, measuredSize, type BriefInputs } from './brief'
import { alternatives } from './alternatives'
import { atWall, backToWall, insertPiece, lowerPrice, replacement, requiredPick, simpleEdit, turnInside } from './edits'
import './studio.css'

type Panel = 'Room'|'Wishes'|'Furniture'|'Shop'|'Browse'|'Swap'
type History = {room:RoomDraft; pieces:CataloguePiece[]; pins:string[]}

function starter() {
  const room=createRoom(false)
  room.openings=[
    {id:'daylight',kind:'window',wall:0,offset_cm:68,width_cm:120,sill_height_cm:95},
  ]
  room.window_clearance_depths={daylight:0}
  return room
}

function SpaceNote({ room, id }: { room: RoomDraft; id: string }) {
  const hint = spaceDescription(room,id)
  return hint ? <p className="rc-space-note">{hint}</p> : null
}

function Elapsed() {
  const [seconds,setSeconds]=useState(0)
  useEffect(()=>{
    const start=Date.now()
    const timer=setInterval(()=>setSeconds(Math.floor((Date.now()-start)/1000)),1000)
    return ()=>clearInterval(timer)
  },[])
  return <span aria-hidden> · {seconds}s</span>
}

/** Leave both lines outside the drawing. Long explanations are available
 * on demand without covering a handle or changing the scale mid-drag. */
function PlanStatus({message, warning, pending}: {message: string; warning: boolean; pending: boolean}) {
  const label = useRef<HTMLSpanElement>(null)
  const dialog = useRef<HTMLDialogElement>(null)
  const [long, setLong] = useState(false)
  useLayoutEffect(() => {
    const el = label.current!
    const row = el.closest<HTMLElement>('.rc-status')!
    const measure = () => {
      // Measure at full width even when the previous message needed a button.
      row.classList.add('rc-measuring')
      setLong(el.scrollHeight > el.clientHeight + 1)
      row.classList.remove('rc-measuring')
    }
    measure()
    if (!window.ResizeObserver) return
    const observer = new ResizeObserver(measure)
    observer.observe(row)
    return () => observer.disconnect()
  }, [message])
  return <>
    <div className="rc-status" data-warning={warning}>
      <span role="status"><span ref={label}>{message}{pending && <Elapsed/>}</span></span>
      {long && <button aria-label="Show full message" onClick={() => dialog.current?.showModal()}>More</button>}
    </div>
    {long && <dialog ref={dialog} className="confirm-dialog" aria-labelledby="rc-feedback-title">
      <h2 id="rc-feedback-title">Room feedback</h2>
      <p>{message}</p>
      <div><button className="confirm-cancel" onClick={() => dialog.current?.close()}>Close</button></div>
    </dialog>}
  </>
}

export default function Studio({ onHome, palette }: { onHome?: () => void; palette?: PaletteProps }) {
  const [room, setRoom] = useState(starter)
  const [wishes, setWishes] = useState<WishesDraft>(() => ({...emptyWishes(), budget: '750'}))
  const [panel, setPanel] = useState<Panel>('Room')
  const [selected, setSelected] = useState('')
  const [compare, setCompare] = useState('')
  const body = useRef<HTMLFieldSetElement>(null)
  const fromRow = useRef<HTMLElement | null>(null)
  const comparing = !!compare
  useLayoutEffect(() => {
    if (comparing) {
      if (body.current) body.current.scrollTop = 0
      body.current?.querySelector('button')?.focus({ preventScroll: true })
    } else if (fromRow.current?.isConnected) {
      fromRow.current.focus()
      fromRow.current.scrollIntoView?.({ block: 'center' })
    }
    if (!comparing) fromRow.current = null
  }, [comparing])
  const search = useRef<AbortController | null>(null)
  const [suggestion, setSuggestion] = useState<{ pending: boolean; cheaper: boolean; passed: Product[]; problem?: string }>()
  useEffect(() => () => search.current?.abort(), [])
  const [request, setRequest] = useState('')
  const [brief, setBrief] = useState<BriefInputs>()
  const confirmed = useRef('')
  const [notice, setNotice] = useState('')
  const [history, setHistory] = useState<History[]>([])
  const [localCool, setLocalCool] = useState(false)
  const { cool, setCool } = palette ?? { cool: localCool, setCool: setLocalCool }
  const [planning, setPlanning] = useState(false)
  const [finding, setFinding] = useState(false)
  const [confirm, setConfirm] = useState<'redesign'|'undo'|'reset'>()
  const [collapsed, setCollapsed] = useState(false)
  const floor = useRef<SVGSVGElement>(null)
  const [drop, setDrop] = useState<Drop>()
  const [removing, setRemoving] = useState<string>()
  const [dragMessage, setDragMessage] = useState<string>()
  const dragging = dragMessage !== undefined || !!drop
  const [editingSize, setEditingSize] = useState(false)
  const [photoSession, setPhotoSession] = useState(0)

  // Rank only when Style match opens. Typing should not start paid requests.
  const [ranking, setRanking] = useState(wishes)
  const catalogue = useCataloguePicks(ranking, true, 'deck', furnitureOnly)
  const products = useMemo(() => catalogue.catalogue?.products ?? [], [catalogue.catalogue])
  const product = (id?: string) => products.find(p => p.facts.product_id === id)
  const planner = useFurnishing(
    // Loading a new page of photos does not change the votes or the verified room.
    room, wishes, catalogue.catalogue, catalogue.feedback, catalogue.feedback.length,
    catalogue.feedback.filter(v => v.vote === 'like').slice(-8).map(v => v.product_id), furnitureOnly,
  )
  const { pieces, pins, response } = planner
  const pending = planner.pending || finding
  const scene = useMemo(() => previewRoom(
    {...room, owned_items: planner.ownedItems}, pieces, products,
    response?.plan, catalogue.catalogue?.catalogue_snapshot,
  ), [room, planner.ownedItems, pieces, products, response?.plan, catalogue.catalogue?.catalogue_snapshot])
  const finishes = new Map(pieces.map(p => [p.id, product(p.product_id)]))
  const owned = roomElementList(room).find(x => x.id === selected)
  const piece = pieces.find(p => p.id === selected)
  const active = product(piece?.product_id)
  const anchored = active?.planning_snapshot?.wall_anchoring?.side === 'back'
  const option = product(compare)
  const pinned = pins.includes(selected)
  function isRequired(id: string) {
    const choice = pieces.find(p => p.id === id)
    return response?.plan?.items.some(item => item.id === id && item.source === 'catalogue' &&
      item.role === 'must_have' && requiredPick(choice?.manuallyAdded, product(item.product_id)?.facts.category, planner.required))
  }
  const required = isRequired(selected)
  const [width, depth] = roomSize(room)
  const badSlope = room.sloped_zones.some(z => z.low_height_cm >= room.ceiling_height_cm || z.full_height_at_cm > (z.wall % 2 ? width : depth))
  // A conflict between purchases is a draft problem. It must not block a
  // redesign that can move them away. Only fixed measurements block planning.
  const measurementIssue = useMemo(() => placementProblem({...room,
    owned_items:room.owned_items.filter(i => i.mode === 'fixed')},selected),[room,selected])
  const conflict = useMemo(() => placementProblem(scene,selected,pins), [scene,selected,pins])
  const issue = measurementIssue || (badSlope ? 'Review the sloped ceilings after changing room dimensions.' : '')
  const shop = !dragging && !editingSize && canShop(response)
  const estimate = shop && response ? estimateDelivery(response, products) : null
  const budget = budgetCents(wishes.budget)
  const subtotal = pieces.reduce((n,p) => n + (product(p.product_id)?.facts.merchandise_cents ?? 0), 0)
  const total = response?.total_cents ?? subtotal
  // During the manual check the draft already includes the candidate.
  const previewTotal = !option ? null : planner.pending ? subtotal :
    subtotal + option.facts.merchandise_cents - (active?.facts.merchandise_cents ?? 0)
  const busy = pending || catalogue.loading
  const applyWishes = planner.needsInterpretation || planner.preferencesChanged
  const canPlan = !busy && !editingSize && !dragging && !issue && !!budget && !!catalogue.catalogue

  function open(next: Panel, id = '', showInspector = true) {
    if (editingSize && next === 'Room' && !id) return
    search.current?.abort()
    setSuggestion(undefined)
    if (showInspector) setCollapsed(false)
    setCompare('')
    setSelected(id)
    setPanel(next)
    setNotice('')
    setEditingSize(false)
  }

  function select(id: string) {
    // Resizing the canvas on pointer-down would shift the piece under the cursor.
    if (id) open(pieces.some(item => item.id === id) ? 'Furniture' : 'Room', id, false)
    else open(panel === 'Room' ? 'Room' : 'Furniture', '', false)
  }

  function remember() {
    setHistory(old => [...old.slice(-29), {room, pieces, pins}])
  }

  function save(next: RoomDraft) {
    remember()
    setEditingSize(false)
    setRoom({...next, revision: room.revision + 1})
    setNotice('')
  }

  function resize(next: RoomDraft, draggedWall?: number) {
    if (busy || editingSize || pins.length) return
    const [w,d] = roomSize(next)
    if (w === width && d === depth) return
    const measured = measuredSize(room,w,d,draggedWall)
    const shifted = shiftedPieces(room,measured,pieces)
    if (shifted?.length) planner.invalidate(shifted)
    save(measured)
  }

  function add(drop: Drop) {
    if (busy || editingSize || pins.length) return
    save(drop.room)
    select(drop.id)
    requestAnimationFrame(() => floor.current?.querySelector<SVGElement>('[aria-pressed="true"]')?.focus({preventScroll:true}))
  }

  function remove(id: string, confirmed = false, chatLocks?: string[]) {
    if (busy || dragging || editingSize) return
    if (pieces.some(p => p.id === id)) {
      if ((chatLocks ?? pins).includes(id)) return setNotice('Unpin this piece before removing it.')
      if (isRequired(id))
        return setNotice('This piece is required. Swap it or change your must-haves under Wishes.')
      submit(pieces.filter(p => p.id !== id), chatLocks, !!chatLocks)
      return
    }
    if (pins.length) return setNotice('Unpin furniture before editing the room.')
    if (!roomElementList(room).some(element => element.id === id)) return
    if (!confirmed && room.owned_items.some(item => item.id === id)) return setRemoving(id)
    setRemoving(undefined)
    save(removeRoomElement(room, id))
    open('Room', '', false)
  }

  function undo(confirmedRemoval = false) {
    const last = history.at(-1)
    if (!last || pending) return
    const removesOwned = room.owned_items.some(item => !last.room.owned_items.some(p => p.id === item.id))
    if (removesOwned && !confirmedRemoval) return setConfirm('undo')
    setConfirm(undefined)
    setHistory(history.slice(0,-1))
    open(last.room === room ? 'Furniture' : 'Room')
    if (last.room !== room) setRoom({...last.room, revision: room.revision + 1})
    if (!last.pieces.length && pieces.length) planner.reset()
    else if (last.pieces.length) planner.draft(last.pieces, last.pins)
  }

  function submit(next: CataloguePiece[], locks = pins, fromChat = false) {
    const changed = previewRoom({...room, owned_items: planner.ownedItems}, next, products)
    const edited = next.find(p => !pieces.some(old => old.id === p.id)) ?? next.find(p => p.id === selected)
    const error = placementProblem(changed, edited?.id, locks) || furnishIssue(scene, changed, pins)
    if (error) {
      setNotice('Change rejected. ' + error)
      return
    }
    setNotice('')
    planner.draft(next, locks, () => {
      remember()
      if (fromChat) setRequest('')
      open('Furniture', edited?.id, false)
    })
  }

  function commit(draft: RoomDraft, id: string) {
    const moved = draft.owned_items.find(x => x.id === id)
    if (pieces.some(item => item.id === id)) {
      const placement = moved?.placement
      if (placement) submit(pieces.map(p => p.id === id ? {...p, placement} : p))
      return
    }
    if (pins.length) {
      setNotice('Unpin furniture before changing the room or an owned piece.')
      return
    }
    // Never copy catalogue overlays or incidental solver poses into the measured room.
    save({...draft, owned_items: room.owned_items.map(p => p.id === id && moved ? moved : p)})
  }

  function applyProduct(q: Product) {
    const f = q.facts
    if (panel === 'Swap' && piece) {
      if (pinned || !active || active.facts.category !== f.category) return
      const next = replacement(scene, piece, q)
      if (!next) return setNotice('That piece is too large for this position. Choose a smaller one.')
      submit(pieces.map(p => p.id === piece.id ? next : p))
      return
    }
    const addition = placedProduct(q)
    if (addition) submit([...pieces,addition])
    else setNotice('This piece needs a clear stretch of wall. Try a narrower piece or move another item.')
  }

  function placedProduct(q: Product): CataloguePiece | undefined {
    const f = q.facts
    const anchor = q.planning_snapshot?.wall_anchoring
    const preferWall = anchor || ['bed','desk','sofa','wardrobe','shelf'].includes(f.category)
    let placement = preferWall ? backToWall(scene, q) : undefined
    if (!placement && anchor) return
    if (!placement) placement = insertPiece(scene, {
      name: 'product', width: f.width_cm, depth: f.depth_cm, height: f.height_cm,
    }).room.owned_items.at(-1)?.placement ?? undefined
    if (placement) return {id: newElementId('catalogue_product'), product_id: f.product_id, placement, manuallyAdded: true}
  }

  function rankingFor(source: NonNullable<typeof catalogue.catalogue>, signal: AbortSignal) {
    return {source, signal, inRoom: pieces.map(p => p.product_id),
      style: [wishes.style, ...(planner.styleTags ?? []), wishes.message].join(' '),
      feedback: catalogue.feedback, revision: catalogue.preferenceRevision}
  }

  async function addFromChat(category: string, locks: string[]) {
    if (!catalogue.catalogue || !budget) return
    const controller = new AbortController()
    search.current = controller
    setFinding(true)
    try {
      const ranked = await alternatives({...rankingFor(catalogue.catalogue, controller.signal), category, available:budget-subtotal})
      if (controller.signal.aborted) return
      for (const product of ranked) {
        const addition = placedProduct(product)
        if (!addition) continue
        const next = [...pieces,addition]
        const layout = previewRoom({...room, owned_items:planner.ownedItems}, next, products)
        if (!placementProblem(layout,addition.id,locks)) {
          // One check commits both the pin request and the extra product.
          submit(next,locks,true)
          return
        }
      }
      setNotice('No matching piece could be added within budget without moving furniture. Try Browse furniture or change your wishes.')
    } catch {
      if (!controller.signal.aborted) setNotice('Catalogue search is unavailable. Try Browse furniture or retry the request.')
    } finally { setFinding(false) }
  }

  async function pickAnother(target: CataloguePiece, cheaper = false, skip?: Product) {
    const current = product(target.product_id)
    if (!current || !catalogue.catalogue || pins.includes(target.id) || !budget || pending) return
    const passed = skip ? [...(suggestion?.passed ?? []), skip] : cheaper ? [] : [current]
    open('Swap', target.id)
    const controller = new AbortController()
    search.current = controller
    setSuggestion({ pending: true, cheaper, passed })
    try {
      const ranked = await alternatives({
        ...rankingFor(catalogue.catalogue,controller.signal), current, cheaper, passed,
        available: budget - (subtotal - current.facts.merchandise_cents),
      })
      if (controller.signal.aborted) return
      const candidate = ranked.find(q => {
        const next = replacement(scene, target, q)
        if (!next) return false
        const draft = pieces.map(p => p.id === target.id ? next : p)
        const changed = previewRoom({...room, owned_items: planner.ownedItems}, draft, products)
        return !furnishIssue(scene, changed, pins) && !placementProblem(changed,target.id,pins)
      })
      if (candidate) {
        setCompare(candidate.facts.product_id)
        setSuggestion({ pending: false, cheaper, passed })
      } else {
        const sameSize = current.facts.category === 'bed' ? ' with the same listed mattress size' : ''
        const problem = 'No more ' + (cheaper ? 'lower-priced ' : '') + 'matches' + sameSize + ' for this spot. You can compare other options yourself.'
        setSuggestion({ pending: false, cheaper, passed, problem })
      }
    } catch {
      if (!controller.signal.aborted) setSuggestion({ pending: false, cheaper, passed,
        problem: 'Style search is unavailable. Try again or choose a replacement yourself.' })
    }
  }

  function preciseEdit(command: NonNullable<ReturnType<typeof simpleEdit>>, locks: string[]) {
    if (command.action === 'add') return addFromChat(command.category, locks)
    const matches = pieces.filter(p => product(p.product_id)?.facts.category === command.category)
    const hasOwned = room.owned_items.some(i => room.owned_item_info?.[i.id]?.category === command.category)
    const target = matches.find(p => p.id === selected) ?? (!hasOwned && matches.length === 1 ? matches[0] : undefined)
    if (!target) {
      setNotice(hasOwned && !matches.length
        ? 'Select your own piece to place it by hand or allow moving it.'
        : matches.length ? 'Select the piece you mean, then send the request again.' : 'There is no matching piece in this room.')
      return
    }
    open('Furniture', target.id)
    if (command.action === 'remove') return remove(target.id, false, locks)
    if (pins.includes(target.id)) {
      setNotice('Unpin this piece before changing it.')
      return
    }
    if (command.action === 'cheaper') {
      const cheaper = lowerPrice(product(target.product_id)!, products)
      if (!cheaper) {
        setNotice(command.category === 'bed'
          ? 'No cheaper bed with the same known mattress size. Use Swap to compare other sizes.'
          : 'No cheaper match in this catalogue.')
        return
      }
      void pickAnother(target, true)
    } else {
      const candidate = atWall(scene, target.id, command.action, pins)
      if (!candidate) {
        setNotice('I couldn’t place it on that wall without moving another piece.')
        return
      }
      commit(candidate, target.id)
    }
    setRequest('')
  }

  function send() {
    const text = request.trim()
    if (!text || busy || editingSize || dragging || issue) return
    const changes = briefInputs(text, room, wishes.budget)
    if (typeof changes === 'string') {
      setNotice(changes)
      return
    }
    if (changes) {
      if ((changes.width !== width || changes.depth !== depth) && pins.length) {
        setNotice('Unpin furniture before changing the room size.')
        return
      }
      setBrief(changes)
      return
    }
    void generate(text)
  }

  function acceptBrief(inputs: BriefInputs) {
    setBrief(undefined)
    setNotice('')
    if (inputs.width !== width || inputs.depth !== depth) {
      save(measuredSize(room, inputs.width, inputs.depth))
    }
    if (inputs.budget !== wishes.budget) setWishes({ ...wishes, budget: inputs.budget })
    confirmed.current = request.trim()
  }

  // The planner must see the confirmed measurements and limit in its identity.
  // Wait for that render instead of planning with values from the previous one.
  const submitConfirmed = useEffectEvent(() => {
    const text = confirmed.current
    confirmed.current = ''
    if (text && canPlan) void generate(text)
  })
  useEffect(() => { submitConfirmed() }, [room, wishes])

  async function generate(edit?: string, fresh = false) {
    if (!canPlan) return
    setNotice('')
    search.current?.abort()
    setSuggestion(undefined)
    const pin = edit && response?.plan ? chatPins(edit, response.plan, room, products, pins) : null
    if (pin?.error) return setNotice(pin.error)
    if (edit && response?.plan) {
      const command = simpleEdit(pin?.remaining ?? edit,products)
      if (command && (!pin || command.action === 'add' || command.action === 'remove')) {
        return preciseEdit(command, pin?.pins ?? pins)
      }
    }
    setPlanning(!pin || !!pin.remaining)
    const reply = await planner.generate(edit, fresh ? 'redesign' : 'standard')
    setPlanning(false)
    if (!reply) return
    if (reply.kind === 'assistant') {
      remember()
      setRequest('')
      open('Furniture')
    } else setNotice(reply.text.replaceAll('Ideas','Wishes').replace('choose Allow moving before generating','unpin before generating'))
  }

  function reset() {
    setConfirm(undefined)
    setPhotoSession(n => n+1)
    planner.reset()
    catalogue.reset()
    setHistory([])
    setRequest('')
    setRoom(createRoom(false))
    const blank = {...emptyWishes(), budget: '750'}
    setRanking(blank)
    setWishes(blank)
    open('Room')
  }

  function status() {
    if (drop) return placementProblem(withDrop(scene,drop),drop.id) || 'Release to add here.'
    if (dragging) return dragMessage || 'Preview only. Release to set the position.'
    if (editingSize) return 'Apply the new measurements to update your plan.'
    if (issue || notice) return issue || notice
    if (!budget) return 'Enter a positive budget under Wishes.'
    if (finding) return 'Finding a piece for the space and budget left…'
    if (pending) return planning ? 'Selecting furniture and checking the layout…' : 'Checking the current plan…'
    if (conflict && !response) return conflict
    if (response && option && !collapsed) return 'Preview only. Your current plan stays until the new piece passes checks.'
    if (response) return 'Fit and budget checked. Walking route unchecked.'
    if (pieces.length && applyWishes &&
        (planner.message.startsWith('Inputs changed') || planner.message.includes('Let AI choose'))) {
      return 'Draft only. Applying wishes may change unpinned furniture.'
    }
    if (planner.message.startsWith('Inputs changed')) {
      return pieces.length ? 'Draft only. Check your changes before reviewing costs.' : ''
    }
    return planner.message.replaceAll('Ideas','Wishes').replace('in Plan','under Room')
      .replace('Let AI choose','Furnish room').replace('Allow moving','Unpin')
  }

  const firstKind = pieces.map(p => product(p.product_id)?.facts.category)
    .find(kind => kind && ['bed','desk','chair','wardrobe','shelf'].includes(kind))
  const hint = firstKind ? `Try “Move the ${firstKind} left”` : pieces.length ? 'Ask for a change…' : 'Describe your ideal room…'

  function rotateSelected() {
    if (!piece?.placement || pinned) return
    if (!anchored || !active) return commit(turnInside(scene, selected, 1), selected)
    const current = piece.placement.rotation/90
    const next = [1,2,3].map(step => (current+step)%4)
    const placement = next.map(wall => backToWall(scene, active, selected, [wall])).find(Boolean)
    if (!placement) return setNotice('No other clear wall fits this piece.')
    submit(pieces.map(p => p.id === selected ? {...p,placement} : p))
  }

  function togglePin() {
    if (piece) submit(pieces, pinned ? pins.filter(id => id !== selected) : [...pins, selected])
  }

  function furniture(){
    if(piece&&active)return <>
      <button onClick={()=>open('Furniture')}><PlanIcon name="back"/>In this room</button>
      <ProductDetails product={active}/>
      <SpaceNote room={scene} id={selected}/>
      <div className="rc-pairs">
        <button disabled={pinned} onClick={rotateSelected}><PlanIcon name="rotateRight"/>{anchored?'Next wall':'Rotate'}</button>
        <button onClick={togglePin}>{pinned?'Unpin':'Pin in place'}</button>
        <button disabled={pinned} onClick={()=>open('Swap',selected)}>Swap</button>
        <button disabled={pinned || required} onClick={()=>remove(selected)}>Remove</button>
      </div>
      <button className="rc-soft rc-another" disabled={pinned || !budget || busy}
        onClick={() => void pickAnother(piece)}><PlanIcon name="spark"/>Pick another for me</button>
      {pinned && <p>Unpin this piece to move, swap or remove it.</p>}
      {anchored && !pinned && <p>Keep its back against a solid wall. Drag along the wall or choose Next wall.</p>}
      {!pinned && required && <p>This piece is required. Swap it or change your must-haves under Wishes.</p>}
      {compatibleVariants(active,products).length === 1
        ? <p>No other finish listed. Swap to compare similar products.</p>
        : <Finishes product={active} products={products} locked={pinned} choose={q => {
            open('Swap',selected)
            setCompare(q.facts.product_id)
          }}/>}
      <p>Illustration on plan · Drag to move or use arrow keys. Shift moves 10 cm.</p>
    </>
    return <>
      <button className="rc-soft" disabled={!catalogue.catalogue||busy} onClick={()=>open('Browse')}><PlanIcon name="plus"/>Browse furniture</button>
      {pieces.length===0&&<p>{response ? 'This plan uses your own furniture. Browse or ask for anything you want to add.' :
        'No purchases yet. Add a piece or ask RoomCraft to furnish the room.'}</p>}
      {pieces.map(item=>{
        const q=product(item.product_id)
        return q?<ProductRow product={q} key={item.id} pinned={pins.includes(item.id)} choose={()=>select(item.id)}/>:null
      })}
      {room.owned_items.map(item=><button className="rc-line" key={item.id} onClick={()=>select(item.id)}>{item.label}<small>Owned</small></button>)}
    </>
  }

  const reviewButton = <button className="rc-primary" aria-label="Review plan and costs"
    title={shop ? 'See measurements, prices, delivery estimates and product links' : 'Available after checking your plan'}
    disabled={!shop} onClick={() => open('Shop')}>Review<span> plan &amp; costs</span></button>

  // The next step always lives in one place. A wish may change the selection,
  // while a manual check must preserve every product and position.
  function nextAction() {
    if (pending || catalogue.loading) {
      return <button className="rc-primary" disabled>
        {finding ? 'Finding furniture…' : pending ? (planning ? 'Planning…' : 'Checking…') : 'Loading furniture…'}
      </button>
    }
    // Keep a single visible action even when the comparison is taller than
    // the phone panel. Hiding the panel always returns to the current plan.
    if (!collapsed && option) return <button className="rc-primary" disabled={active === option || pinned}
      onClick={() => applyProduct(option)}>{active ? 'Swap and check fit' : 'Add to room'}</button>
    if (!collapsed && panel === 'Shop' && shop) {
      return <button className="rc-primary" onClick={() => window.print()}>Print or save PDF</button>
    }
    if (response) return reviewButton
    if (!pieces.length) return <button className="rc-primary" disabled={!canPlan}
      onClick={() => void generate()}>{planner.ownedLayout ? 'Check existing layout' : 'Furnish room'}</button>
    return <button className="rc-primary" disabled={!canPlan || (!applyWishes && !!conflict)} onClick={() => {
      setNotice('')
      if (applyWishes) void generate()
      else planner.draft(pieces, pins)
    }}>{applyWishes ? 'Apply wishes' : 'Recheck placement'}</button>
  }

  return <div className={`rc-studio ${cool?'rc-cool':''} ${collapsed?'rc-focus':''}`}>
    <header className="rc-top">
      <RoomCraftBrand href="#welcome" title="Return to the welcome screen" onClick={event => {
        if (onHome) { event.preventDefault(); onHome() }
      }}/>
      <span>Studio</span>
      <button aria-label="New room" onClick={() => setConfirm('reset')} disabled={busy}><PlanIcon name="plus"/><span>New room</span></button>
      <Palette cool={cool} setCool={setCool}/>
      {collapsed ? nextAction() : pieces.length > 0 && <button className="rc-primary" aria-label="Redesign room"
        title="Create a different layout and keep pinned pieces in place"
        disabled={!canPlan} onClick={() => setConfirm('redesign')}>Redesign<span> room</span></button>}
    </header>
    <div className="rc-desk">
      <div className="rc-stage">
        <div className="rc-tools"><button aria-label="Undo" disabled={!history.length||busy||editingSize} onClick={() => undo()}><PlanIcon name="undo"/></button>
          <button aria-label="Edit room" onClick={()=>open('Room')}><PlanIcon name="floorplan"/><span>Edit room</span></button>
          <button aria-expanded={!collapsed} aria-controls="rc-panel" disabled={editingSize}
            aria-label={collapsed?'Show panel':'Hide panel'} title={collapsed?'Show panel':'Hide panel'}
            onClick={()=>setCollapsed(!collapsed)}><PlanIcon name="compare"/></button>
        </div>
        {collapsed && selected && !dragging && <div className="rc-selection" role="group" aria-label="Selected piece">
          <button onClick={()=>setCollapsed(false)}>{owned?.label ?? 'Details'}</button>
          {piece && <>
            <button disabled={busy || pinned} onClick={rotateSelected}><PlanIcon name="rotateRight"/>{anchored?'Next wall':'Rotate'}</button>
            <button disabled={busy} onClick={togglePin}>{pinned?'Unpin':'Pin'}</button>
            <button disabled={busy || pinned} onClick={()=>open('Swap',selected)}>Swap</button>
          </>}
        </div>}
        <PlanCanvas room={scene} selected={selected} pins={pins} busy={busy || editingSize} select={select} commit={commit} finishes={finishes} onDrag={(moving,message) => setDragMessage(moving ? message ?? '' : undefined)}
          floor={floor} drop={drop} remove={remove} resize={resize}/>
        <div className="rc-prompt">
          <PlanStatus message={status()} pending={pending} warning={!!(dragging ? dragMessage : issue || conflict || notice)}/>
          <form onSubmit={e => {e.preventDefault(); send()}}>
            <PlanIcon name="chat"/>
            <textarea aria-label="Ask RoomCraft" rows={1} disabled={busy} value={request}
              maxLength={MAX_WISH_LENGTH} onChange={e => setRequest(e.target.value)}
              onKeyDown={e => {
                if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
                  e.preventDefault()
                  send()
                }
              }} placeholder={hint}/>
            <button type="submit" className="rc-primary" disabled={!canPlan||!request.trim()} aria-label="Send request"><PlanIcon name="send"/></button>
          </form>
        </div>
      </div>
      <aside className="rc-panel" id="rc-panel" hidden={collapsed}>
        <div className="rc-heading">
          <h1>{room.name}</h1>
          <p>{width} × {depth} cm · {(width*depth/10000).toFixed(1)} m²</p>
          <nav>{(['Room','Wishes','Furniture'] as const).map(tab=>
            <button key={tab} aria-pressed={tab===panel||tab==='Furniture'&&['Browse','Swap'].includes(panel)} onClick={()=>open(tab)}>{tab}</button>)}</nav>
          <References key={photoSession} context={panel+selected}/>
        </div>
        <fieldset ref={body} className="rc-body" key={panel+selected} disabled={pending}>
          {panel==='Room' && (pins.length ? <>
            <h3>Pinned furniture</h3>
            <p>Pins use the current room measurements. Unpin these pieces before editing the room.</p>
            {pieces.filter(p => pins.includes(p.id)).map(p => {
              const q = product(p.product_id)
              return q && <ProductRow key={p.id} product={q} pinned choose={() => select(p.id)}/>
            })}
          </> : <RoomTools room={room} scene={scene} editingSize={editingSize}
            select={select} selected={owned} save={save} remove={remove} palette={{floor, add, preview:setDrop}} onSizeEdit={setEditingSize}/>)}
          {panel==='Wishes' && <Wishes source={catalogue} wishes={wishes} required={planner.required} previous={planner.accepted?.mustHave}
            start={setRanking} update={next => { setNotice(''); setWishes(next) }}/>}
          {panel==='Furniture'&&furniture()}
          {(panel==='Browse'||panel==='Swap')&&<>
            {suggestion?.pending || suggestion?.problem ? <>
              <button onClick={() => open('Furniture', selected)}><PlanIcon name="back"/>Keep current piece</button>
              <p role="status">{suggestion.problem || 'Looking for another match for this spot…'}</p>
              {suggestion.problem && piece && <button className="rc-soft" onClick={() => void pickAnother(piece, suggestion.cheaper)}>Try again</button>}
              <button className="rc-soft" onClick={() => open('Swap', selected)}>Choose a replacement</button>
            </> : <>
              {option && <Compare product={option} previous={active} products={products}
              choose={q => setCompare(q.facts.product_id)}
              back={() => {setSuggestion(undefined); setCompare(''); setNotice('')}}
              cancel={() => open('Furniture', selected)}
              another={suggestion && piece ? () => void pickAnother(piece, suggestion.cheaper, option) : undefined}/>}
              <div hidden={!!option}>
                <button onClick={() => open('Furniture', selected)}><PlanIcon name="back"/>{piece ? 'Keep current piece' : 'Furniture'}</button>
                <Browse replace={active} products={products} choose={q => {
                  fromRow.current = document.activeElement instanceof HTMLElement ? document.activeElement : null
                  setCompare(q.facts.product_id)
                }}/>
              </div>
            </>}
          </>}
          {panel==='Shop'&&response&&shop&&<Review response={response} estimate={estimate}/>}
          {panel==='Shop'&&!shop&&<p>Recheck the plan to see prices and delivery estimates.</p>}
          {panel!=='Room'&&<small>Retailer photos for classroom use only. Rights unconfirmed.</small>}
        </fieldset>
        <div className="rc-bottom">
          {catalogue.error&&<button onClick={catalogue.retry}>Retry catalogue · {catalogue.error}</button>}
          <button className="rc-line" onClick={()=>open('Wishes')}>
            <span>{previewTotal == null ? 'Furniture budget' : 'Preview total'}</span>
            <b>{euro(previewTotal ?? total)} / {budget?euro(budget):'Set budget'}</b>
          </button>
          {!option && pieces.length > 0 && <button className="rc-estimate" disabled={!estimate}
            onClick={() => panel === 'Shop'
              ? body.current?.querySelector('.rc-delivery')?.scrollIntoView({block:'start'})
              : open('Shop')}>
            <span>Est. with delivery</span>
            <span>{estimate ? <>{estimate.from && 'from '}{euro(estimate.total)}</> : '—'}</span>
          </button>}
          {!collapsed && nextAction()}
        </div>
      </aside>
    </div>
    {brief && <ConfirmDialog title="Use these room settings?" action="Use and furnish"
      description={`Room size ${brief.width} × ${brief.depth} cm. Furniture budget ${euro(budgetCents(brief.budget) ?? 0)}. Delivery is estimated separately.`}
      onConfirm={() => acceptBrief(brief)} onCancel={() => setBrief(undefined)}/>}
    {removing && <ConfirmDialog title={`Remove ${room.owned_items.find(i => i.id === removing)?.label}?`} action="Remove from room"
      description="This is furniture you own. Removing it frees its space for the next layout."
      onConfirm={() => remove(removing,true)} onCancel={() => setRemoving(undefined)}/>}
    {confirm === 'reset' && <ConfirmDialog title="Start a new room?" action="Start new room"
      description="This clears the current plan, including your own furniture, photos, wishes and style choices."
      onCancel={() => setConfirm(undefined)} onConfirm={reset}/>}
    {confirm === 'undo' && <ConfirmDialog title="Undo adding your furniture?" action="Undo addition"
      description="This will remove a piece of your own furniture from the room."
      onCancel={() => setConfirm(undefined)} onConfirm={() => undo(true)}/>}
    {confirm === 'redesign' && <ConfirmDialog title="Redesign the whole room?" action="Create new layout"
      description="RoomCraft can replace and move unpinned purchases. Your measurements, owned furniture, pins, wishes and budget stay. You can undo the result."
      onCancel={() => setConfirm(undefined)}
      onConfirm={() => { setConfirm(undefined); void generate(undefined, true) }}/>}
  </div>
}
