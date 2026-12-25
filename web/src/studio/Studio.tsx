import { useEffect, useState } from 'react'
import type { CatalogueProductView as Product } from '../../../schema/ts/roomcraft'
import { useCataloguePicks } from '../api/useCataloguePicks'
import { useFurnishing } from '../api/useFurnishing'
import { previewRoom, type CataloguePiece } from '../pages/furnish/cataloguePreview'
import { furnishIssue } from '../pages/furnish/draftRules'
import { compatibleVariants, euro } from '../pages/furnish/products'
import { budgetCents, emptyWishes, MAX_WISH_LENGTH, wishCategories } from '../pages/ideas/wishes'
import PicksPage from '../pages/picks/PicksPage'
import { PlanIcon } from '../pages/plan/components/PlanIcon'
import { roomElementList } from '../pages/plan/model/elements'
import { roomSize, type RoomDraft } from '../pages/plan/model/room'
import { createRoom } from '../pages/plan/model/sample'
import { roomIssue } from '../pages/plan/model/validation'
import { PlanCanvas } from './PlanCanvas'
import { RoomTools } from './RoomTools'
import { Browse, Compare, ProductRow, Shopping } from './Products'
import { canShop } from './shopping'
import { atWall, insertPiece, lowerPrice, simpleEdit, turnInside } from './edits'
import './studio.css'

type Panel = 'Room'|'Wishes'|'Furniture'|'Picks'|'Shop'|'Browse'|'Swap'
type History = {room:RoomDraft; pieces:CataloguePiece[]; pins:string[]}

