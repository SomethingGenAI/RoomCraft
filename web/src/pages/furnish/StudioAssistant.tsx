import { useEffect, useRef, useState } from 'react'
import { priceCheckedLabel } from '../../api/priceDate'
import { PlanIcon } from '../plan/components/PlanIcon'
import { euro, productDragType, readProductDrop } from './products'
import type { CatalogueProductView, PlanResponse } from '../../../../schema/ts/roomcraft'

export type ChatAttachment = { product: { name: string; image?: string }; finish?: string }
type Props = { attachment: ChatAttachment | null; onAttach: (choice: ChatAttachment | null) => void; products: CatalogueProductView[]; pending?: boolean; status?: string; response?: PlanResponse | null; onGenerate?: (message?: string) => Promise<string> }
type Message = { role: 'user' | 'assistant'; text: string }

/** The existing backend owns planning and every displayed verification fact. */
export function StudioAssistant({ attachment, onAttach, products, pending, status, response, onGenerate }: Props) {
  const [text, setText] = useState('')
  // Only the assistant's own requests; manual layout checks use `pending` without a chat turn.
  const [thinking, setThinking] = useState(false)
  const [messages, setMessages] = useState<Message[]>([{ role: 'assistant', text: 'Let’s make this room feel like you. Compare a piece, explore a different look, or tell me what you have in mind.' }])
  const input = useRef<HTMLTextAreaElement>(null)
  const conversation = useRef<HTMLDivElement>(null)
  useEffect(() => { if (attachment) input.current?.focus() }, [attachment])
  useEffect(() => { conversation.current?.scrollTo?.(0, conversation.current.scrollHeight) }, [messages, thinking])

  async function submit(message?: string) {
    if (!onGenerate || pending || thinking) return
    setMessages(previous => [...previous, { role: 'user', text: message ?? 'Let AI choose' }])
    setThinking(true)
    try {
      const reply = await onGenerate(message)
      if (reply) setMessages(previous => [...previous, { role: 'assistant', text: reply }])
    } catch {
      setMessages(previous => [...previous, { role: 'assistant', text: 'The assistant is unavailable. Please try again.' }])
    } finally { setThinking(false) }
  }
  function send() {
    if (!text.trim() || pending || thinking) return
    const message = text.trim() + (attachment ? ' · ' + attachment.product.name : '')
    setText(''); onAttach(null); void submit(message)
  }

  return <aside className="studio-assistant" data-furniture-chat aria-label="AI Assistant" onDragOver={event => {
    if (event.dataTransfer.types.includes(productDragType)) event.preventDefault()
  }} onDrop={event => { event.preventDefault(); const choice = readProductDrop(event.dataTransfer, products); if (choice) onAttach({ product: { name: choice.product.title, image: choice.product.image_url ?? undefined } }) }}>
    <div className="panel-head"><h2><PlanIcon name="chat" />AI Assistant</h2></div>
    <div className="studio-inspiration"><h3><PlanIcon name="spark" />Get inspired</h3><div>
      {['What would make this room feel more like me?', 'Which pieces would work well together?'].map(prompt => <button key={prompt} type="button" onClick={() => { setText(prompt); input.current?.focus() }}>{prompt}</button>)}
    </div><button type="button" className="studio-choose" disabled={pending || thinking || !onGenerate} onClick={() => { void submit() }}><PlanIcon name="spark" />Let AI choose</button></div>
    <div ref={conversation} className="studio-messages" role="log" aria-label="Conversation" aria-busy={thinking}>
      <div className="studio-message assistant"><small>Verification</small><p role="status">{response?.status === 'verified' ? 'Verified for the current inputs' : 'Unverified'} · {status}</p></div>
      {response?.status === 'verified' && <div className="studio-message assistant">
        <p>Verified total: {euro(response.total_cents!)} · Delivery to 80331: {response.delivery_cents == null ? 'unavailable' : euro(response.delivery_cents)}</p>
        <p>Verified against {response.verified_against?.name ?? response.verified_against?.id}, revision {response.verified_against?.revision}. {response.verified_against?.id === 'sample_room' ? 'Example inputs; these are not measured room evidence.' : 'Check these inputs against your measured room.'}</p>
        {response.explanation?.facts?.map((fact, index) => <p key={index}>{fact.text}</p>)}
        <ul aria-label="Verified shopping list">{response.shopping_list?.map((line, index) => <li key={index}><a href={line.product_url} target="_blank" rel="noreferrer">{line.title}</a> · {line.quantity} × {euro(line.unit_price_cents)} · {priceCheckedLabel(line.price_checked_at)}</li>)}</ul>
      </div>}
      {messages.map((message, index) => <div key={index} className={`studio-message ${message.role}`}>
        <small>{message.role === 'assistant' ? 'RoomCraft' : 'You'}</small><p>{message.text}</p>
      </div>)}
      {thinking && <div className="studio-message assistant studio-thinking">
        <small>RoomCraft</small><p role="status"><span className="studio-spinner" aria-hidden="true" />Thinking…</p>
      </div>}
    </div>
    <form className="studio-composer" onSubmit={event => { event.preventDefault(); send() }}>
      {attachment && <div className="studio-attachment">{attachment.product.image && <img src={attachment.product.image} alt="" />}<span>{attachment.product.name}</span><button type="button" aria-label="Remove product attachment" onClick={() => onAttach(null)}>×</button></div>}
      <label className="sr-only" htmlFor="studio-message">Message</label>
      <textarea id="studio-message" ref={input} value={text} onChange={event => setText(event.target.value)} placeholder="What would you love to change?" maxLength={2000} onKeyDown={event => {
        if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) { event.preventDefault(); send() }
      }} />
      <button type="submit" aria-label="Send message" disabled={!text.trim() || pending || thinking || !onGenerate}><PlanIcon name="send" /></button>
    </form>
  </aside>
}
