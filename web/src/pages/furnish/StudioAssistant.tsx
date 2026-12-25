import { useEffect, useRef, useState } from 'react'
import { priceCheckedLabel } from '../../api/priceDate'
import { PlanIcon } from '../plan/components/PlanIcon'
import { euro, productDragType, readProductDrop } from './products'
import type { Reply } from '../../api/useFurnishing'
import type { CatalogueProductView, PlanResponse } from '../../../../schema/ts/roomcraft'

export type ChatAttachment = { product: { name: string; image?: string }; finish?: string }
type Props = { attachment: ChatAttachment | null; onAttach: (choice: ChatAttachment | null) => void; products: CatalogueProductView[]; pending?: boolean; status?: string; statusDetails?: string; response?: PlanResponse | null; onGenerate?: (message?: string) => Promise<Reply | null> }
/** `system`: a failure or app notice, shown outside the assistant's bubbles. */
type Message = { role: 'user' | 'assistant' | 'system'; text: string; details?: string }

function TechnicalDetails({ details }: { details?: string }) {
  return details ? <details className="studio-details"><summary>Technical details</summary><code>{details}</code></details> : null
}

const progressMessages = [
  'Planning your room…',
  'Putting your room together…',
  'Putting your layout together…',
  'Working on your request…',
  'One moment…',
]
const progressMessageSeconds = 3

