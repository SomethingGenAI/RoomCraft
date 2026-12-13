import { noticeLockedResponse } from './access'
import { describeHttpFailure, describeNetworkFailure, PlanningError, type PlanningStep } from './planningMessages'
import type { IntakeRequest, IntakeResponse, ManualPlanRequest, PlanRequest, PlanResponse } from '../../../schema/ts/roomcraft'

async function post<T>(step: PlanningStep, path: string, request: unknown, signal?: AbortSignal): Promise<T> {
  let response: Response
  try {
    response = await fetch(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(request), signal })
  } catch (error) {
    if (signal?.aborted || (error instanceof DOMException && error.name === 'AbortError')) throw error
    throw new PlanningError(describeNetworkFailure(step, error))
  }
  noticeLockedResponse(response)
  if (!response.ok) {
    let body: unknown = null
    try { body = await response.json() } catch { /* Proxy or platform failure without a JSON body. */ }
    throw new PlanningError(describeHttpFailure(step, response.status, body))
  }
  return response.json() as Promise<T>
}

export const interpretWishes = (request: IntakeRequest, signal?: AbortSignal) => post<IntakeResponse>('intake', '/api/intake/messages', request, signal)
export const planRoom = (request: PlanRequest, signal?: AbortSignal) => post<PlanResponse>('planning', '/api/plans', request, signal)
export const checkPlan = (request: ManualPlanRequest, signal?: AbortSignal) => post<PlanResponse>('check', '/api/plans/check', request, signal)
