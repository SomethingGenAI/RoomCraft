import { useDialog } from '../../../components/useDialog'
import { PieceForm } from './PieceForm'
import type { PieceFormProps } from './PieceForm'

export function PieceDialog(props: PieceFormProps) {
  const dialog = useDialog()
  return <dialog ref={dialog} className="piece-dialog" aria-labelledby="piece-title" onCancel={props.onClose}
    onKeyDown={event => { if (event.key === 'Escape') props.onClose() }}><PieceForm {...props} /></dialog>
}
