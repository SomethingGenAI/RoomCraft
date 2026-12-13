import { noticeLockedResponse } from './access'
import type { IntakeRequest, IntakeResponse, ManualPlanRequest, PlanRequest, PlanResponse } from '../../../schema/ts/roomcraft'

async function post<T>(path: string, request: unknown, signal?: AbortSignal): Promise<T> {
  const response = await fetch(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(request), signal }).catch(error => {
    if (error instanceof TypeError && !signal?.aborted) {
      throw new Error('RoomCraft could not reach the planning server. Check your connection and try again.')
    }
    throw error
  })
  noticeLockedResponse(response)
  if (!response.ok) {
    let message = 'Planning is unavailable. Please try again.'
    try { const error = await response.json(); if (typeof error.detail === 'string') message = error.detail } catch { /* Proxy failure. */ }
    throw new Error(message)
  }
  return response.json() as Promise<T>
}

export const interpretWishes = (request: IntakeRequest, signal?: AbortSignal) => post<IntakeResponse>('/api/intake/messages', request, signal)
export const planRoom = (request: PlanRequest, signal?: AbortSignal) => post<PlanResponse>('/api/plans', request, signal)
export const checkPlan = (request: ManualPlanRequest, signal?: AbortSignal) => post<PlanResponse>('/api/plans/check', request, signal)
