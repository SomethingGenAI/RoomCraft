import { useEffect, useRef } from 'react'

/** Native focus trapping, Escape support and focus return for every dialog. */
export function useDialog() {
  const dialog = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const trigger = document.activeElement as HTMLElement | null, element = dialog.current
    element?.showModal()
    return () => { element?.close?.(); trigger?.focus() }
  }, [])
  return dialog
}
