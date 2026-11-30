import { useDialog } from './useDialog'
import './confirm-dialog.css'

type Props = { title: string; description: string; action: string; onConfirm: () => void; onCancel: () => void }

/** Use the same accessible confirmation for every removal and room replacement. */
export function ConfirmDialog({ title, description, action, onConfirm, onCancel }: Props) {
  const dialog = useDialog()
  return <dialog ref={dialog} className="confirm-dialog" aria-labelledby="confirm-title" aria-describedby="confirm-description" onCancel={onCancel}>
    <h2 id="confirm-title">{title}</h2><p id="confirm-description">{description}</p>
    <div><button type="button" className="confirm-cancel" autoFocus onClick={onCancel}>Cancel</button><button type="button" className="confirm-action" onClick={onConfirm}>{action}</button></div>
  </dialog>
}