function starter() {
  const room=createRoom(false)
  room.name='My bedroom'
  room.openings=[
    {id:'entry',kind:'door',wall:2,offset_cm:32,width_cm:80,swing:'inward',hinge:'start'},
    {id:'daylight',kind:'window',wall:0,offset_cm:68,width_cm:120,sill_height_cm:95},
  ]
  room.window_clearance_depths={daylight:0}
  return room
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

export default function Studio(){
  const [room, setRoom] = useState(starter)
  const [wishes, setWishes] = useState(() => ({...emptyWishes(), budget: '750'}))
  const [panel, setPanel] = useState<Panel>('Room')
  const [selected, setSelected] = useState('')
  const [compare, setCompare] = useState('')
  const [request, setRequest] = useState('')
  const [notice, setNotice] = useState('')
  const [history, setHistory] = useState<History[]>([])
  const [cool, setCool] = useState(false)
  const [planning, setPlanning] = useState(false)
  const [minimal, setMinimal] = useState(false)
  const [dragging, setDragging] = useState(false)
  const [editingSize, setEditingSize] = useState(false)

  // Rank only on entering Picks. Typing a wish should not start paid requests.
  const [ranking, setRanking] = useState(wishes)
  const catalogue = useCataloguePicks(ranking, true)
  const products = catalogue.catalogue?.products ?? []
  const product = (id?: string) => products.find(p => p.facts.product_id === id)
  const planner = useFurnishing(
    room, wishes, catalogue.catalogue, catalogue.feedback, catalogue.preferenceRevision,
    catalogue.picks.filter(p => p.vote === 'like').map(p => p.variantId),
  )
  const { pieces, pins, response, pending } = planner
  const scene = previewRoom(
    {...room, owned_items: planner.ownedItems}, pieces, products,
    response?.plan, catalogue.catalogue?.catalogue_snapshot,
  )
  const finishes = new Map(pieces.map(p => [p.id, product(p.product_id)]))
  const owned = roomElementList(room).find(x => x.id === selected)
  const piece = pieces.find(p => p.id === selected)
  const active = product(piece?.product_id)
  const option = product(compare)
  const pinned = pins.includes(selected)
  const [width, depth] = roomSize(room)
  const issue = roomIssue(room) || (!room.openings.some(o => o.kind === 'door')
    ? 'Add an entrance door under Room to start planning.' : '')
  const shop = !dragging && !editingSize && canShop(response)
  const budget = budgetCents(wishes.budget)
  const subtotal = pieces.reduce((n,p) => n + (product(p.product_id)?.facts.merchandise_cents ?? 0), 0)
  const total = response?.total_cents ?? subtotal
  const busy = pending || catalogue.loading
  const canPlan = !busy && !editingSize && !dragging && !issue && !!budget && !!catalogue.catalogue

  function open(next: Panel, id = '') {
    setCompare('')
    setSelected(id)
    setPanel(next)
    setNotice('')
    setEditingSize(false)
  }

  function select(id: string) {
    if (id) open(pieces.some(item => item.id === id) ? 'Furniture' : 'Room', id)
    else open(panel === 'Room' ? 'Room' : 'Furniture')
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

  function undo() {
    const last = history.at(-1)
    if (!last || pending) return
    const removesOwned = room.owned_items.some(item => !last.room.owned_items.some(p => p.id === item.id))
    if (removesOwned && !window.confirm('Undoing will remove owned furniture. Continue?')) return
    setHistory(history.slice(0,-1))
    open(last.room === room ? 'Furniture' : 'Room')
    if (last.room !== room) setRoom({...last.room, revision: room.revision + 1})
    if (!last.pieces.length && pieces.length) planner.reset()
    else if (last.pieces.length) planner.draft(last.pieces, last.pins)
  }

  function submit(next: CataloguePiece[], locks = pins) {
    const changed = previewRoom({...room, owned_items: planner.ownedItems}, next, products)
    const error = furnishIssue(scene, changed, pins)
    if (error) {
      setNotice('Change rejected. ' + error)
      return
    }
    remember()
    planner.draft(next, locks)
    open('Furniture')
  }

  function commit(draft: RoomDraft, id: string) {
    const moved = draft.owned_items.find(x => x.id === id)
    if (pieces.some(item => item.id === id)) {
      const placement = moved?.placement
      if (placement) submit(pieces.map(p => p.id === id ? {...p, placement} : p))
      return
    }
    // Never copy catalogue overlays or incidental solver poses into the measured room.
    save({...draft, owned_items: room.owned_items.map(p => p.id === id && moved ? moved : p)})
  }

  function applyProduct(q: Product) {
    const f = q.facts
    if (panel === 'Swap' && piece) {
      if (pinned) return
      submit(pieces.map(p => p.id === piece.id ? {...p, product_id: f.product_id, manuallyAdded: true} : p))
      return
    }
    const added = insertPiece(scene, {
      name: 'product', width: f.width_cm, depth: f.depth_cm, height: f.height_cm,
    }, 'catalogue_')
    const placement = added.room.owned_items.at(-1)?.placement
    if (placement) submit([...pieces, {id: added.id, product_id: f.product_id, placement, manuallyAdded: true}])
  }

  function preciseEdit(command: NonNullable<ReturnType<typeof simpleEdit>>) {
    const matches = pieces.filter(p => product(p.product_id)?.facts.category === command.category)
    const hasOwned = room.owned_items.some(i => room.owned_item_info?.[i.id]?.category === command.category)
    if (matches.length !== 1 || hasOwned) {
      setNotice('Select the specific piece in the room to edit it.')
      return
    }
    const target = matches[0]
    open('Furniture', target.id)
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
      open('Swap', target.id)
      setCompare(cheaper.facts.product_id)
    } else {
      const candidate = atWall(scene, target.id, command.action, pins)
      if (!candidate) {
        setNotice('There is no clear space on that wall. Move another piece first.')
        return
      }
      commit(candidate, target.id)
    }
    setRequest('')
  }

  async function generate(edit?: string) {
    if (!canPlan) return
    setNotice('')
    const command = edit && response && simpleEdit(edit)
    if (command) return preciseEdit(command)

    setPlanning(true)
    const reply = await planner.generate(edit)
    setPlanning(false)
    if (!reply) return
    if (reply.kind === 'assistant') {
      remember()
      setRequest('')
      open('Furniture')
    } else setNotice(reply.text.replaceAll('Ideas','Wishes').replace('Allow moving','Unpin'))
  }

  function reset() {
    if (!window.confirm('Start over? This clears the current room, including your own furniture.')) return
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
    if (dragging) return 'Preview only. Release to check this position.'
    if (editingSize) return 'Apply the new measurements to update your plan.'
    if (issue || notice) return issue || notice
    if (!budget) return 'Enter a positive budget under Wishes.'
    if (pending) return planning ? 'Selecting furniture and checking the layout…' : 'Checking the current plan…'
    if (response) return 'Fit and budget checked. Walking route unchecked.'
    if (planner.message.startsWith('Inputs changed')) {
      return pieces.length ? 'Draft only. Recheck placement in Furniture or try another layout.'
        : 'Check the measurements, then describe your room or choose your wishes.'
    }
    return planner.message.replaceAll('Ideas','Wishes').replace('in Plan','under Room')
      .replace('Let AI choose','Furnish room').replace('Allow moving','Unpin')
  }

  const firstKind = pieces.map(p => product(p.product_id)?.facts.category)
    .find(kind => kind && ['bed','desk','chair','wardrobe','shelf'].includes(kind))
  const hint = firstKind ? `Try “Move the ${firstKind} left”` : pieces.length ? 'Ask for a change…' : 'Describe your ideal room…'

  function furniture(){
    if(piece&&active)return <>
      <button onClick={()=>open('Furniture')}><PlanIcon name="back"/>In this room</button>
      <ProductRow product={active} choose={()=>open('Furniture')} pinned={pinned}/>
      {active.image_url&&<div className="rc-image"><img src={active.image_url} alt={active.image_alt} referrerPolicy="no-referrer"/></div>}
      <p>{active.colour_label} · {active.facts.width_cm} × {active.facts.depth_cm} × {active.facts.height_cm} cm</p>
      <p>Illustration on plan · Drag to move or use arrow keys. Shift moves 10 cm.</p>
      <div className="rc-pairs">
        <button disabled={pinned} onClick={()=>commit(turnInside(scene,selected,1),selected)}><PlanIcon name="rotateRight"/>Rotate</button>
        <button onClick={()=>submit(pieces,pinned?pins.filter(id=>id!==selected):[...pins,selected])}>{pinned?'Unpin':'Pin in place'}</button>
        <button disabled={pinned} onClick={()=>open('Swap',selected)}>Swap</button>
        <button disabled={pinned} onClick={()=>submit(pieces.filter(p=>p.id!==selected))}>Remove</button>
      </div>
      {compatibleVariants(active,products).length===1&&<p>No other finish listed. Swap to compare similar products.</p>}
      {compatibleVariants(active,products).length>1&&<><h3>Available finishes</h3>
        {compatibleVariants(active,products).map(q=><button className="rc-line" key={q.facts.product_id} disabled={pinned||q===active}
          onClick={()=>{open('Swap',selected);setCompare(q.facts.product_id)}}>{q.colour_label??q.title} · {euro(q.facts.merchandise_cents)}</button>)}</>}
    </>
    return <>
      <button className="rc-soft" disabled={!catalogue.catalogue||busy} onClick={()=>open('Browse')}><PlanIcon name="plus"/>Browse catalogue</button>
      {pieces.length===0&&<p>No purchases yet. Add a piece or ask RoomCraft to furnish the room.</p>}
      {pieces.map(item=>{
        const q=product(item.product_id)
        return q?<ProductRow product={q} key={item.id} pinned={pins.includes(item.id)} choose={()=>select(item.id)}/>:null
      })}
      {room.owned_items.map(item=><button className="rc-line" key={item.id} onClick={()=>select(item.id)}>{item.label}<small>Owned</small></button>)}
      {!!pieces.length&&!response&&<button className="rc-soft" onClick={()=>{setNotice('');planner.draft(pieces,pins)}}>Recheck placement</button>}
    </>
  }

  return <div className={`rc-studio ${cool?'rc-cool':''} ${minimal?'rc-compact':''}`}>
    <header className="rc-top">
      <strong><svg width="29" height="29" viewBox="0 0 32 32" fill="currentColor" aria-hidden><path d="M2 8 16 1l14 7v6l-14-7-8 4v10l8 4 8-4v-3l-8 4-5-2.5V13l5-2.5 14 7v7L16 31 2 24Z"/></svg>RoomCraft</strong>
      <span>Studio</span>
      <button aria-label="New room" onClick={reset} disabled={busy}><PlanIcon name="plus"/><span>New room</span></button>
      <details className="rc-settings"><summary aria-label="Appearance and options">◐</summary>
        <div>
          <label><input type="checkbox" checked={cool} onChange={()=>setCool(!cool)}/> Harbour palette</label>
          <label><input type="checkbox" checked={minimal} onChange={()=>setMinimal(!minimal)}/> Floating panel</label>
          <a href="/">Leave Studio</a>
        </div>
      </details>
      <button className="rc-primary" disabled={!shop} onClick={()=>open('Shop')}>Shopping list</button>
    </header>
    <div className="rc-desk">
      <div className="rc-stage">
        <div className="rc-tools"><button aria-label="Undo" disabled={!history.length||busy} onClick={undo}><PlanIcon name="undo"/></button>
          <button onClick={()=>open('Room')}><PlanIcon name="floorplan"/>Edit room</button></div>
        <PlanCanvas room={scene} selected={selected} pins={pins} busy={busy} select={select} commit={commit} finishes={finishes} onDrag={setDragging}/>
        <div className="rc-prompt">
          <div role="status">{status()}{pending&&<Elapsed/>}</div>
          <form onSubmit={e=>{e.preventDefault();if(request.trim())void generate(request.trim())}}>
            <PlanIcon name="chat"/>
            <input aria-label="Ask RoomCraft" disabled={busy} value={request} maxLength={MAX_WISH_LENGTH} onChange={e=>setRequest(e.target.value)}
              placeholder={hint}/>
            <button type="submit" className="rc-primary" disabled={!canPlan||!request.trim()} aria-label="Send request"><PlanIcon name="send"/></button>
          </form>
        </div>
      </div>
      <aside className="rc-panel">
        <div className="rc-heading">
          <h1>{room.name}</h1>
          <p>{width} × {depth} cm · {(width*depth/10000).toFixed(1)} m²</p>
          <nav>{(['Room','Wishes','Furniture'] as const).map(tab=>
            <button key={tab} aria-pressed={tab===panel||tab==='Furniture'&&['Browse','Swap'].includes(panel)||tab==='Wishes'&&panel==='Picks'} onClick={()=>open(tab)}>{tab}</button>)}</nav>
        </div>
        <fieldset className="rc-body" key={panel+selected+compare} disabled={pending}>
          {panel==='Room'&&<RoomTools room={room} select={select} selected={owned} save={save} onSizeEdit={setEditingSize}/>}
          {panel==='Wishes'&&<>
            <h3>Furniture budget</h3>
            <label>Maximum spend in euros<input type="number" min={1} max={100000} value={wishes.budget} onChange={e=>{setNotice('');setWishes({...wishes,budget:e.target.value})}}/></label>
            <h3>Must-haves</h3>
            <div className="rc-pairs">{wishCategories.map(c=><button key={c.id} aria-pressed={wishes.mustHave.includes(c.id)} onClick={()=>{
              const mustHave=wishes.mustHave.includes(c.id)?wishes.mustHave.filter(x=>x!==c.id):[...wishes.mustHave,c.id]
              setWishes({...wishes,mustHave})
            }}>{wishes.mustHave.includes(c.id)?'✓ ':''}{c.label}</button>)}</div>
            <h3>What matters to you?</h3>
            <textarea aria-label="Wishes" maxLength={MAX_WISH_LENGTH} rows={4} value={wishes.message} placeholder="Dark wood, a desk near the window…" onChange={e=>{
              const message=e.target.value
              setWishes({...wishes,message,messages:message.trim()?[{id:'brief',text:message}]:[]})
            }}/>
            <button className="rc-soft" onClick={()=>{setRanking(wishes);open('Picks')}}>Optional style picks</button>
          </>}
          {panel==='Picks'&&<>
            <button onClick={()=>open('Wishes')}><PlanIcon name="back"/>Back to wishes</button>
            <PicksPage picks={catalogue.picks} loading={catalogue.loading} error={catalogue.error} onRetry={catalogue.retry} onChange={catalogue.change}/>
            <button className="rc-soft" onClick={()=>open('Furniture')}>Continue without more votes</button>
          </>}
          {panel==='Furniture'&&furniture()}
          {(panel==='Browse'||panel==='Swap')&&<>
            {option?<Compare product={option} previous={active} products={products} choose={q=>setCompare(q.facts.product_id)}
              apply={()=>applyProduct(option)} back={()=>setCompare('')}/>:
              <><button onClick={()=>open('Furniture',selected)}><PlanIcon name="back"/>Furniture</button>
                <Browse replace={active} products={products} choose={q=>setCompare(q.facts.product_id)}/></>}
          </>}
          {panel==='Shop'&&response&&shop&&<Shopping response={response}/>}
          {panel==='Shop'&&!shop&&<p>Recheck the plan for a current shopping list.</p>}
          {panel!=='Room'&&<small>Retailer photos for classroom use only. Rights unconfirmed.</small>}
        </fieldset>
        <div className="rc-bottom">
          {catalogue.error&&<button onClick={catalogue.retry}>Retry catalogue · {catalogue.error}</button>}
          <button className="rc-line" onClick={()=>open('Wishes')}>{response?'With delivery to 80331':'Before delivery'} <b>{euro(total)} / {budget?euro(budget):'Set budget'}</b></button>
          <button className="rc-primary" disabled={!canPlan} onClick={()=>void generate()}>
            {pending?(planning?'Planning…':'Checking…'):catalogue.loading?'Loading furniture…':pieces.length?'Try another layout':'Furnish room'}
          </button>
        </div>
      </aside>
    </div>
  </div>
}
