import { noticeLockedResponse } from './access'
import type { CatalogueView, PlanDestination, StyleRecommendationsRequest, StyleRecommendationsResponse } from '../../../schema/ts/roomcraft'

/** Backend validates catalogue facts; the browser sends only user choices and stable IDs. */
async function readResponse<T>(response: Response): Promise<T> {
  noticeLockedResponse(response)
  if (!response.ok) {
    let message = 'Furniture is unavailable. Please try again.'
    try {
      const error = await response.json()
      if (typeof error.detail === 'string') message = error.detail
    } catch { /* Network/proxy errors may have no JSON body. */ }
    throw new Error(message)
  }
  return response.json() as Promise<T>
}

export async function loadCatalogue(signal?: AbortSignal, destination?: PlanDestination): Promise<CatalogueView> {
  const query = new URLSearchParams()
  for (const [key, value] of Object.entries(destination ?? {})) {
    if (typeof value === 'string') query.set(key, value)
  }
  return readResponse(await fetch('/api/catalogue' + (query.size ? '?' + query : ''), { signal }))
}

export async function recommendFurniture(
  request: StyleRecommendationsRequest, signal?: AbortSignal,
): Promise<StyleRecommendationsResponse> {
  return readResponse(await fetch('/api/catalogue/recommendations', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(request), signal,
  }))
}
