import { useRef, useState } from 'react'
import type { useCataloguePicks } from '../api/useCataloguePicks'
import type { WishesDraft } from '../pages/ideas/wishes'
import { Finishes, ProductDetails } from './Products'

type Props = {
  source: ReturnType<typeof useCataloguePicks>
  wishes: WishesDraft
  start: (brief: WishesDraft) => void
}

export function StyleMatch({ source, wishes, start }: Props) {
  const trigger = useRef<HTMLButtonElement>(null)
  // Keep the disclosure mounted while typing below it. Replacing it on each
  // keystroke changes Chrome's scroll anchor and can push the input out of view.
  const [openedFor, setOpenedFor] = useState<WishesDraft>()
  const active = openedFor?.style === wishes.style && openedFor.budget === wishes.budget &&
    openedFor.message === wishes.message
  const [cardId, setCardId] = useState('')
  const [last, setLast] = useState('')
  const { picks, feedback, loading, error } = source
  const [pick, ...remaining] = picks
  const variants = pick?.product.variants.flatMap(v => v.record ? [v.record] : []) ?? []
  const product = variants.find(v => v.facts.product_id === cardId) ?? pick?.product.record
  const liked = feedback.filter(v => v.vote === 'like').length
  function vote(choice: 'like' | 'pass') {
    if (!product || !pick || loading) return
    const id = product.facts.product_id
    source.change([{ ...pick, variantId: id, vote: choice }, ...remaining])
    setCardId('')
    setLast(`${choice === 'like' ? 'Liked' : 'Passed'} ${product.title}.`)
  }

  function finish() {
    setOpenedFor(undefined)
    trigger.current?.focus({ preventScroll: true })
    trigger.current?.scrollIntoView?.({ block: 'nearest' })
  }

  return <div className="rc-match">
    <button ref={trigger} className="rc-disclosure" aria-label="Style match"
      aria-describedby="rc-vote-count" aria-expanded={active} aria-controls="rc-votes" onClick={() => {
        if (!active) {
          setCardId('')
          setLast('')
          start(wishes)
          requestAnimationFrame(() => trigger.current?.scrollIntoView?.({ block: 'start' }))
        }
        setOpenedFor(active ? undefined : wishes)
      }}>
      <span>Style match<small id="rc-vote-count">{feedback.length
        ? `${liked} liked · ${feedback.length - liked} passed`
        : 'Like or pass on real furniture'}</small></span>
    </button>
    <div id="rc-votes" hidden={!active} onKeyDown={event => {
      if (event.key === 'Escape') finish()
    }}>
      <p>Your votes guide suggestions. You choose what goes into the room.</p>
      <div className="sr-only" aria-live="polite">{last} {product?.title}</div>
      {loading ? <p>Finding furniture…</p> : error ? <p role="alert">{error}</p> : product ? <>
        <ProductDetails product={product}/>
        <div className="rc-votes">
          <button onClick={() => vote('pass')}><span aria-hidden="true">×</span>Pass</button>
          <button onClick={() => vote('like')}>
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
              <path d="M12 21C9 18 2 14 2 8a5.5 5.5 0 0 1 10-3 5.5 5.5 0 0 1 10 3c0 6-7 10-10 13Z"/>
            </svg>Like
          </button>
        </div>
        <Finishes product={product} products={variants} choose={q => setCardId(q.facts.product_id)}/>
      </> : <p>No more matches for this style and budget.</p>}
      <button className="rc-soft" onClick={finish}>Done picking</button>
    </div>
  </div>
}
