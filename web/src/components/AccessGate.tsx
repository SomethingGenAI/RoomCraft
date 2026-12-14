import { useEffect, useState, type FormEvent, type ReactNode } from 'react'
import { accessRequiredEvent, getAccess, signIn } from '../api/access'
import { useDialog } from './useDialog'
import './confirm-dialog.css'

type State = 'checking' | 'open' | 'locked'

/**
 * Asks for the classroom password when the API requires it. The app stays mounted underneath,
 * so an expired session does not lose the room the user is working on.
 */
export function AccessGate({ children }: { children: ReactNode }) {
  const [state, setState] = useState<State>('checking')
  useEffect(() => {
    const controller = new AbortController()
    getAccess(controller.signal)
      .then(status => setState(status.required && !status.granted ? 'locked' : 'open'))
      // The API still enforces access; without an answer, let its own errors explain.
      .catch(() => { if (!controller.signal.aborted) setState('open') })
    const lock = () => setState('locked')
    window.addEventListener(accessRequiredEvent, lock)
    return () => { controller.abort(); window.removeEventListener(accessRequiredEvent, lock) }
  }, [])
  if (state === 'checking') return null
  return <>{children}{state === 'locked' && <PasswordDialog onGranted={() => setState('open')} />}</>
}

function PasswordDialog({ onGranted }: { onGranted: () => void }) {
  const dialog = useDialog()
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [pending, setPending] = useState(false)
  async function submit(event: FormEvent) {
    event.preventDefault()
    if (!password || pending) return
    setPending(true); setError('')
    try {
      const status = await signIn(password)
      if (status.granted) onGranted()
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'Sign-in failed. Please try again.')
    } finally { setPending(false) }
  }
  // Escape must not dismiss the prompt: nothing works without access.
  return <dialog ref={dialog} className="confirm-dialog access-dialog" aria-labelledby="access-title" aria-describedby="access-description" onCancel={event => event.preventDefault()}>
    <form onSubmit={submit}>
      <h2 id="access-title">Classroom access</h2>
      <p id="access-description">RoomCraft is a course project for classroom use. Enter the password your course team shared.</p>
      <label htmlFor="access-password">Password</label>
      <input id="access-password" type="password" autoComplete="current-password" autoFocus value={password}
        aria-invalid={!!error} aria-describedby={error ? 'access-error' : undefined} onChange={event => setPassword(event.target.value)} />
      <p id="access-error" role="alert">{error}</p>
      <div><button type="submit" className="access-submit" disabled={!password || pending}>{pending ? 'Checking…' : 'Continue'}</button></div>
    </form>
  </dialog>
}
