/** Shared classroom password. The API enforces it; the browser only asks for it. */
export type AccessStatus = { required: boolean; granted: boolean }

export const accessRequiredEvent = 'roomcraft:access-required'

/** Any API call that returns 401 reopens the password prompt (e.g. after the session ends). */
export function noticeLockedResponse(response: Response): void {
  if (response.status === 401) window.dispatchEvent(new Event(accessRequiredEvent))
}

export async function getAccess(signal?: AbortSignal): Promise<AccessStatus> {
  const response = await fetch('/api/access', { signal })
  if (!response.ok) throw new Error('Access check failed.')
  return response.json() as Promise<AccessStatus>
}

export async function signIn(password: string): Promise<AccessStatus> {
  const response = await fetch('/api/access', {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ password }),
  })
  if (response.status === 401) throw new Error('That password is not correct.')
  if (!response.ok) throw new Error('Sign-in is unavailable. Please try again.')
  return response.json() as Promise<AccessStatus>
}