/** The existing backend owns planning and every displayed verification fact. */
export function StudioAssistant({ attachment, onAttach, products, pending, status, statusDetails, response, onGenerate }: Props) {
  const [text, setText] = useState('')
  const [generating, setGenerating] = useState(false)
  const [elapsedSeconds, setElapsedSeconds] = useState(0)
  const [previousDesignRationale, setPreviousDesignRationale] = useState('')
  const [messages, setMessages] = useState<Message[]>([{ role: 'assistant', text: 'Let’s make this room feel like you. Compare a piece, explore a different look, or tell me what you have in mind.' }])
  const input = useRef<HTMLTextAreaElement>(null)
  const conversation = useRef<HTMLDivElement>(null)
  const designRationale = response?.status === 'verified'
    ? response.design_rationale?.trim() ?? ''
    : ''
  const displayedRationale = designRationale || previousDesignRationale
  if (designRationale && designRationale !== previousDesignRationale) setPreviousDesignRationale(designRationale)
  useEffect(() => { if (attachment) input.current?.focus() }, [attachment])
  useEffect(() => { conversation.current?.scrollTo?.(0, conversation.current.scrollHeight) }, [messages, generating, displayedRationale])
  useEffect(() => {
    if (!generating) return
    const startedAt = performance.now()
    const timer = window.setInterval(() => {
      setElapsedSeconds(Math.floor((performance.now() - startedAt) / 1000))
    }, 1000)
    return () => window.clearInterval(timer)
  }, [generating])
  const busy = pending || generating
  const progressIndex = Math.floor(elapsedSeconds / progressMessageSeconds) % progressMessages.length
  const elapsedLabel = `${Math.floor(elapsedSeconds / 60)}:${String(elapsedSeconds % 60).padStart(2, '0')}`

  async function submit(message?: string) {
    if (!onGenerate || busy) return
    setMessages(previous => [...previous, { role: 'user', text: message ?? 'Let AI choose' }])
    setElapsedSeconds(0)
    setGenerating(true)
    try {
      const reply = await onGenerate(message)
      if (reply) setMessages(previous => [...previous, reply.kind === 'assistant' ? { role: 'assistant', text: reply.text } : { role: 'system', text: reply.text, details: reply.details }])
    } catch {
      setMessages(previous => [...previous, { role: 'system', text: 'The assistant is unavailable. Please try again.' }])
    } finally {
      setGenerating(false)
    }
  }
  function send() {
    if (!text.trim() || busy) return
    const message = text.trim() + (attachment ? ' · ' + attachment.product.name : '')
    setText(''); onAttach(null); void submit(message)
  }

  return <aside className="studio-assistant" data-furniture-chat aria-label="AI Assistant" onDragOver={event => {
    if (event.dataTransfer.types.includes(productDragType)) event.preventDefault()
  }} onDrop={event => { event.preventDefault(); const choice = readProductDrop(event.dataTransfer, products); if (choice) onAttach({ product: { name: choice.product.title, image: choice.product.image_url ?? undefined } }) }}>
    <div className="panel-head"><h2><PlanIcon name="chat" />AI Assistant</h2></div>
    <div className="studio-inspiration"><h3><PlanIcon name="spark" />Get inspired</h3><div>
      {['What would make this room feel more like me?', 'Which pieces would work well together?'].map(prompt => <button key={prompt} type="button" onClick={() => { setText(prompt); input.current?.focus() }}>{prompt}</button>)}
    </div><button type="button" className="studio-choose" disabled={busy || !onGenerate} onClick={() => { void submit() }}><PlanIcon name="spark" />Let AI choose</button></div>
    {/* Keep the announcement outside the busy log, independent of the rotating text and timer. */}
    <span className="sr-only" role="status">{generating ? 'Thinking…' : ''}</span>
    <div ref={conversation} className="studio-messages" role="log" aria-label="Conversation" aria-busy={generating}>
      <div className="studio-message assistant"><small>Verification</small><p role="status">{response?.status === 'verified' ? 'Verified for the current inputs' : 'Unverified'} · {status}</p><TechnicalDetails details={statusDetails} /></div>
      {response?.status === 'verified' && <div className="studio-message assistant">
        <p>Verified total: {euro(response.total_cents!)} · Delivery to 80331: {response.delivery_cents == null ? 'unavailable' : euro(response.delivery_cents)}</p>
        <p>Verified against {response.verified_against?.name ?? response.verified_against?.id}, revision {response.verified_against?.revision}. {response.verified_against?.id === 'sample_room' ? 'Example inputs; these are not measured room evidence.' : 'Check these inputs against your measured room.'}</p>
        {response.explanation?.facts?.map((fact, index) => <p key={index}>{fact.text}</p>)}
        <ul aria-label="Verified shopping list">{response.shopping_list?.map((line, index) => <li key={index}><a href={line.product_url} target="_blank" rel="noreferrer">{line.title}</a> · {line.quantity} × {euro(line.unit_price_cents)} · {priceCheckedLabel(line.price_checked_at)}</li>)}</ul>
      </div>}
      {displayedRationale && <div className="studio-message assistant">
        <small>{designRationale ? 'Design rationale' : 'Previous design rationale'}</small><p>{displayedRationale}</p>
      </div>}
      {messages.map((message, index) => message.role === 'system'
        ? <div key={index} className="studio-notice"><small>System</small><p>{message.text}</p><TechnicalDetails details={message.details} /></div>
        : <div key={index} className={`studio-message ${message.role}`}>
          <small>{message.role === 'assistant' ? 'RoomCraft' : 'You'}</small><p>{message.text}</p>
        </div>)}
      {generating && <div className="studio-progress" aria-hidden="true">
        <PlanIcon name="spark" />
        <p key={progressIndex} className="studio-progress-label">{progressMessages[progressIndex]}</p>
        <span className="studio-progress-time">{elapsedLabel}</span>
      </div>}
    </div>
    <form className="studio-composer" onSubmit={event => { event.preventDefault(); send() }}>
      {attachment && <div className="studio-attachment">{attachment.product.image && <img src={attachment.product.image} alt="" />}<span>{attachment.product.name}</span><button type="button" aria-label="Remove product attachment" onClick={() => onAttach(null)}>×</button></div>}
      <label className="sr-only" htmlFor="studio-message">Message</label>
      <textarea id="studio-message" ref={input} value={text} onChange={event => setText(event.target.value)} placeholder="What would you love to change?" maxLength={2000} onKeyDown={event => {
        if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) { event.preventDefault(); send() }
      }} />
      <button type="submit" aria-label="Send message" disabled={!text.trim() || busy || !onGenerate}><PlanIcon name="send" /></button>
    </form>
  </aside>
}
