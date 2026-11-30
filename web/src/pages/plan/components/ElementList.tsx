import type { ElementSelection as Selection } from '../model/elements'
import { PlanIcon } from './PlanIcon'

export type RoomElement = Selection & { id: string; label: string }
type Props = { elements: RoomElement[]; selected?: string; onSelect: (id: string) => void; onRemove: (element: RoomElement) => void }

export function ElementList({ elements, selected, onSelect, onRemove }: Props) {
  return <details className="layers" open>
    <summary>In this room <span>{elements.length}</span></summary>
    <ul className="element-list">{elements.map(element => <li key={element.id} className={element.id === selected ? 'selected' : ''}>
      <button type="button" onClick={() => onSelect(element.id)} aria-label={`Edit ${element.label}`}><PlanIcon name={element.kind} />{element.label}</button>
      <button type="button" className="delete-element" aria-label={`Remove ${element.label}`} onClick={() => onRemove(element)}><PlanIcon name="trash" /></button>
    </li>)}</ul>
    {!elements.length && <p className="measure-help">Your pieces will appear here.</p>}
  </details>
}
